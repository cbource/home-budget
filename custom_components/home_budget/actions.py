"""Work that talks to the outside: price refresh and the local AI review."""

from __future__ import annotations

import asyncio
import copy
import logging

from homeassistant.components import ai_task
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from . import budget, energy, insights, prices
from .const import AI_PLATFORM, CONF_AI_ENTITY, CONF_NOTIFY


_LOGGER = logging.getLogger(__name__)


async def async_record_month(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Close finished months and refresh this month's record."""
    runtime = entry.runtime_data
    usage = {}
    if any(bill.get("source") == "energy" for bill in runtime.data["bills"]):
        try:
            usage = await energy.async_monthly(hass)
        except Exception:  # noqa: BLE001 - the budget must still load without energy data
            _LOGGER.warning("Could not read the Energy dashboard costs", exc_info=True)
    async with runtime.lock:
        today = dt_util.now().date()
        data = copy.deepcopy(runtime.data)
        data["energy"].update(usage)
        for month in sorted(data["energy"])[:-14]:
            del data["energy"][month]
        budget.record_month(data, today)
        if data != runtime.data:
            await runtime.store.async_save(data)
            runtime.data = data


async def async_refresh_prices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    runtime = entry.runtime_data
    symbols = {h["symbol"] for h in runtime.data["holdings"] if h["symbol"] and h["manual_price"] is None}
    if not symbols:
        return
    now = dt_util.now()
    found = await prices.fetch(async_get_clientsession(hass), symbols, now.isoformat(timespec="minutes"))
    async with runtime.lock:
        data = copy.deepcopy(runtime.data)
        budget.close_months(data, now.date())
        for symbol, quote in found.items():
            # Keep the last good price when a lookup fails.
            data["prices"][symbol] = {**data["prices"].get(symbol, {}), **quote}
            if "eur" in quote:
                data["prices"][symbol].pop("error", None)
        in_use = {h["symbol"] for h in data["holdings"]}
        data["prices"] = {k: v for k, v in data["prices"].items() if k in in_use}
        budget.record_month(data, now.date())
        await runtime.store.async_save(data)
        runtime.data = data


async def async_write_review(hass: HomeAssistant, entry: ConfigEntry) -> None:
    runtime = entry.runtime_data
    entity_id = entry.options.get(CONF_AI_ENTITY)
    if not entity_id:
        raise HomeAssistantError("Choose an AI task in the Home Budget integration options first")
    registered = er.async_get(hass).async_get(entity_id)
    if registered is None or registered.platform != AI_PLATFORM:
        raise HomeAssistantError("Only a local Ollama AI task can be used")
    if runtime.review_lock.locked():
        raise HomeAssistantError("A review is already being written")
    async with runtime.review_lock:
        view = budget.summarise(runtime.data, dt_util.now().date())
        try:
            # Called directly, not as an action, so figures are not put on the event bus.
            async with asyncio.timeout(240):
                result = await ai_task.async_generate_data(
                    hass, task_name="budget_review", entity_id=entity_id, instructions=insights.prompt(view)
                )
        except TimeoutError as err:
            raise HomeAssistantError("The local model took too long") from err
        remarks = insights.comments(str(result.data))
        text = insights.management(view)
        if remarks:
            text += f"\n\nAI comments\n{remarks}"
        async with runtime.lock:
            data = copy.deepcopy(runtime.data)
            today = dt_util.now().date()
            budget.close_months(data, today)
            data["review"] = {"text": text[:6000], "created": dt_util.now().isoformat(timespec="minutes")}
            budget.record_month(data, today)
            await runtime.store.async_save(data)
            runtime.data = data


async def async_monthly_review(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await async_refresh_prices(hass, entry)
    await async_write_review(hass, entry)
    service = entry.options.get(CONF_NOTIFY)
    if service and hass.services.has_service("notify", service):
        # No figures in the notification.
        await hass.services.async_call(
            "notify",
            service,
            {
                "title": "Budget",
                "message": "Your monthly budget review is ready.",
                "data": {"url": "/dashboard-budget", "clickAction": "/dashboard-budget"},
            },
        )

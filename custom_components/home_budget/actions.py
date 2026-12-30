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

from . import budget, energy, insights, prices, privacy, region, workdays
from .const import (
    CONF_AI_CONSENT,
    CONF_AI_ENTITY,
    CONF_COUNTRY,
    CONF_GAINS_TAX,
    CONF_NOTIFY,
    CONF_SAVINGS_TAX,
    CONF_SUBDIVISION,
    CONF_TAX_MODE,
    LOCAL_AI_PLATFORMS,
)


_LOGGER = logging.getLogger(__name__)


def region_for(hass: HomeAssistant, entry: ConfigEntry) -> region.Region:
    """Currency comes from Home Assistant; the country too unless overridden."""
    options = entry.options
    country = options.get(CONF_COUNTRY) or hass.config.country or ""
    subdivision = options.get(CONF_SUBDIVISION) if country == options.get(CONF_COUNTRY) else None
    return region.Region(
        country=country,
        subdivision=subdivision or None,
        currency=hass.config.currency or "EUR",
        savings_tax_rate=options.get(CONF_SAVINGS_TAX, 0) / 100,
        gains_tax_rate=options.get(CONF_GAINS_TAX, 0) / 100,
        tax_mode=options.get(CONF_TAX_MODE, "auto"),
    )


async def async_apply_region(hass: HomeAssistant, entry: ConfigEntry) -> None:
    wanted = region_for(hass, entry)
    if wanted != region.current:
        region.configure(wanted)
    # The holiday library imports its country module on first use; do that off the event loop.
    await hass.async_add_executor_job(workdays.closed_days, dt_util.now().year)


async def async_record_month(hass: HomeAssistant, entry: ConfigEntry, runtime) -> None:
    """Close finished months and refresh this month's record."""
    await async_apply_region(hass, entry)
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


async def async_refresh_prices(hass: HomeAssistant, entry: ConfigEntry, runtime) -> None:
    await async_apply_region(hass, entry)
    symbols = {h["symbol"] for h in runtime.data["holdings"] if h["symbol"] and h["manual_price"] is None}
    if not symbols:
        return
    now = dt_util.now()
    found = await prices.fetch(
        async_get_clientsession(hass), symbols, now.isoformat(timespec="minutes"), region.current.currency
    )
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


def ai_info(hass: HomeAssistant, entry: ConfigEntry) -> dict:
    """What the card needs to say about the chosen AI, if any."""
    entity_id = entry.options.get(CONF_AI_ENTITY)
    if not entity_id:
        return {"configured": False}
    registered = er.async_get(hass).async_get(entity_id)
    state = hass.states.get(entity_id)
    platform = registered.platform if registered else ""
    return {
        "configured": True,
        "name": state.name if state else entity_id,
        "external": privacy.is_external(platform, LOCAL_AI_PLATFORMS),
        "allowed": bool(registered)
        and privacy.may_send(entity_id, platform, entry.options.get(CONF_AI_CONSENT), LOCAL_AI_PLATFORMS),
    }


async def _async_comments(hass: HomeAssistant, entry: ConfigEntry, view: dict) -> tuple[str, str]:
    """Ask the chosen model for remarks. Returns (remarks, model name)."""
    info = ai_info(hass, entry)
    if not info["allowed"]:
        raise HomeAssistantError(
            "That AI task is missing, or is not local and has not been confirmed. Open the integration's Configure options."
        )
    try:
        # Called directly, not as an action, so figures are not put on the event bus.
        async with asyncio.timeout(240):
            result = await ai_task.async_generate_data(
                hass, task_name="budget_review", entity_id=entry.options[CONF_AI_ENTITY], instructions=insights.prompt(view)
            )
    except TimeoutError as err:
        raise HomeAssistantError("The model took too long") from err
    return insights.comments(str(result.data)), info["name"]


async def async_write_review(hass: HomeAssistant, entry: ConfigEntry, runtime) -> None:
    """Save the calculated review, with remarks from an AI if one is chosen."""
    if runtime.review_lock.locked():
        raise HomeAssistantError("A review is already being written")
    async with runtime.review_lock:
        today = dt_util.now().date()
        view = budget.summarise(runtime.data, today, runtime.inbound(today), later=runtime.inbound)
        text, by = insights.management(view), None
        if entry.options.get(CONF_AI_ENTITY):
            remarks, by = await _async_comments(hass, entry, view)
            if remarks:
                text += f"\n\nAI comments\n{remarks}"
        async with runtime.lock:
            data = copy.deepcopy(runtime.data)
            today = dt_util.now().date()
            budget.close_months(data, today)
            data["review"] = {"text": text[:6000], "created": dt_util.now().isoformat(timespec="minutes"), "by": by}
            budget.record_month(data, today)
            await runtime.store.async_save(data)
            runtime.data = data


async def _async_save_plain_review(hass: HomeAssistant, entry: ConfigEntry, runtime) -> None:
    async with runtime.lock:
        data = copy.deepcopy(runtime.data)
        today = dt_util.now().date()
        budget.close_months(data, today)
        text = insights.management(budget.summarise(data, today, runtime.inbound(today), later=runtime.inbound))
        data["review"] = {"text": text[:6000], "created": dt_util.now().isoformat(timespec="minutes"), "by": None}
        budget.record_month(data, today)
        await runtime.store.async_save(data)
        runtime.data = data


async def async_monthly_review(hass: HomeAssistant, entry: ConfigEntry, runtime, name: str = "") -> None:
    await async_refresh_prices(hass, entry, runtime)
    try:
        await async_write_review(hass, entry, runtime)
    except HomeAssistantError as err:
        # Still keep the calculated review if the model is unavailable.
        _LOGGER.warning("Monthly review written without AI comments: %s", err)
        await _async_save_plain_review(hass, entry, runtime)
    service = entry.options.get(CONF_NOTIFY)
    if service and hass.services.has_service("notify", service):
        # No figures in the notification.
        await hass.services.async_call(
            "notify",
            service,
            {
                "title": "Budget",
                "message": f"Your monthly budget review{f' for {name}' if name else ''} is ready.",
                "data": {"url": "/dashboard-budget", "clickAction": "/dashboard-budget"},
            },
        )

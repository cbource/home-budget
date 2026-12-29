"""Home Budget: manual bills, loans and savings for one Home Assistant user."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from . import actions, spaces, websocket
from .runtime import Hub, async_load_space
from .upload import ImportView
from .const import CARD_FILE, DOMAIN, REGISTRY_KEY, STORAGE_VERSION, URL_BASE, VERSION

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


type BudgetConfigEntry = ConfigEntry[Hub]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the card and register the websocket commands (once per run)."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(URL_BASE, str(Path(__file__).parent / "frontend"), False)]
    )
    add_extra_js_url(hass, f"{URL_BASE}/{CARD_FILE}?v={VERSION}")
    websocket.async_register(hass)
    hass.http.register_view(ImportView())
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BudgetConfigEntry) -> bool:
    registry_store: Store = Store(hass, STORAGE_VERSION, REGISTRY_KEY, private=True, atomic_writes=True)
    loaded = await registry_store.async_load()
    registry = loaded if loaded and loaded.get("budgets") else spaces.default_registry()
    hub = Hub(registry_store, registry)
    for record in registry["budgets"]:
        hub.spaces[record["id"]] = await async_load_space(hass, record)
    hub.connect()
    if not loaded:
        await registry_store.async_save(registry)
    entry.runtime_data = hub
    await actions.async_apply_region(hass, entry)

    async def refresh(_now: datetime | None = None) -> None:
        for space in list(hub.spaces.values()):
            await actions.async_refresh_prices(hass, entry, space)

    async def record(_now: datetime | None = None) -> None:
        for space in list(hub.spaces.values()):
            await actions.async_record_month(hass, entry, space)

    async def monthly(now: datetime) -> None:
        # Runs if there is an AI to ask or a phone to tell.
        if now.day != 1 or not (entry.options.get("ai_task_entity") or entry.options.get("notify_service")):
            return
        for space in list(hub.spaces.values()):
            try:
                await actions.async_monthly_review(hass, entry, space, hub.name_of(space.id))
            except HomeAssistantError as err:
                _LOGGER.warning("Monthly budget review failed: %s", err)

    await record()
    entry.async_on_unload(async_track_time_change(hass, record, hour=0, minute=5, second=0))
    entry.async_on_unload(async_track_time_change(hass, record, hour=23, minute=55, second=0))
    entry.async_on_unload(async_track_time_interval(hass, refresh, timedelta(hours=6)))
    entry.async_on_unload(async_track_time_change(hass, monthly, hour=9, minute=0, second=0))
    entry.async_create_background_task(hass, refresh(), "home_budget price refresh")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BudgetConfigEntry) -> bool:
    return True

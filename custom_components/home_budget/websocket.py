"""Websocket commands. Only the configured owner may read or change the budget."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import actions, budget, history
from .const import CONF_OWNER, DOMAIN


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_get)
    websocket_api.async_register_command(hass, ws_change)
    websocket_api.async_register_command(hass, ws_refresh)
    websocket_api.async_register_command(hass, ws_simulate)
    websocket_api.async_register_command(hass, ws_history)
    websocket_api.async_register_command(hass, ws_review)


def _view(hass: HomeAssistant, entry) -> dict:
    view = budget.summarise(entry.runtime_data.data, dt_util.now().date())
    view["ai"] = actions.ai_info(hass, entry)
    return view


@callback
def _entry_for(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg_id: int):
    """Return the loaded entry, or send an error and return None."""
    entries = [
        e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED
    ]
    if not entries:
        connection.send_error(msg_id, "not_loaded", "Home Budget is not set up")
        return None
    if connection.user.id != entries[0].data[CONF_OWNER]:
        connection.send_error(msg_id, "unauthorized", "This budget is private")
        return None
    return entries[0]


@websocket_api.websocket_command({vol.Required("type"): "home_budget/get"})
@websocket_api.async_response
async def ws_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    await actions.async_record_month(hass, entry)
    connection.send_result(msg["id"], _view(hass, entry))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "home_budget/change",
        vol.Required("action"): str,
        vol.Required("args"): dict,
    }
)
@websocket_api.async_response
async def ws_change(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    runtime = entry.runtime_data
    today = dt_util.now().date()
    async with runtime.lock:
        try:
            data = budget.apply(runtime.data, msg["action"], msg["args"], today)
        except (ValueError, KeyError, TypeError) as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return
        await runtime.store.async_save(data)
        runtime.data = data
    if msg["action"] == "save" and msg["args"].get("kind") == "holding":
        await actions.async_refresh_prices(hass, entry)
    if msg["action"] == "save" and msg["args"].get("kind") == "bill":
        await actions.async_record_month(hass, entry)
    connection.send_result(msg["id"], _view(hass, entry))


@websocket_api.websocket_command({vol.Required("type"): "home_budget/simulate", vol.Required("args"): dict})
@websocket_api.async_response
async def ws_simulate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read only: what a loan would look like with different payments."""
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    try:
        result = budget.simulate(entry.runtime_data.data, msg["args"], dt_util.now().date())
    except (ValueError, KeyError, TypeError) as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "home_budget/history",
        vol.Optional("delete"): str,
        vol.Optional("dismiss"): str,
        vol.Optional("restore"): bool,
    }
)
@websocket_api.async_response
async def ws_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Imported transactions: list and findings; optionally delete an import or hide a finding."""
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    await actions.async_apply_region(hass, entry)
    runtime = entry.runtime_data
    async with runtime.lock:
        store = runtime.history
        if "delete" in msg:
            store = {**store, "imports": [i for i in store["imports"] if i["id"] != msg["delete"]]}
        if "dismiss" in msg:
            store = {**store, "dismissed": [*store["dismissed"], msg["dismiss"]][-500:]}
        if msg.get("restore"):
            store = {**store, "dismissed": []}
        if store is not runtime.history:
            await runtime.history_store.async_save(store)
            runtime.history = store
    today = dt_util.now().date()
    result = await hass.async_add_executor_job(history.analyse, runtime.history, runtime.data, today)
    connection.send_result(msg["id"], {**result, "imports": history.listing(runtime.history)})


@websocket_api.websocket_command({vol.Required("type"): "home_budget/refresh"})
@websocket_api.async_response
async def ws_refresh(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    await actions.async_refresh_prices(hass, entry)
    connection.send_result(msg["id"], _view(hass, entry))


@websocket_api.websocket_command({vol.Required("type"): "home_budget/review"})
@websocket_api.async_response
async def ws_review(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if (entry := _entry_for(hass, connection, msg["id"])) is None:
        return
    try:
        await actions.async_write_review(hass, entry)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "review_failed", str(err))
        return
    connection.send_result(msg["id"], _view(hass, entry))

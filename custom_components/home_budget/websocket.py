"""Websocket commands. Each budget is private to the people the owner gave access to."""

from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from . import actions, budget, history, spaces
from .runtime import async_load_space
from .const import CONF_OWNER, DOMAIN

BUDGET = {vol.Optional("budget"): str}


@callback
def async_register(hass: HomeAssistant) -> None:
    for command in (ws_get, ws_forecast, ws_combined, ws_change, ws_manage, ws_refresh, ws_simulate, ws_goal, ws_history, ws_review):
        websocket_api.async_register_command(hass, command)


def loaded_entry(hass: HomeAssistant):
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    return entries[0] if entries else None


def sensor_info(hass: HomeAssistant, view: dict) -> dict | None:
    """What the linked balance sensor reads now, for "use this balance"."""
    entity = view["account_meta"]["sensor"]
    if not entity:
        return None
    state = hass.states.get(entity)
    info = {"entity": entity, "state": None, "cents": None, "changed": None}
    if state and state.state not in ("unknown", "unavailable"):
        info["state"], info["changed"] = state.state, state.last_changed.isoformat(timespec="minutes")
        try:
            info["cents"] = round(float(state.state) * 100)
        except ValueError:
            pass
    return info


def view_of(hass: HomeAssistant, entry, space) -> dict:
    view = budget.summarise(space.data, dt_util.now().date(), space.inbound(dt_util.now().date()), later=space.inbound)
    view["ai"] = actions.ai_info(hass, entry)
    view["sensor"] = sensor_info(hass, view)
    return view


async def users_list(hass: HomeAssistant, owner: str) -> list[dict]:
    users = await hass.auth.async_get_users()
    return [
        {"id": u.id, "name": u.name or "User", "owner": u.id == owner}
        for u in users if u.is_active and not u.system_generated
    ]


class Access:
    """Who is asking, which budget, and what they may do there."""

    def __init__(self, hass: HomeAssistant, connection, msg_id: int, msg: dict, need: str = "view") -> None:
        self.ok = False
        self.entry = entry = loaded_entry(hass)
        if entry is None:
            connection.send_error(msg_id, "not_loaded", "Home Budget is not set up")
            return
        self.hub = entry.runtime_data
        self.owner = entry.data[CONF_OWNER]
        self.user = connection.user.id
        self.is_owner = self.user == self.owner
        options = spaces.accessible(self.hub.registry, self.user, self.owner)
        if not options:
            connection.send_error(msg_id, "unauthorized", "This budget is private")
            return
        self.options = options
        wanted = msg.get("budget") or options[0][0]["id"]
        match = [(r, lv) for r, lv in options if r["id"] == wanted]
        if not match:
            connection.send_error(msg_id, "unauthorized", "This budget is private")
            return
        self.record, self.level = match[0]
        if need == "edit" and self.level != "edit":
            connection.send_error(msg_id, "read_only", "You can look at this budget but not change it")
            return
        self.space = self.hub.spaces[self.record["id"]]
        self.ok = True

    def listing(self) -> list[dict]:
        return [{"id": r["id"], "name": r["name"], "level": lv} for r, lv in self.options]


async def payload(hass: HomeAssistant, access: Access) -> dict:
    result = {
        "budget": {"id": access.record["id"], "name": access.record["name"], "level": access.level},
        "budgets": access.listing(),
        "is_owner": access.is_owner,
        "view": view_of(hass, access.entry, access.space),
    }
    if access.is_owner:
        result["users"] = await users_list(hass, access.owner)
        result["access"] = {
            r["id"]: {"view": r["view"], "edit": r["edit"]} for r in access.hub.registry["budgets"]
        }
    return result


@websocket_api.websocket_command({vol.Required("type"): "home_budget/get", **BUDGET})
@websocket_api.async_response
async def ws_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    await actions.async_record_month(hass, access.entry, access.space)
    connection.send_result(msg["id"], await payload(hass, access))


@websocket_api.websocket_command({vol.Required("type"): "home_budget/forecast", vol.Required("month"): str, **BUDGET})
@websocket_api.async_response
async def ws_forecast(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A later month as planned from today's bills, loans and income. Changes nothing."""
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    today = dt_util.now().date()
    try:
        view = budget.forecast(access.space.data, today, msg["month"], access.space.inbound)
    except ValueError as err:
        connection.send_error(msg["id"], "invalid", str(err))
        return
    view["ai"], view["sensor"] = None, None
    connection.send_result(msg["id"], {"view": view})


@websocket_api.websocket_command({vol.Required("type"): "home_budget/combined"})
@websocket_api.async_response
async def ws_combined(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """All the budgets this person may see, added up. Money moving between them is counted once."""
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    today = dt_util.now().date()
    seen = {r["id"] for r, _ in access.options}
    parts, upcoming = [], []
    for record, lv in access.options:
        space = access.hub.spaces[record["id"]]
        view = budget.summarise(space.data, today, space.inbound(today), later=space.inbound)
        account = view["account"]
        # A transfer between two budgets that are both in this view is not money leaving.
        internal = 0
        if account and account["free"] is not None:
            horizon = account["until"] or account["horizon"]
            internal = sum(
                r["month_amount"] for r in view["transfers"]
                if r["due_this_month"] and not r["paid"] and r["to_budget"] in seen and r["due"] < horizon
            )
        parts.append({
            "id": record["id"], "name": record["name"], "level": lv,
            "balance": account["balance"] if account else None,
            "free": None if not account or account["free"] is None else account["free"] + internal,
            "until": account["until"] if account else None,
            "to_pay": view["totals"]["to_pay"], "leftover": view["totals"]["leftover"],
            "pockets": [
                {"id": p["id"], "name": p["name"], "balance": p["balance"],
                 "warn": p["balance"] is None or p["stale"] or bool(p["lowest"] and p["lowest"]["short"])}
                for p in view["pockets"]
            ],
        })
        for row in [*view["bills"], *(r for loan in view["loans"] for r in loan["rows"])]:
            if row.get("due_this_month") is False or row["paid"]:
                continue
            upcoming.append({"budget": record["id"], "budget_name": record["name"], "name": row["name"],
                             "due": row["due"], "amount": row["month_amount"]})
    upcoming.sort(key=lambda r: (r["due"], r["name"]))
    known = [p for p in parts if p["balance"] is not None]
    free = [p["free"] for p in parts if p["free"] is not None]
    connection.send_result(msg["id"], {
        "budgets": parts, "upcoming": upcoming[:12],
        "balance": sum(p["balance"] for p in known) if known else None,
        "pockets": sum(x["balance"] for p in parts for x in p["pockets"] if x["balance"] is not None),
        "free": sum(free) if free else None,
        "to_pay": sum(p["to_pay"] for p in parts), "leftover": sum(p["leftover"] for p in parts),
    })


@websocket_api.websocket_command(
    {vol.Required("type"): "home_budget/change", vol.Required("action"): str, vol.Required("args"): dict, **BUDGET}
)
@websocket_api.async_response
async def ws_change(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    access = Access(hass, connection, msg["id"], msg, "edit")
    if not access.ok:
        return
    runtime = access.space
    args = msg["args"]
    today = dt_util.now().date()
    if msg["action"] == "save" and args.get("kind") == "transfer":
        target = (args.get("item") or {}).get("to_budget")
        reachable = {r["id"] for r, _ in access.options}
        if target not in reachable or target == runtime.id:
            connection.send_error(msg["id"], "invalid_format", "Choose another budget that you can open")
            return
    if msg["action"] == "save" and args.get("kind") == "plan" and (args.get("item") or {}).get("save_from"):
        payer = args["item"]["save_from"]
        reachable = {r["id"] for r, _ in access.options}
        if payer not in reachable or payer == runtime.id:
            connection.send_error(msg["id"], "invalid_format", "Choose another budget that you can open to pay the savings")
            return
    async with runtime.lock:
        try:
            data = budget.apply(runtime.data, msg["action"], args, today)
        except (ValueError, KeyError, TypeError) as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return
        await runtime.store.async_save(data)
        runtime.data = data
    if msg["action"] == "save" and args.get("kind") == "holding":
        await actions.async_refresh_prices(hass, access.entry, runtime)
    if msg["action"] == "save" and args.get("kind") == "bill":
        await actions.async_record_month(hass, access.entry, runtime)
    connection.send_result(msg["id"], await payload(hass, access))


@websocket_api.websocket_command({vol.Required("type"): "home_budget/simulate", vol.Required("args"): dict, **BUDGET})
@websocket_api.async_response
async def ws_simulate(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read only: what a loan would look like with different payments."""
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    try:
        result = budget.simulate(access.space.data, msg["args"], dt_util.now().date())
    except (ValueError, KeyError, TypeError) as err:
        connection.send_error(msg["id"], "invalid_format", str(err))
        return
    connection.send_result(msg["id"], result)


@websocket_api.websocket_command({vol.Required("type"): "home_budget/goal", vol.Required("args"): dict, **BUDGET})
@websocket_api.async_response
async def ws_goal(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read only: how a savings goal fits this budget."""
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    try:
        result = budget.goal_plan(access.space.data, msg["args"], dt_util.now().date())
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
        **BUDGET,
    }
)
@websocket_api.async_response
async def ws_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Imported transactions: list and findings; optionally delete an import or hide a finding."""
    changing = any(k in msg for k in ("delete", "dismiss", "restore"))
    access = Access(hass, connection, msg["id"], msg, "edit" if changing else "view")
    if not access.ok:
        return
    await actions.async_apply_region(hass, access.entry)
    runtime = access.space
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


@websocket_api.websocket_command({vol.Required("type"): "home_budget/refresh", **BUDGET})
@websocket_api.async_response
async def ws_refresh(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    access = Access(hass, connection, msg["id"], msg, "edit")
    if not access.ok:
        return
    await actions.async_refresh_prices(hass, access.entry, access.space)
    connection.send_result(msg["id"], await payload(hass, access))


@websocket_api.websocket_command({vol.Required("type"): "home_budget/review", **BUDGET})
@websocket_api.async_response
async def ws_review(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    access = Access(hass, connection, msg["id"], msg, "edit")
    if not access.ok:
        return
    try:
        await actions.async_write_review(hass, access.entry, access.space)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "review_failed", str(err))
        return
    connection.send_result(msg["id"], await payload(hass, access))


@websocket_api.websocket_command(
    {vol.Required("type"): "home_budget/manage", vol.Required("action"): str, vol.Required("args"): dict, **BUDGET}
)
@websocket_api.async_response
async def ws_manage(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Add, rename, delete budgets and set who can open them. Only the owner may do this."""
    access = Access(hass, connection, msg["id"], msg)
    if not access.ok:
        return
    if not access.is_owner:
        connection.send_error(msg["id"], "unauthorized", "Only the owner can manage budgets")
        return
    hub, args, action = access.hub, msg["args"], msg["action"]
    known = {u["id"] for u in await users_list(hass, access.owner)}
    today = dt_util.now().date()
    selected = access.record["id"]
    async with hub.lock:
        try:
            registry = hub.registry
            if action == "add":
                registry, record = spaces.add(registry, args.get("name"), args.get("view"), args.get("edit"), known)
                hub.spaces[record["id"]] = await async_load_space(hass, record)
                selected = record["id"]
            elif action == "rename":
                registry = spaces.rename(registry, args.get("id"), args.get("name"))
            elif action == "access":
                registry = spaces.set_access(registry, args.get("id"), args.get("view"), args.get("edit"), known)
            elif action == "delete":
                registry, record = spaces.remove(registry, args.get("id"))
                space = hub.spaces.pop(record["id"])
                for other in hub.spaces.values():  # plans that were saved for from the deleted budget now save from their own
                    if any(p.get("save_from") == record["id"] for p in other.data["plans"]):
                        other.data = {**other.data, "plans": [{**p, "save_from": ""} if p.get("save_from") == record["id"] else p for p in other.data["plans"]]}
                        await other.store.async_save(other.data)
                await space.store.async_remove()
                await space.history_store.async_remove()
                selected = registry["budgets"][0]["id"]
            elif action == "move":
                source, target = hub.spaces.get(args.get("from")), hub.spaces.get(args.get("to"))
                if not source or not target or source is target:
                    raise ValueError("Choose two different budgets")
                first, second = sorted((source, target), key=lambda s: s.id)
                async with first.lock, second.lock:
                    left, item = budget.take_item(source.data, args.get("kind"), args.get("id"))
                    if args["kind"] == "plan" and item.get("save_from") == target.id:
                        item = {**item, "save_from": ""}  # it now lives where its savings come from
                    moved = budget.put_item(target.data, args["kind"], item, today)
                    budget.record_month(left, today)
                    await target.store.async_save(moved)
                    await source.store.async_save(left)
                    target.data, source.data = moved, left
                selected = source.id
            else:
                raise ValueError("Unknown action")
        except (ValueError, KeyError, TypeError) as err:
            connection.send_error(msg["id"], "invalid_format", str(err))
            return
        if registry is not hub.registry:
            await hub.registry_store.async_save(registry)
            hub.registry = registry
        hub.connect()
    access = Access(hass, connection, msg["id"], {"budget": selected})
    if access.ok:
        connection.send_result(msg["id"], await payload(hass, access))

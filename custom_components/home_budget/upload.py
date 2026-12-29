"""File upload for statement import. Only the budget owner may use it."""

from __future__ import annotations

import json
from typing import Any

from aiohttp import web

from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView
from homeassistant.config_entries import ConfigEntryState
from homeassistant.util import dt as dt_util

from . import history, importer, region, spaces
from .const import CONF_OWNER, DOMAIN


class ImportView(HomeAssistantView):
    """POST a statement to preview it, or with commit=1 to keep its transactions."""

    url = "/api/home_budget/import"
    name = "api:home_budget:import"
    requires_auth = True

    async def post(self, request: web.Request) -> web.Response:
        hass = request.app[KEY_HASS]
        entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
        if not entries:
            return self.json_message("This budget is private", 403)
        hub = entries[0].runtime_data
        allowed = {
            r["id"] for r, lv in spaces.accessible(hub.registry, request[KEY_HASS_USER].id, entries[0].data[CONF_OWNER]) if lv == "edit"
        }
        if not allowed:
            return self.json_message("This budget is private", 403)
        if (request.content_length or 0) > importer.MAX_BYTES + 64 * 1024:
            return self.json_message("The file is larger than 8 MB", 413)
        fields: dict[str, Any] = {}
        raw, filename = b"", ""
        try:
            reader = await request.multipart()
            while (part := await reader.next()) is not None:
                if part.name == "file":
                    filename = part.filename or "statement"
                    chunks = bytearray()
                    while chunk := await part.read_chunk():
                        chunks += chunk
                        if len(chunks) > importer.MAX_BYTES:
                            return self.json_message("The file is larger than 8 MB", 413)
                    raw = bytes(chunks)
                else:
                    fields[part.name] = await part.text()
            budget_id = fields.get("budget") or (sorted(allowed)[0] if len(allowed) == 1 else hub.registry["budgets"][0]["id"])
            if budget_id not in allowed:
                return self.json_message("This budget is private", 403)
            runtime = hub.spaces[budget_id]
            settings = json.loads(fields.get("settings") or "{}")
            if not isinstance(settings, dict):
                raise ValueError("Bad settings")
            result = await hass.async_add_executor_job(
                importer.parse, filename, raw, settings, region.current.country, region.current.currency
            )
            if fields.get("commit") != "1":
                rows = result.pop("rows")
                days = [r["date"] for r in rows]
                result.update(
                    count=len(rows), preview=rows[:12], first=min(days, default=None), last=max(days, default=None),
                    money_in=sum(r["amount"] for r in rows if r["amount"] > 0),
                    money_out=-sum(r["amount"] for r in rows if r["amount"] < 0),
                )
                return self.json(result)
            if not result["rows"]:
                raise ValueError("Nothing to import. Check the columns and sections.")
            async with runtime.lock:
                updated, skipped = history.add_import(
                    runtime.history, fields.get("name", ""), fields.get("account", ""), filename, result["rows"], dt_util.now().date()
                )
                await runtime.history_store.async_save(updated)
                runtime.history = updated
        except (ValueError, TypeError, json.JSONDecodeError) as err:
            return self.json_message(str(err), 400)
        return self.json({"imported": len(result["rows"]) - skipped, "skipped": skipped})

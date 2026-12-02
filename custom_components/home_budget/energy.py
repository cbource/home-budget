"""Monthly electricity cost from the Energy dashboard's own cost statistics."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util


async def async_monthly(hass: HomeAssistant) -> dict:
    """Return {"YYYY-MM": {"cost": cents, "export": cents}} for recent months."""
    from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415
    from homeassistant.components.recorder import get_instance  # noqa: PLC0415
    from homeassistant.components.recorder.statistics import statistics_during_period  # noqa: PLC0415

    prefs = (await async_get_manager(hass)).data or {}
    generated = (hass.data.get("energy") or {}).get("cost_sensors", {})
    ids: dict[str, str] = {}
    for source in prefs.get("energy_sources", []):
        if source.get("type") != "grid":
            continue
        for kind, stat, meter in (("cost", "stat_cost", "stat_energy_from"), ("export", "stat_compensation", "stat_energy_to")):
            if found := source.get(stat) or generated.get(source.get(meter)):
                ids[found] = kind
    if not ids:
        return {}
    start = dt_util.start_of_local_day().replace(day=1) - timedelta(days=75)
    start = dt_util.start_of_local_day(start.replace(day=1))
    rows = await get_instance(hass).async_add_executor_job(
        statistics_during_period, hass, dt_util.as_utc(start), None, set(ids), "month", None, {"change"}
    )
    months: dict[str, dict] = {}
    for statistic, values in rows.items():
        for value in values:
            month = dt_util.as_local(dt_util.utc_from_timestamp(value["start"])).strftime("%Y-%m")
            entry = months.setdefault(month, {"cost": 0, "export": 0})
            entry[ids[statistic]] += round((value.get("change") or 0) * 100)
    return months

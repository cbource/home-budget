"""Banking days for the configured country.

Closed: that country's weekend, public and bank holidays. Where banks differ from
the holiday library, a country can add rules (Ireland: Good Friday, weekday
substitutes and announced extra days). Without a known country only weekends are
skipped.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

import holidays

try:
    from . import region
except ImportError:  # tests import the modules directly
    import region

# https://businessbanking.bankofireland.com/payments-and-cards/online-banking/business-online/christmas-payments/
EXTRA_CLOSED = {date(2026, 12, 29)}
FIXED = ((1, 1), (3, 17), (12, 25), (12, 26))


@lru_cache(maxsize=64)
def _calendar(country: str, subdivision: str | None, year: int) -> tuple[frozenset[int], frozenset[date], frozenset[date]]:
    """(weekend weekdays, closed dates, weekend days that are worked) for a year."""
    try:
        base = holidays.country_holidays(country, subdiv=subdivision, years=year)
        len(base)  # generate the year
        categories = tuple(c for c in ("public", "bank") if c in base.supported_categories) or ("public",)
        if country == "IE":
            categories = ("public", "optional")  # optional is Good Friday
        found = holidays.country_holidays(country, subdiv=subdivision, years=year, categories=categories)
        days = set(found)
        base = holidays.country_holidays(country, subdiv=subdivision, years=year)
    except (NotImplementedError, KeyError, ValueError):
        return frozenset({5, 6}), frozenset(), frozenset()
    weekend = frozenset(base.weekend)
    if country == "IE":
        days |= {d for d in EXTRA_CLOSED if d.year == year}
        for month, number in FIXED:
            day = date(year, month, number)
            if day.weekday() >= 5:
                while day.weekday() >= 5 or day in days:
                    day += timedelta(days=1)
                days.add(day)
    # Some countries (China) move working days onto a weekend.
    made_up = frozenset(d for d in getattr(base, "weekend_workdays", ()) if d.year == year)
    return weekend, frozenset(days), made_up


def calendar_for(year: int) -> tuple[frozenset[int], frozenset[date], frozenset[date]]:
    return _calendar(region.current.country, region.current.subdivision, year)


def closed_days(year: int) -> frozenset[date]:
    return calendar_for(year)[1]


def is_working(day: date) -> bool:
    weekend, closed, made_up = calendar_for(day.year)
    return day in made_up or (day.weekday() not in weekend and day not in closed)


def next_working(day: date) -> date:
    for _ in range(40):
        if is_working(day):
            break
        day += timedelta(days=1)
    return day


def previous_working(day: date) -> date:
    for _ in range(40):
        if is_working(day):
            break
        day -= timedelta(days=1)
    return day

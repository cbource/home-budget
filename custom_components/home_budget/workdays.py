"""Irish bank processing days.

Closed: weekends, public holidays, Good Friday, weekday substitutes for fixed
holidays that land on a weekend, and extra days announced by banks.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

import holidays

# https://businessbanking.bankofireland.com/payments-and-cards/online-banking/business-online/christmas-payments/
EXTRA_CLOSED = {date(2026, 12, 29)}
FIXED = ((1, 1), (3, 17), (12, 25), (12, 26))


@lru_cache(maxsize=16)
def closed_days(year: int) -> frozenset[date]:
    days = set(holidays.country_holidays("IE", years=year, categories=("public", "optional")))
    days |= {d for d in EXTRA_CLOSED if d.year == year}
    for month, number in FIXED:
        day = date(year, month, number)
        if day.weekday() >= 5:
            while day.weekday() >= 5 or day in days:
                day += timedelta(days=1)
            days.add(day)
    return frozenset(days)


def is_working(day: date) -> bool:
    return day.weekday() < 5 and day not in closed_days(day.year)


def next_working(day: date) -> date:
    while not is_working(day):
        day += timedelta(days=1)
    return day


def previous_working(day: date) -> date:
    while not is_working(day):
        day -= timedelta(days=1)
    return day

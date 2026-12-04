"""Holdings valuation and rough tax estimates. Pure Python.

Without a preset a single flat rate applies to the net gain. The Ireland preset: exit tax 41% before 2026, 38% in 2026, 35% from 2027 (Budget 2027);
CGT 33% before 7 October 2026, 31% from then, first 1,270 euro a year exempt.
"""

from __future__ import annotations

from datetime import date

try:
    from . import region
except ImportError:  # tests import the modules directly
    import region

CGT_EXEMPTION = 127_000  # cents
KINDS = ("etf", "share", "other")


def exit_rate(day: date) -> float:
    if day < date(2026, 1, 1):
        return 0.41
    return 0.38 if day < date(2027, 1, 1) else 0.35


def cgt_rate(day: date) -> float:
    return 0.33 if day < date(2026, 10, 7) else 0.31


def anniversary(bought: date, years: int) -> date:
    try:
        return bought.replace(year=bought.year + years)
    except ValueError:  # 29 February
        return bought.replace(year=bought.year + years, day=28)


def next_deemed(bought: date, today: date) -> date:
    years = 8
    while anniversary(bought, years) < today:
        years += 8
    return anniversary(bought, years)


def holding_status(holding: dict, prices: dict, today: date) -> dict:
    quote = prices.get(holding["symbol"], {})
    if quote.get("base", "EUR") != region.current.currency:
        quote = {}  # looked up before the currency changed
    manual = holding.get("manual_price")
    price = manual if manual is not None else quote.get("eur")
    lots = []
    for lot in sorted(holding["lots"], key=lambda item: item["date"]):
        value = None if price is None else round(lot["units"] * price * 100)
        gain = None if value is None else value - lot["cost"]
        row = {**lot, "value": value, "gain": gain, "deemed": None, "deemed_tax": None}
        if holding["kind"] == "etf" and region.current.preset == "IE":
            when = next_deemed(date.fromisoformat(lot["date"]), today)
            row["deemed"] = when.isoformat()
            if gain is not None:
                row["deemed_tax"] = round(max(gain, 0) * exit_rate(when))
        lots.append(row)
    cost = sum(lot["cost"] for lot in lots)
    value = None if price is None else sum(lot["value"] for lot in lots)
    exit_tax = 0
    if holding["kind"] == "etf" and price is not None and region.current.preset == "IE":
        # Losses are not set against gains under exit tax.
        exit_tax = round(sum(max(lot["gain"], 0) for lot in lots) * exit_rate(today))
    upcoming = [lot for lot in lots if lot["deemed"]]
    first = min(upcoming, key=lambda lot: lot["deemed"]) if upcoming else None
    return {
        **{key: holding[key] for key in ("id", "name", "symbol", "kind")},
        "manual_price": manual,
        "units": sum(lot["units"] for lot in lots),
        "price": price,
        "price_at": None if manual is not None else quote.get("at"),
        "listing": None if manual is not None else quote.get("listing"),
        "price_error": None if manual is not None else quote.get("error"),
        "cost": cost,
        "value": value,
        "gain": None if value is None else value - cost,
        "exit_tax": exit_tax,
        "deemed": first["deemed"] if first else None,
        "deemed_tax": first["deemed_tax"] if first else None,
        "lots": lots,
    }


def portfolio(holdings: list[dict], today: date) -> dict:
    priced = [h for h in holdings if h["value"] is not None]
    if region.current.preset != "IE":
        # A single flat rate on the net gain; no allowances or special rules.
        taxed = sum(h["gain"] for h in priced if h["kind"] in ("etf", "share"))
        tax = round(max(taxed, 0) * region.current.gains_tax)
        return {
            "cost": sum(h["cost"] for h in priced), "value": sum(h["value"] for h in priced),
            "gain": sum(h["gain"] for h in priced), "exit_tax": 0, "cgt": 0, "tax": tax,
            "unpriced": len(holdings) - len(priced), "exit_rate": 0, "cgt_rate": region.current.gains_tax,
        }
    share_gain = sum(h["gain"] for h in priced if h["kind"] == "share")
    cgt = round(max(share_gain - CGT_EXEMPTION, 0) * cgt_rate(today))
    exit_tax = sum(h["exit_tax"] for h in priced)
    return {
        "cost": sum(h["cost"] for h in priced),
        "value": sum(h["value"] for h in priced),
        "gain": sum(h["gain"] for h in priced),
        "exit_tax": exit_tax,
        "cgt": cgt,
        "tax": exit_tax + cgt,
        "unpriced": len(holdings) - len(priced),
        "exit_rate": exit_rate(today),
        "cgt_rate": cgt_rate(today),
    }

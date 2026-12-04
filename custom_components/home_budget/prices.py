"""Price lookup from Yahoo Finance's unofficial chart endpoint. Only symbols are sent."""

from __future__ import annotations

import asyncio
import re
from urllib.parse import quote

import aiohttp

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?range=1d&interval=1d"
SEARCH = "https://query2.finance.yahoo.com/v1/finance/search?q={}&quotesCount=10&newsCount=0"
HEADERS = {"User-Agent": "Mozilla/5.0"}
ISIN = re.compile(r"[A-Z]{2}[A-Z0-9]{9}[0-9]")
# Exchanges to try, by budget currency, when looking up an ISIN.
SUFFIXES = {
    "EUR": (".DE", ".AS", ".PA", ".MI"), "GBP": (".L",), "CHF": (".SW",), "SEK": (".ST",), "NOK": (".OL",),
    "DKK": (".CO",), "PLN": (".WA",), "CAD": (".TO",), "AUD": (".AX",),
}
MINOR = {"GBp": "GBP", "GBX": "GBP", "ZAc": "ZAR", "ILA": "ILS"}


async def _quote(session: aiohttp.ClientSession, symbol: str) -> tuple[float, str]:
    async with session.get(
        URL.format(quote(symbol, safe="")),
        headers=HEADERS,
        timeout=aiohttp.ClientTimeout(total=15),
    ) as response:
        response.raise_for_status()
        meta = (await response.json(content_type=None))["chart"]["result"][0]["meta"]
    return float(meta["regularMarketPrice"]), meta["currency"]


def _in_major(price: float, currency: str) -> tuple[float, str]:
    return (price / 100, MINOR[currency]) if currency in MINOR else (price, currency)


async def _resolve(session: aiohttp.ClientSession, isin: str, base: str) -> tuple[str, float, str]:
    """Find a priced listing for an ISIN, preferring one quoted in the budget's currency."""
    async with session.get(SEARCH.format(isin), headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as response:
        response.raise_for_status()
        found = [row["symbol"] for row in (await response.json(content_type=None)).get("quotes", []) if row.get("symbol")]
    # Searching an ISIN tends to return one line; try its twins on local exchanges first.
    twins = [s.split(".")[0] + suffix for s in found if not s.startswith(isin) for suffix in SUFFIXES.get(base, ())]
    for wanted_base, candidates in ((True, twins + found), (False, found)):
        for symbol in candidates:
            try:
                price, currency = await _quote(session, symbol)
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, TypeError, ValueError):
                continue
            if _in_major(price, currency)[1] == base or not wanted_base:
                return symbol, price, currency
    raise ValueError("No listing found")


async def fetch(session: aiohttp.ClientSession, symbols: set[str], now: str, base: str = "EUR") -> dict:
    """Return {symbol: {eur, base, price, currency, at}} or {symbol: {error}}.

    "eur" is the price in the budget currency; the name is kept for stored data.
    """
    rates: dict[str, float] = {base: 1.0}
    result = {}
    for symbol in sorted(symbols):
        try:
            listing = None
            if ISIN.fullmatch(symbol):
                listing, price, currency = await _resolve(session, symbol, base)
            else:
                price, currency = await _quote(session, symbol)
            price, currency = _in_major(price, currency)
            if currency not in rates:
                rates[currency] = (await _quote(session, f"{currency}{base}=X"))[0]
            result[symbol] = {"eur": price * rates[currency], "base": base, "price": price, "currency": currency, "at": now}
            if listing:
                result[symbol]["listing"] = listing
        except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, TypeError, ValueError):
            result[symbol] = {"error": "Price lookup failed"}
    return result

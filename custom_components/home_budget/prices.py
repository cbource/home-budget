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
EURO_SUFFIXES = (".DE", ".AS", ".PA", ".MI")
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


async def _resolve(session: aiohttp.ClientSession, isin: str) -> tuple[str, float, str]:
    """Find a priced listing for an ISIN, preferring one quoted in euro."""
    async with session.get(SEARCH.format(isin), headers=HEADERS, timeout=aiohttp.ClientTimeout(total=15)) as response:
        response.raise_for_status()
        found = [row["symbol"] for row in (await response.json(content_type=None)).get("quotes", []) if row.get("symbol")]
    # Searching an ISIN tends to return a London line; try its euro-exchange twins first.
    twins = [s.split(".")[0] + suffix for s in found if not s.startswith(isin) for suffix in EURO_SUFFIXES]
    for wanted_euro, candidates in ((True, twins + found), (False, found)):
        for symbol in candidates:
            try:
                price, currency = await _quote(session, symbol)
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, TypeError, ValueError):
                continue
            if currency == "EUR" or not wanted_euro:
                return symbol, price, currency
    raise ValueError("No listing found")


async def fetch(session: aiohttp.ClientSession, symbols: set[str], now: str) -> dict:
    """Return {symbol: {eur, price, currency, at}} or {symbol: {error}}."""
    rates: dict[str, float] = {"EUR": 1.0}
    result = {}
    for symbol in sorted(symbols):
        try:
            listing = None
            if ISIN.fullmatch(symbol):
                listing, price, currency = await _resolve(session, symbol)
            else:
                price, currency = await _quote(session, symbol)
            if currency in MINOR:
                price, currency = price / 100, MINOR[currency]
            if currency not in rates:
                rates[currency] = (await _quote(session, f"{currency}EUR=X"))[0]
            result[symbol] = {"eur": price * rates[currency], "price": price, "currency": currency, "at": now}
            if listing:
                result[symbol]["listing"] = listing
        except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, TypeError, ValueError):
            result[symbol] = {"error": "Price lookup failed"}
    return result

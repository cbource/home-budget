"""Price lookup with a stand-in for Yahoo; no network."""

import asyncio

import prices


class Reply:
    def __init__(self, body):
        self.body = body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self):
        if self.body is None:
            raise prices.aiohttp.ClientError()

    async def json(self, content_type=None):
        return self.body


class Session:
    def __init__(self, listings, found):
        self.listings, self.found, self.asked = listings, found, []

    def get(self, url, **kwargs):
        self.asked.append(url)
        if "search" in url:
            return Reply({"quotes": [{"symbol": s} for s in self.found]})
        symbol = url.split("/chart/")[1].split("?")[0]
        if symbol not in self.listings:
            return Reply(None)
        price, currency = self.listings[symbol]
        return Reply({"chart": {"result": [{"meta": {"regularMarketPrice": price, "currency": currency}}]}})


def test_isin_prefers_a_euro_listing():
    session = Session({"ABC.L": (20.0, "USD"), "ABC.DE": (18.0, "EUR")}, ["ABC.L"])
    row = asyncio.run(prices.fetch(session, {"XS0000000001"}, "now"))["XS0000000001"]
    assert row["eur"] == 18.0 and row["listing"] == "ABC.DE"


def test_isin_falls_back_to_a_converted_listing():
    session = Session({"ABC.L": (20.0, "USD"), "USDEUR=X".replace("=", "%3D"): (0.9, "EUR")}, ["ABC.L"])
    row = asyncio.run(prices.fetch(session, {"XS0000000001"}, "now"))["XS0000000001"]
    assert row["eur"] == 18.0 and row["listing"] == "ABC.L"


def test_unknown_isin_reports_an_error():
    row = asyncio.run(prices.fetch(Session({}, []), {"XS0000000001"}, "now"))["XS0000000001"]
    assert row == {"error": "Price lookup failed"}

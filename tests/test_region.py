"""Other countries and currencies. All figures are made up."""

import asyncio
from datetime import date

import budget
import insights
import investments
import prices
import pytest
import region
import workdays
from test_budget import add, bill
from test_prices import Session


def use(**kw):
    region.configure(region.Region(**kw))


def test_nothing_is_country_specific_until_configured():
    plain = region.Region()
    assert plain.country == "" and plain.preset is None and plain.savings_tax == 0 and plain.gains_tax == 0


def test_a_preset_applies_automatically_and_can_be_overridden():
    assert region.current.preset == "IE" and region.current.savings_tax == 0.33
    use(country="IE", tax_mode="flat", savings_tax_rate=0.1)
    assert region.current.preset is None and region.current.savings_tax == 0.1
    use(country="IE", tax_mode="none", savings_tax_rate=0.1, gains_tax_rate=0.2)
    assert region.current.savings_tax == 0 and region.current.gains_tax == 0
    use(country="IE")
    assert workdays.next_working(date(2026, 12, 25)) == date(2026, 12, 30)


def test_english_bank_holidays_and_pounds():
    use(country="GB", subdivision="ENG", currency="GBP")
    assert workdays.next_working(date(2026, 12, 25)) == date(2026, 12, 29)
    assert workdays.is_working(date(2026, 3, 17))  # not a holiday in England
    data = bill(date(2026, 12, 4), amount=123456)
    view = budget.summarise(data, date(2026, 12, 4))
    assert view["region"]["currency"] == "GBP" and "£1,234.56" in insights.management({**view, "income_plan": {**view["income_plan"], "income": 1}})
    assert insights.euro(-123456) == "-£1,234.56"


def test_friday_saturday_weekend():
    use(country="SA", currency="SAR")
    assert not workdays.is_working(date(2026, 12, 4))  # Friday
    assert workdays.is_working(date(2026, 12, 6))  # Sunday
    assert insights.euro(500) == "SAR 5.00"


def test_unknown_country_skips_weekends_only():
    use(country="", currency="XYZ")
    assert workdays.next_working(date(2026, 12, 25)) == date(2026, 12, 25)
    assert workdays.next_working(date(2026, 12, 26)) == date(2026, 12, 28)


def test_currency_without_decimals():
    use(country="JP", currency="JPY")
    assert insights.euro(150000) == "¥1,500"


def holding(today):
    item = {"name": "Fund", "symbol": "", "kind": "etf", "manual_price": 20.0,
            "lots": [{"date": "2020-01-01", "units": 100, "cost": 100000}]}
    return budget.apply(budget.empty_data(), "save", {"kind": "holding", "item": item}, today)


def test_irish_tax_rules_stay_in_ireland():
    today = date(2026, 12, 4)
    use(country="DE", currency="EUR")
    view = budget.summarise(holding(today), today)
    assert view["holdings"][0]["deemed"] is None and view["portfolio"]["tax"] == 0
    use(country="DE", currency="EUR", gains_tax_rate=0.25)
    assert budget.summarise(holding(today), today)["portfolio"]["tax"] == 25000
    use(country="IE")
    assert budget.summarise(holding(today), today)["holdings"][0]["deemed"] == "2028-01-01"


@pytest.mark.parametrize(("settings", "gain"), [({"country": "FR"}, 1000), ({"country": "FR", "savings_tax_rate": 0.3}, 700), ({"country": "IE"}, 670)])
def test_interest_tax_by_country(settings, gain):
    use(**settings)
    data = add(budget.empty_data(), "savings", date(2026, 12, 4), name="Pot", balance=100000, rate=12.0)
    assert budget.summarise(data, date(2027, 1, 5))["savings"][0]["balance"] == 100000 + gain


def test_prices_convert_to_the_budget_currency():
    session = Session({"ABC": (100.0, "USD"), "USDGBP%3DX": (0.75, "GBP")}, [])
    row = asyncio.run(prices.fetch(session, {"ABC"}, "now", "GBP"))["ABC"]
    assert row["eur"] == 75.0 and row["base"] == "GBP"


def test_london_pence_need_no_conversion_in_pounds():
    row = asyncio.run(prices.fetch(Session({"ABC.L": (1234.0, "GBp")}, []), {"ABC.L"}, "now", "GBP"))["ABC.L"]
    assert row["eur"] == 12.34


def test_a_price_in_the_old_currency_is_ignored():
    stored = {"id": "a", "name": "F", "symbol": "ABC", "kind": "share", "lots": [{"date": "2026-01-01", "units": 1, "cost": 100}]}
    use(country="GB", currency="GBP")
    row = investments.holding_status(stored, {"ABC": {"eur": 9.0}}, date(2026, 12, 4))
    assert row["value"] is None


def test_china_make_up_working_weekends_are_working_days():
    use(country="CN", currency="CNY")
    assert date(2026, 2, 14).weekday() == 5 and workdays.is_working(date(2026, 2, 14))
    assert not workdays.is_working(date(2026, 2, 21))
    assert workdays.next_working(date(2026, 10, 10)) == date(2026, 10, 10)


@pytest.mark.parametrize("country", "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE US GB CN JP".split())
def test_requested_countries_have_a_holiday_calendar(country):
    use(country=country)
    assert workdays.closed_days(2027)

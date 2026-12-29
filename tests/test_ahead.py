"""Looking at later months, and bills, income and loans that start or stop on a date. All figures are made up."""

from datetime import date

import pytest

import budget
from test_budget import add

TODAY = date(2026, 12, 8)  # a Tuesday


def base():
    data = add(budget.empty_data(), "income", TODAY, name="Pay", amount=300000, day=25, every=1)
    data = add(data, "bill", TODAY, name="Rent", amount=100000, day=3, every=1)
    return data


def names(rows, month_rows=True):
    return [r["name"] for r in rows if r["due_this_month"] or not month_rows]


def test_a_bill_that_starts_later_is_missing_until_then():
    data = add(base(), "bill", TODAY, name="Gym", amount=3000, day=12, every=1, starts="2027-03-01")
    assert "Gym" not in names(budget.forecast(data, TODAY, "2027-02")["bills"])
    assert "Gym" in names(budget.forecast(data, TODAY, "2027-03")["bills"])
    assert "Gym" in names(budget.forecast(data, TODAY, "2027-04")["bills"])
    now = budget.summarise(data, TODAY)
    gym = next(r for r in now["bills"] if r["name"] == "Gym")
    assert gym["state"] == "upcoming" and gym["starts"] == "2027-03-01"
    assert now["totals"]["bills"] == 100000


def test_a_bill_that_ends_stops_after_its_last_day():
    data = add(base(), "bill", TODAY, name="Course", amount=5000, day=12, every=1, ends="2027-02-20")
    assert "Course" in names(budget.forecast(data, TODAY, "2027-02")["bills"])
    later = budget.forecast(data, TODAY, "2027-03")
    assert "Course" not in names(later["bills"])
    ended = next(r for r in later["bills"] if r["name"] == "Course")
    assert ended["state"] == "ended" and later["totals"]["bills"] == 100000


def test_an_end_date_inside_the_month_cuts_off_later_payments():
    data = add(base(), "bill", TODAY, name="Course", amount=5000, day=28, every=1, ends="2027-02-20")
    assert "Course" not in names(budget.forecast(data, TODAY, "2027-02")["bills"])


def test_an_income_that_ends_is_not_the_next_pay():
    data = add(budget.empty_data(), "income", TODAY, name="Old job", amount=200000, day=25, every=1, ends="2026-12-10")
    data = budget.apply(data, "set_account", {"balance": 50000}, TODAY)
    view = budget.summarise(data, TODAY)
    assert view["totals"]["income"] == 0
    assert view["account"]["until"] is None


def test_the_end_date_cannot_come_before_the_start_date():
    with pytest.raises(ValueError):
        add(budget.empty_data(), "bill", TODAY, name="x", amount=100, day=1, starts="2027-05-01", ends="2027-04-01")
    with pytest.raises(ValueError):
        add(budget.empty_data(), "bill", TODAY, name="x", amount=100, day=1, ends="soon")


def loan(**kw):
    item = {"name": "Car", "balance": 120000, "payment": 20000, "rate": 0, "day": 10, **kw}
    return add(budget.empty_data(), "loan", TODAY, **item)


def test_a_loan_finishes_by_itself_in_a_later_month():
    data = loan()
    done = budget.forecast(data, TODAY, "2027-06")
    assert done["loans"][0]["balance"] == 0 and done["loans"][0]["rows"] == [] and done["totals"]["debt"] == 0
    mid = budget.forecast(data, TODAY, "2027-01")["loans"][0]
    assert mid["balance"] == 100000 and mid["rows"][0]["month_amount"] == 20000


def test_a_loan_that_starts_later_is_not_debt_yet():
    data = loan(starts="2027-02-01")
    now = budget.summarise(data, TODAY)
    assert now["loans"][0]["state"] == "upcoming" and now["totals"]["debt"] == 0
    assert now["totals"]["loan_payments"] == 0
    feb = budget.forecast(data, TODAY, "2027-02")
    assert feb["totals"]["loan_payments"] == 20000 and feb["loans"][0]["balance"] == 120000
    mar = budget.forecast(data, TODAY, "2027-03")
    assert mar["loans"][0]["balance"] == 100000


def test_a_loan_with_an_end_date_is_cleared_after_it():
    data = loan(ends="2027-01-31")
    jan = budget.forecast(data, TODAY, "2027-01")
    assert jan["totals"]["loan_payments"] == 20000
    feb = budget.forecast(data, TODAY, "2027-02")["loans"][0]
    assert feb["state"] == "ended" and feb["balance"] == 0 and feb["rows"] == []
    assert budget.forecast(data, TODAY, "2027-02")["totals"]["debt"] == 0


def test_a_forecast_shows_everything_as_still_to_come():
    data = base()
    view = budget.forecast(data, TODAY, "2027-01")
    assert view["totals"]["paid"] == 0 and view["totals"]["to_pay"] == 100000
    assert not any(r["paid"] for r in view["bills"] + view["incomes"])
    assert view["month"] == "2027-01" and view["today"] == TODAY.isoformat()


def test_the_balance_is_carried_forward_month_by_month():
    data = budget.apply(base(), "set_account", {"balance": 50000}, TODAY)
    now = budget.summarise(data, TODAY)
    january = budget.forecast(data, TODAY, "2027-01")
    assert january["forecast"]["start_balance"] == now["account"]["end"]
    assert january["forecast"]["end_balance"] == now["account"]["end"] + 200000
    feb = budget.forecast(data, TODAY, "2027-02")
    assert feb["forecast"]["start_balance"] == january["forecast"]["end_balance"]
    assert feb["forecast"]["months_ahead"] == 2


def test_no_balance_means_no_projection():
    view = budget.forecast(base(), TODAY, "2027-01")
    assert view["forecast"]["end_balance"] is None


def test_only_later_months_up_to_three_years_ahead():
    for month in ("2026-12", "2026-11", "2030-01"):
        with pytest.raises(ValueError):
            budget.forecast(base(), TODAY, month)
    budget.forecast(base(), TODAY, "2029-12")


def test_a_later_month_can_have_its_own_amount():
    data = base()
    rent = data["bills"][0]["id"]
    data = budget.apply(data, "set_month_amount", {"kind": "bill", "id": rent, "period": "2027-03", "amount": 110000}, TODAY)
    assert budget.forecast(data, TODAY, "2027-03")["totals"]["bills"] == 110000
    assert budget.forecast(data, TODAY, "2027-04")["totals"]["bills"] == 100000
    with pytest.raises(ValueError):
        budget.apply(data, "set_month_amount", {"kind": "bill", "id": rent, "period": "2031-01", "amount": 1}, TODAY)


def test_the_forecast_changes_nothing():
    data = base()
    before = repr(data)
    budget.forecast(data, TODAY, "2027-06")
    assert repr(data) == before

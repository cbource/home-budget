"""Free money counts only what leaves before the next income. All figures are made up."""

from datetime import date

import budget
from test_budget import add

TODAY = date(2026, 12, 8)


def build(topup_day=31, income_day=25, income=True):
    data = budget.empty_data()
    if income:
        data = add(data, "income", TODAY, name="Pay", amount=400000, day=income_day, every=1)
    data = add(data, "bill", TODAY, name="Early bill", amount=10000, day=15, every=1)
    data = add(data, "bill", TODAY, name="Late bill", amount=20000, day=29, every=1)
    data = budget.apply(data, "save", {"kind": "pocket", "item": {"name": "Pocket", "balance": None, "topup": 300000, "topup_day": topup_day}}, TODAY)
    return budget.apply(data, "set_account", {"balance": 65000}, TODAY)


def account(data, on=TODAY):
    return budget.summarise(data, on)["account"]


def test_a_month_end_top_up_bigger_than_the_balance_does_not_make_free_money_negative():
    a = account(build())
    assert a["until"] == "2026-12-24"  # the 25th is a bank holiday, so pay arrives the day before
    assert a["before_income"] == 10000 and a["free"] == 55000
    assert a["still_to_leave"] == 10000 + 20000 + 300000  # the month total is still shown


def test_payments_on_or_after_the_pay_day_wait_for_the_pay():
    data = build(income_day=15)  # pay arrives 15 December, the same day as the early bill
    a = account(data)
    assert a["until"] == "2026-12-15" and a["before_income"] == 0 and a["free"] == 65000


def test_without_any_income_everything_this_month_counts():
    a = account(build(income=False))
    assert a["until"] is None and a["before_income"] == 330000 and a["free"] == 65000 - 330000


def test_once_this_months_pay_has_arrived_the_horizon_is_the_next_pay_in_the_next_month():
    data = build()
    ident = data["incomes"][0]["id"]
    data = budget.apply(data, "set_paid", {"kind": "income", "id": ident, "paid": True}, TODAY)
    a = account(data)
    # what is left of December plus the early January bill, which leaves before the January pay
    assert a["until"] == "2027-01-25" and a["before_income"] == 340000 and a["free"] == 65000 - 340000


def test_the_next_months_bills_after_the_next_pay_do_not_count():
    data = build()
    data = budget.apply(data, "set_paid", {"kind": "income", "id": data["incomes"][0]["id"], "paid": True}, TODAY)
    data = add(data, "bill", TODAY, name="Rent", amount=50000, day=28, every=1)  # after 25 January, so it waits for that pay
    a = account(data)
    assert a["until"] == "2027-01-25" and a["before_income"] == 340000 + 50000  # December's rent counts, January's does not


def test_overdue_payments_always_count():
    data = build()
    later = date(2026, 12, 20)
    a = account(budget.apply(data, "set_paid", {"kind": "bill", "id": data["bills"][0]["id"], "paid": False}, later), later)
    assert a["free"] == 65000 - 10000  # the early bill was not paid and is still waiting


def test_the_warning_names_the_date_it_looks_to():
    data = budget.apply(build(), "set_account", {"balance": 1000}, TODAY)
    text = [c["text"] for c in budget.summarise(data, TODAY)["checks"] if "short of what has to leave" in c["text"]]
    assert text and "before your next income on 24 Dec 2026" in text[0]


def test_nothing_is_calculated_from_an_old_balance():
    data = build()
    assert account(data, date(2027, 1, 5))["free"] is None

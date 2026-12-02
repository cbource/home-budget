"""Tests for the calculations. All figures are made up."""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "home_budget"))
import budget  # noqa: E402


def add(data, kind, today, **item):
    return budget.apply(data, "save", {"kind": kind, "item": item}, today)


def bill(today, **kw):
    item = {"name": "Rent", "amount": 100000, "day": 10, "every": 1, **kw}
    return add(budget.empty_data(), "bill", today, **item)


def test_paid_follows_date_and_resets_each_month():
    data = bill(date(2026, 12, 1))
    for today, paid in ((date(2026, 12, 9), False), (date(2026, 12, 10), True), (date(2027, 1, 1), False)):
        view = budget.summarise(data, today)
        assert view["bills"][0]["paid"] is paid
        assert view["totals"]["paid"] == (100000 if paid else 0)
        assert view["totals"]["to_pay"] == (0 if paid else 100000)


def test_day_31_clamps_to_month_end():
    data = bill(date(2027, 2, 1), day=31)
    assert budget.summarise(data, date(2027, 2, 28))["bills"][0]["paid"]


def test_manual_override_lasts_one_month():
    data = bill(date(2026, 12, 20))
    item = data["bills"][0]["id"]
    data = budget.apply(data, "set_paid", {"kind": "bill", "id": item, "paid": False}, date(2026, 12, 20))
    assert not budget.summarise(data, date(2026, 12, 25))["bills"][0]["paid"]
    assert budget.summarise(data, date(2027, 1, 15))["bills"][0]["paid"]


def test_every_two_months():
    data = bill(date(2026, 12, 1), every=2, anchor="2027-01")
    dec = budget.summarise(data, date(2026, 12, 15))
    assert not dec["bills"][0]["due_this_month"] and dec["totals"]["bills"] == 0
    assert dec["bills"][0]["due"] == "2027-01-11"  # the 10th is a Sunday
    assert budget.summarise(data, date(2027, 1, 5))["totals"]["bills"] == 100000


def loan(today, **kw):
    item = {"name": "Car", "balance": 1_000_000, "rate": 6.0, "payment": 50000, "day": 15, **kw}
    return add(budget.empty_data(), "loan", today, **item)


def test_loan_rolls_forward_with_interest():
    data = loan(date(2026, 12, 1))
    view = lambda d: budget.summarise(data, d)["loans"][0]
    assert view(date(2026, 12, 14))["balance"] == 1_000_000
    assert view(date(2026, 12, 15))["balance"] == 955_000  # +50.00 interest, -500.00
    assert view(date(2027, 1, 20))["balance"] == 909_775


def test_loan_entered_after_payment_day_is_not_charged_twice():
    data = loan(date(2026, 12, 20))
    row = budget.summarise(data, date(2026, 12, 31))["loans"][0]
    assert row["balance"] == 1_000_000 and row["rows"][0]["paid"] and row["rows"][0]["locked"]
    assert budget.summarise(data, date(2027, 1, 15))["loans"][0]["balance"] == 955_000


def test_loan_manual_correction_rebases():
    data = loan(date(2026, 12, 1))
    item = {**data["loans"][0], "balance": 800_000, "taken": True}
    data = budget.apply(data, "save", {"kind": "loan", "item": item}, date(2027, 2, 20))
    assert budget.summarise(data, date(2027, 2, 28))["loans"][0]["balance"] == 800_000
    assert budget.summarise(data, date(2027, 3, 15))["loans"][0]["balance"] == 754_000


def test_loan_missed_payment_accrues_interest_only():
    data = loan(date(2026, 12, 1))
    args = {"kind": "loan", "id": data["loans"][0]["id"], "paid": False}
    data = budget.apply(data, "set_paid", args, date(2026, 12, 16))
    assert budget.summarise(data, date(2026, 12, 16))["loans"][0]["balance"] == 1_005_000


def test_loan_final_payment_and_payoff():
    data = loan(date(2026, 12, 1), balance=60000, rate=0)
    row = budget.summarise(data, date(2026, 12, 1))["loans"][0]
    assert row["months_left"] == 2 and row["payoff_month"] == "2027-01"
    jan = budget.summarise(data, date(2027, 1, 15))["loans"][0]
    assert jan["balance"] == 0 and jan["rows"][0]["month_amount"] == 10000
    assert budget.summarise(data, date(2027, 2, 15))["loans"][0]["rows"] == []


def test_loan_never_repaid():
    row = budget.summarise(loan(date(2026, 12, 1), payment=1000), date(2026, 12, 1))["loans"][0]
    assert row["never_repaid"] and row["payoff_month"] is None


def test_savings_goal_and_monthly_tick():
    today = date(2026, 12, 5)
    data = add(budget.empty_data(), "savings", today, name="Holiday", balance=10000, target=100000,
               target_date="2027-05-01", monthly=20000)
    pot = data["savings"][0]["id"]
    assert budget.summarise(data, today)["savings"][0]["needed_monthly"] == 15000
    data = budget.apply(data, "savings_done", {"id": pot, "done": True}, today)
    data = budget.apply(data, "savings_done", {"id": pot, "done": True}, today)
    assert data["savings"][0]["balance"] == 30000
    data = budget.apply(data, "savings_done", {"id": pot, "done": False}, today)
    assert data["savings"][0]["balance"] == 10000
    with pytest.raises(ValueError):
        budget.apply(data, "savings_move", {"id": pot, "amount": -20000}, today)


def test_leftover_and_free_now():
    today = date(2026, 12, 5)
    data = bill(today, day=10)
    data = add(data, "bill", today, name="Phone", amount=3000, day=2, every=1)
    data = add(data, "income", today, name="Pay", amount=300000, day=25, every=1)
    data = budget.apply(data, "set_account", {"balance": 150000}, today)
    view = budget.summarise(data, today)
    assert view["totals"]["leftover"] == 197000
    assert view["account"]["free"] == 50000 and view["account"]["income_to_come"] == 300000
    # Rent falls due later: the balance was entered before it left, so it is still deducted.
    assert budget.summarise(data, date(2026, 12, 20))["account"]["free"] == 50000
    assert budget.summarise(data, date(2027, 1, 2))["account"]["stale"]


@pytest.mark.parametrize("item", [{"name": ""}, {"amount": -1}, {"amount": 1.5}, {"day": 32}, {"every": 5}])
def test_invalid_input_rejected(item):
    with pytest.raises(ValueError):
        bill(date(2026, 12, 1), **item)


def test_delete():
    data = bill(date(2026, 12, 1))
    data = budget.apply(data, "delete", {"kind": "bill", "id": data["bills"][0]["id"]}, date(2026, 12, 1))
    assert data["bills"] == []


def plan(today, **kw):
    item = {"name": "Holiday", "type": "instalments", "saved": 0,
            "payments": [{"date": "2027-02-10", "amount": 40000}, {"date": "2027-05-10", "amount": 100000}], **kw}
    return add(budget.empty_data(), "plan", today, **item)


def status(data, today):
    return budget.summarise(data, today)["plans"][0]


def pcp(today, **kw):
    return plan(today, name="Car", type="pcp", monthly=30000, day=15, last_month="2027-11",
                payments=[{"date": "2027-12-15", "amount": 1_200_000}], **kw)


def test_pcp_counts_what_is_left_and_suggests_saving():
    today = date(2026, 12, 1)
    data = pcp(today, saved=100000)
    row = status(data, today)
    assert row["months_left"] == 12 and row["owed"] == 12 * 30000 + 1_200_000
    assert row["planned"] == -(-1_100_000 // 12)
    assert status(data, date(2026, 12, 15))["months_left"] == 11
    totals = budget.summarise(data, today)["totals"]
    assert totals["loan_payments"] == 30000 and totals["savings_planned"] == row["planned"]
    assert status(data, date(2027, 12, 1))["monthly_rows"] == []


def test_instalments_meet_the_tightest_deadline():
    today = date(2026, 12, 1)
    assert status(plan(today), today)["planned"] == 28000  # 1400 over 5 months beats 400 over 2
    early = plan(today, payments=[{"date": "2027-01-10", "amount": 90000}, {"date": "2027-12-10", "amount": 10000}])
    assert status(early, today)["planned"] == 90000


def test_put_aside_and_undo():
    today = date(2026, 12, 1)
    data = plan(today)
    ident = data["plans"][0]["id"]
    data = budget.apply(data, "plan_aside", {"id": ident, "amount": 30000}, today)
    row = status(data, today)
    assert row["saved"] == 30000 and row["done"] and row["planned"] == 30000
    with pytest.raises(ValueError):
        budget.apply(data, "plan_aside", {"id": ident, "amount": 1}, today)
    data = budget.apply(data, "plan_aside", {"id": ident, "amount": None}, today)
    assert status(data, today)["saved"] == 0


def test_dated_payment_comes_out_of_the_pot_and_only_shortfall_hits_the_month():
    data = plan(date(2026, 12, 1), saved=30000)
    due = date(2027, 2, 10)
    view = budget.summarise(data, due)
    row = view["plans"][0]
    assert row["saved"] == 0 and row["payments"][0]["paid"]
    assert view["totals"]["paid"] == 10000 and view["totals"]["loan_payments"] == 10000
    # Saving afterwards is not swallowed by the earlier shortfall.
    data = budget.apply(data, "plan_aside", {"id": data["plans"][0]["id"], "amount": 20000}, date(2027, 2, 20))
    assert status(data, date(2027, 3, 1))["saved"] == 20000


def test_marking_a_payment_unpaid_returns_money_to_the_pot():
    data = plan(date(2026, 12, 1), saved=50000)
    today = date(2027, 2, 11)
    args = {"id": data["plans"][0]["id"], "payment": data["plans"][0]["payments"][0]["id"]}
    data = budget.apply(data, "set_payment", {**args, "paid": False}, today)
    row = status(data, today)
    assert row["saved"] == 50000 and row["payments"][0]["overdue"] and row["payments"][0]["month_amount"] == 0
    data = budget.apply(data, "set_payment", {**args, "paid": True}, today)
    assert status(data, today)["saved"] == 10000
    # Still overdue-then-paid: it stays visible in the month it was paid.
    assert status(data, today)["payments"][0]["due_this_month"]


def test_editing_a_plan_takes_saved_as_entered():
    data = plan(date(2026, 12, 1), saved=50000)
    today = date(2027, 3, 1)
    old = data["plans"][0]
    data = budget.apply(data, "save", {"kind": "plan", "item": {**old, "saved": 12345}}, today)
    assert status(data, today)["saved"] == 12345 and len(data["plans"][0]["payments"]) == 2


def test_data_saved_by_the_previous_version_still_loads():
    old = {"bills": [], "incomes": [], "loans": [], "savings": [], "account": None}
    assert budget.summarise({**budget.empty_data(), **old}, date(2026, 12, 1))["plans"] == []

"""Transfers between budgets, moving items, goals and saved scenarios. All figures are made up."""

from datetime import date

import pytest

import budget
from test_budget import add

TODAY = date(2026, 12, 8)


def with_transfer(day=15, amount=20000):
    data = budget.empty_data()
    return budget.apply(
        data, "save", {"kind": "transfer", "item": {"name": "To joint", "amount": amount, "day": day, "every": 1, "to_budget": "joint"}}, TODAY
    )


def test_a_transfer_needs_a_target_budget():
    with pytest.raises(ValueError):
        budget.apply(budget.empty_data(), "save", {"kind": "transfer", "item": {"name": "x", "amount": 100, "day": 1}}, TODAY)


def test_a_transfer_leaves_the_account_and_the_leftover():
    data = with_transfer()
    data = add(data, "income", TODAY, name="Pay", amount=300000, day=5, every=1)
    data = budget.apply(data, "set_account", {"balance": 100000}, TODAY)
    view = budget.summarise(data, TODAY)
    assert view["totals"]["transfers_out"] == 20000
    assert view["totals"]["leftover"] == 300000 - 20000
    assert view["transfers"][0]["to_budget"] == "joint"
    assert view["account"]["still_to_leave"] == 20000
    assert view["account"]["free"] == 100000 - 20000


def test_a_transfer_can_be_paid_and_changed_for_one_month():
    data = with_transfer()
    item = data["transfers"][0]["id"]
    data = budget.apply(data, "set_month_amount", {"kind": "transfer", "id": item, "amount": 5000}, TODAY)
    data = budget.apply(data, "set_paid", {"kind": "transfer", "id": item, "paid": True}, TODAY)
    row = budget.summarise(data, TODAY)["transfers"][0]
    assert row["month_amount"] == 5000 and row["paid"] is True and row["amount"] == 20000


def inbound(amount=20000, due="2026-12-15", paid=False, name="Top-up from me"):
    return [{"key": "in:personal:abc", "name": name, "amount": amount, "due": due, "paid": paid, "period": "2026-12"}]


def test_money_arriving_from_another_budget_counts_as_income_and_is_marked():
    data = budget.empty_data()
    view = budget.summarise(data, TODAY, inbound())
    row = view["incomes"][0]
    assert row["transfer"] is True and row["name"] == "Top-up from me"
    assert view["totals"]["income"] == 20000 and view["totals"]["transfers_in"] == 20000


def test_inbound_money_before_the_next_income_does_not_hide_the_balance():
    data = budget.apply(budget.empty_data(), "set_account", {"balance": 50000}, TODAY)
    view = budget.summarise(data, TODAY, inbound(due="2026-12-20"))
    assert view["account"]["until"] == "2026-12-20"
    assert view["account"]["free"] == 50000


def test_a_move_takes_an_item_out_and_clears_its_pocket():
    data = budget.apply(budget.empty_data(), "save", {"kind": "pocket", "item": {"name": "Bills", "balance": 1000}}, TODAY)
    pocket = data["pockets"][0]["id"]
    data = add(data, "bill", TODAY, name="Phone", amount=4000, day=3, every=1, pocket=pocket)
    old_id = data["bills"][0]["id"]
    left, item = budget.take_item(data, "bill", old_id)
    assert left["bills"] == [] and data["bills"]  # the original is not touched
    other = budget.put_item(budget.empty_data(), "bill", item, TODAY)
    moved = other["bills"][0]
    assert moved["name"] == "Phone" and moved["id"] != old_id and moved["pocket"] is None


def test_only_some_items_can_be_moved():
    data = with_transfer()
    with pytest.raises(ValueError):
        budget.take_item(data, "transfer", data["transfers"][0]["id"])
    with pytest.raises(ValueError):
        budget.take_item(data, "bill", "nope")


def test_goal_by_month_needs_this_much_each_month():
    plan = budget.goal_plan(budget.empty_data(), {"target": 600000, "saved": 120000, "by": "2027-09"}, TODAY)
    assert plan["months"] == 10 and plan["monthly"] == 48000 and plan["reach"] == "2027-09"


def test_goal_by_monthly_amount_says_when_it_is_reached():
    plan = budget.goal_plan(budget.empty_data(), {"target": 600000, "saved": 120000, "monthly": 40000}, TODAY)
    assert plan["months"] == 12 and plan["reach"] == "2027-11"


def test_goal_checks_what_is_left_over_and_free():
    data = add(budget.empty_data(), "income", TODAY, name="Pay", amount=300000, day=5, every=1)
    data = budget.apply(data, "set_account", {"balance": 100000}, TODAY)
    ok = budget.goal_plan(data, {"target": 200000, "monthly": 50000}, TODAY)
    assert ok["affordable"] and ok["free_after"] == ok["free_now"] - 50000
    too_much = budget.goal_plan(data, {"target": 5000000, "monthly": 400000}, TODAY)
    assert not too_much["affordable"] and too_much["leftover_after"] < 0


def test_goal_rejects_bad_input():
    for args in ({"target": 0, "monthly": 100}, {"target": 1000}, {"target": 1000, "by": "2026-01"}, {"target": 1000, "monthly": 0}):
        with pytest.raises(ValueError):
            budget.goal_plan(budget.empty_data(), args, TODAY)


def test_scenarios_are_saved_by_name_and_deleted():
    data = budget.apply(budget.empty_data(), "scenario_save", {"name": "Kitchen", "args": {"target": 600000, "monthly": 40000}}, TODAY)
    saved = budget.summarise(data, TODAY)["scenarios"]
    assert saved[0]["name"] == "Kitchen" and saved[0]["args"]["monthly"] == 40000
    data = budget.apply(data, "scenario_delete", {"id": saved[0]["id"]}, TODAY)
    assert budget.summarise(data, TODAY)["scenarios"] == []


def test_account_name_and_sensor_link():
    data = budget.apply(budget.empty_data(), "account_meta", {"name": "Joint current", "sensor": "sensor.joint_balance"}, TODAY)
    assert budget.summarise(data, TODAY)["account_meta"] == {"name": "Joint current", "sensor": "sensor.joint_balance"}
    with pytest.raises(ValueError):
        budget.apply(data, "account_meta", {"name": "x", "sensor": "not a sensor"}, TODAY)


def test_the_account_projection_lists_what_moves_and_the_lowest_point():
    data = add(budget.empty_data(), "income", TODAY, name="Pay", amount=300000, day=24, every=1)
    data = add(data, "bill", TODAY, name="Rent", amount=150000, day=15, every=1)
    data = add(data, "bill", TODAY, name="Phone", amount=4000, day=20, every=1)
    data = budget.apply(data, "set_account", {"balance": 100000}, TODAY)
    a = budget.summarise(data, TODAY)["account"]
    assert [e["label"] for e in a["events"]] == ["Rent", "Phone", "Pay"]
    assert [e["balance"] for e in a["events"]] == [-50000, -54000, 246000]
    assert a["lowest"] == {"date": "2026-12-21", "balance": -54000} and a["end"] == 246000


def test_a_payment_already_in_the_balance_is_not_taken_off_again():
    data = add(budget.empty_data(), "bill", TODAY, name="Early", amount=10000, day=3, every=1)
    data = budget.apply(data, "set_account", {"balance": 50000}, TODAY)  # 3 Dec is paid and already in the balance
    a = budget.summarise(data, TODAY)["account"]
    assert a["events"] == [] and a["lowest"]["balance"] == 50000


# --- credit cards (made-up figures) ----------------------------------------

def _card(**over):
    item = {"name": "Visa", "card": True, "mode": "carry", "limit": 300000, "balance": 120000, "payment": 15000, "rate": 19.9, "day": 20}
    return {**item, **over}


def test_card_keeps_limit_and_shows_what_is_available():
    data = budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": _card()}, date(2026, 12, 10))
    view = budget.summarise(data, date(2026, 12, 10))
    card = view["loans"][0]
    assert card["card"] and card["mode"] == "carry"
    assert card["limit"] == 300000 and card["available"] == 180000
    assert card["payment"] == 15000
    assert view["totals"]["debt"] == 120000


def test_card_paid_in_full_pays_the_statement():
    data = budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": _card(mode="full", payment=100, rate=0)}, date(2026, 12, 10))
    card = budget.summarise(data, date(2026, 12, 10))["loans"][0]
    assert card["payment"] == 120000
    assert card["rows"][0]["month_amount"] == 120000
    assert card["months_left"] == 1


def test_card_without_limit_has_nothing_available():
    data = budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": _card(limit=None)}, date(2026, 12, 10))
    card = budget.summarise(data, date(2026, 12, 10))["loans"][0]
    assert card["limit"] is None and card["available"] is None


def test_card_rejects_an_unknown_mode_and_plain_loans_are_unchanged():
    with pytest.raises(ValueError):
        budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": _card(mode="sometimes")}, date(2026, 12, 10))
    plain = {k: v for k, v in _card().items() if k not in ("card", "mode", "limit")}
    loan = budget.summarise(budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": plain}, date(2026, 12, 10)), date(2026, 12, 10))["loans"][0]
    assert loan["card"] is False and loan["mode"] is None and loan["available"] is None


def test_a_credit_card_is_paid_on_its_own_date_even_at_the_weekend():
    day = date(2026, 12, 10)
    saturday = {"name": "Visa", "balance": 120000, "payment": 15000, "rate": 0, "day": 26}  # 26 Dec 2026 is a Saturday
    loan = budget.summarise(budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": saturday}, day), day)["loans"][0]
    card = budget.summarise(budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": {**saturday, "card": True, "mode": "carry"}}, day), day)["loans"][0]
    assert loan["rows"][0]["due"] != "2026-12-26" and loan["rows"][0]["moved"]
    assert card["rows"][0]["due"] == "2026-12-26" and not card["rows"][0]["moved"]
    later = budget.forecast(budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": {**saturday, "card": True, "mode": "carry"}}, day), day, "2027-01")
    assert later["loans"][0]["rows"][0]["due"] == "2027-01-26"


def test_a_card_payment_due_on_a_sunday_counts_as_paid_that_day():
    sunday = date(2026, 12, 27)
    item = {"name": "Visa", "balance": 120000, "payment": 15000, "rate": 0, "day": 27, "card": True, "mode": "carry"}
    data = budget.apply(budget.empty_data(), "save", {"kind": "loan", "item": item}, date(2026, 12, 1))
    assert budget.summarise(data, date(2026, 12, 26))["loans"][0]["rows"][0]["paid"] is False
    assert budget.summarise(data, sunday)["loans"][0]["rows"][0]["paid"] is True

"""A PCP lives in one budget while another budget pays the balloon savings. Made-up figures."""

from datetime import date

import budget
import spaces
from test_budget import add, plan

TODAY = date(2026, 12, 1)


def personal(save_from="joint"):
    data = plan(TODAY, name="Car", type="pcp", monthly=30000, day=15, last_month="2027-11", save_from=save_from,
                payments=[{"date": "2027-12-15", "amount": 1_200_000}], saved=100000)
    return add(data, "income", TODAY, name="Side pay", amount=50000, day=5, every=1)


def joint():
    data = add(budget.empty_data(), "income", TODAY, name="Pay", amount=400000, day=5, every=1)
    return add(data, "bill", TODAY, name="Rent", amount=100000, day=20, every=1)


def rows(personal_data, joint_data, labels=None):
    return spaces.inbound_for("joint", {"personal": personal_data, "joint": joint_data}, labels or {}, TODAY)


def test_the_paying_budget_gets_the_savings_as_an_outgoing_row():
    out = rows(personal(), joint())
    assert len(out) == 1 and out[0]["kind"] == "fund"
    assert out[0]["amount"] == -(-1_100_000 // 12) and out[0]["paid"] is False
    assert "Car" not in out[0]["name"]  # the other budget's names never cross over


def test_the_label_is_what_the_paying_budget_chose():
    mine, theirs = personal(), joint()
    key = rows(mine, theirs)[0]["key"].split(":", 1)[1]
    assert rows(mine, theirs, {key: "Car pot"})[0]["name"] == "Car pot"


def test_the_paying_budgets_leftover_and_free_money_go_down():
    base = budget.summarise(joint(), TODAY, [])
    inbound = rows(personal(), joint())
    view = budget.summarise(joint(), TODAY, inbound)
    amount = inbound[0]["amount"]
    assert view["funded"][0]["month_amount"] == amount
    assert view["totals"]["savings_planned"] == amount
    assert view["totals"]["leftover"] == base["totals"]["leftover"] - amount
    assert view["totals"]["to_pay"] == base["totals"]["to_pay"] + amount


def test_the_plan_budget_no_longer_counts_the_set_aside():
    mine = budget.summarise(personal(), TODAY, [])
    own = budget.summarise(personal(save_from=""), TODAY, [])
    assert mine["totals"]["savings_planned"] == 0
    assert own["totals"]["savings_planned"] == own["plans"][0]["planned"] > 0
    assert mine["plans"][0]["planned"] == own["plans"][0]["planned"]  # still shown on the plan
    assert mine["totals"]["loan_payments"] == 30000  # the monthly fee still leaves this budget


def test_ticking_put_aside_marks_the_paying_budgets_row_paid():
    data = personal()
    ident = data["plans"][0]["id"]
    data = budget.apply(data, "plan_aside", {"id": ident, "amount": 92000}, TODAY)
    out = rows(data, joint())
    assert out[0]["paid"] is True and out[0]["amount"] == 92000


def test_nothing_is_sent_without_a_paying_budget():
    assert rows(personal(save_from=""), joint()) == []


def test_the_savings_show_in_the_projection_and_in_forecasts():
    inbound = rows(personal(), joint())
    data = budget.apply(joint(), "set_account", {"balance": 500000}, TODAY)
    account = budget.summarise(data, TODAY, inbound)["account"]
    assert any(e["amount"] == -inbound[0]["amount"] for e in account["events"])
    later = budget.forecast(data, TODAY, "2027-03", lambda day: spaces.inbound_for(
        "joint", {"personal": personal(), "joint": data}, {}, day))
    assert later["funded"] and later["funded"][0]["paid"] is False

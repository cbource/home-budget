"""Working days, investments and checks. All figures are made up."""

from datetime import date

import budget
import insights
import investments
import pytest
import workdays
from test_budget import add, bill, loan


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2027, 5, 1), date(2027, 5, 4)),      # Saturday, then May bank holiday
        (date(2026, 8, 1), date(2026, 8, 4)),
        (date(2027, 3, 26), date(2027, 3, 30)),    # Good Friday, weekend, Easter Monday
        (date(2026, 12, 25), date(2026, 12, 30)),  # 28 and 29 closed
        (date(2027, 12, 25), date(2027, 12, 29)),  # substitutes on 27 and 28
        (date(2028, 1, 1), date(2028, 1, 4)),
        (date(2026, 12, 2), date(2026, 12, 2)),
    ],
)
def test_next_working_day(day, expected):
    assert workdays.next_working(day) == expected


def test_user_example_first_on_a_saturday_is_paid_on_the_third():
    data = bill(date(2027, 4, 20), day=1)
    row = lambda d: budget.summarise(data, d)["bills"][0]
    assert row(date(2027, 5, 3))["due"] == "2027-05-04"  # the 3rd is a bank holiday
    assert not row(date(2027, 5, 3))["paid"] and row(date(2027, 5, 4))["paid"]
    data = bill(date(2027, 8, 20), day=1)
    assert budget.summarise(data, date(2028, 4, 3))["bills"][0]["due"] == "2028-04-03"


def test_month_end_bill_rolls_into_the_next_month():
    data = bill(date(2027, 1, 5), day=31)  # 31 Jan 2027 is a Sunday; 1 Feb is a holiday
    january = budget.summarise(data, date(2027, 1, 20))
    assert january["totals"]["bills"] == 0 and january["bills"][0]["due"] == "2027-02-02"
    february = budget.summarise(data, date(2027, 2, 1))
    assert [r["due"] for r in february["bills"]] == ["2027-02-02"]
    assert february["totals"]["to_pay"] == 100000
    march = budget.summarise(data, date(2027, 3, 1))
    assert [r["due"] for r in march["bills"]] == ["2027-03-01", "2027-03-31"]
    assert march["totals"]["paid"] == 100000 and march["totals"]["to_pay"] == 100000
    args = {"kind": "bill", "id": data["bills"][0]["id"], "period": "2027-02", "paid": False}
    changed = budget.apply(data, "set_paid", args, date(2027, 3, 1))
    assert budget.summarise(changed, date(2027, 3, 1))["totals"]["paid"] == 0


def test_income_arrives_on_the_previous_working_day():
    data = add(budget.empty_data(), "income", date(2026, 12, 2), name="Pay", amount=300000, day=1, every=1)
    rows = budget.summarise(data, date(2026, 12, 31))["incomes"]
    assert [r["due"] for r in rows] == ["2026-12-01", "2026-12-31"]


def test_rolled_loan_payment_is_counted_once():
    data = loan(date(2027, 1, 5), day=31)
    row = lambda d: budget.summarise(data, d)["loans"][0]
    assert row(date(2027, 2, 1))["balance"] == 1_000_000
    assert row(date(2027, 2, 2))["balance"] == 955_000
    assert [r["paid"] for r in row(date(2027, 3, 31))["rows"]] == [True, True]
    entered = loan(date(2027, 2, 1), day=31)  # January's payment not yet taken
    assert budget.summarise(entered, date(2027, 2, 2))["loans"][0]["balance"] == 955_000


def holding(today, **kw):
    item = {"name": "World ETF", "symbol": "vwce.de", "kind": "etf",
            "lots": [{"date": "2019-06-01", "units": 10, "cost": 80000}], **kw}
    return budget.apply(budget.empty_data(), "save", {"kind": "holding", "item": item}, today)


def test_etf_value_tax_and_deemed_disposal():
    today = date(2026, 12, 2)
    data = holding(today)
    data["prices"] = {"VWCE.DE": {"eur": 150.0, "at": "2026-12-02T10:00"}}
    view = budget.summarise(data, today)
    row = view["holdings"][0]
    assert row["value"] == 150000 and row["gain"] == 70000
    assert row["exit_tax"] == 26600 and view["portfolio"]["tax"] == 26600
    assert row["deemed"] == "2027-06-01" and row["deemed_tax"] == 24500  # 35% from 2027
    assert any("deemed disposal" in c["text"] for c in view["checks"])


def test_share_gains_use_the_exemption_and_losses():
    today = date(2026, 12, 2)
    data = holding(today, kind="share", symbol="AAA")
    data = budget.apply(data, "save", {"kind": "holding", "item": {
        "name": "B", "symbol": "BBB", "kind": "share", "lots": [{"date": "2025-01-01", "units": 1, "cost": 100000}]}}, today)
    data["prices"] = {"AAA": {"eur": 400.0}, "BBB": {"eur": 500.0}}
    portfolio = budget.summarise(data, today)["portfolio"]
    assert portfolio["gain"] == 270000 and portfolio["cgt"] == round((270000 - 127000) * 0.31)
    assert investments.cgt_rate(date(2026, 10, 6)) == 0.33


@pytest.mark.parametrize("change", [
    {"symbol": "bad symbol!"}, {"symbol": ""}, {"lots": []},
    {"lots": [{"date": "2030-01-01", "units": 1, "cost": 1}]},
    {"lots": [{"date": "2020-01-01", "units": 0, "cost": 1}]},
])
def test_bad_holding_rejected(change):
    with pytest.raises(ValueError):
        holding(date(2026, 12, 2), **change)


def test_money_steps_are_calculated_and_old_data_loads():
    today = date(2026, 12, 2)
    data = bill(today)
    view = budget.summarise(data, today)
    assert "Add your income" in insights.management(view)
    assert "Do not write any amounts" in insights.prompt(view)
    old = {"bills": [], "incomes": [], "loans": [], "savings": [], "plans": [], "account": None}
    assert budget.summarise({**budget.empty_data(), **old}, today)["holdings"] == []


def test_past_months_are_kept_as_they_ended():
    data = bill(date(2026, 12, 2), day=15)
    assert list(data["months"]) == ["2026-12"] and not data["months"]["2026-12"]["final"]
    # The first change in January closes December before applying the change.
    ident = data["bills"][0]["id"]
    data = budget.apply(data, "delete", {"kind": "bill", "id": ident}, date(2027, 1, 20))
    december = data["months"]["2026-12"]
    assert december["final"] and december["as_of"] == "2026-12-31"
    assert december["payments"] == [{"kind": "Bill", "name": "Rent", "due": "2026-12-15", "amount": 100000, "paid": True}]
    assert data["months"]["2027-01"]["payments"] == []
    view = budget.summarise(data, date(2027, 1, 20))
    assert list(view["past"]) == ["2026-12"]


def test_months_missed_while_offline_are_filled_in():
    data = loan(date(2026, 12, 2))
    budget.record_month(data, date(2027, 3, 3))
    assert [m for m, v in sorted(data["months"].items()) if v["final"]] == ["2026-12", "2027-01", "2027-02"]
    owed = [data["months"][m]["totals"]["debt"] for m in ("2026-12", "2027-01", "2027-02")]
    assert owed == sorted(owed, reverse=True) and owed[0] == 955_000


def month_with_income(*allowances, savings=0):
    today = date(2026, 12, 2)
    data = bill(today, amount=140000)
    data = add(data, "income", today, name="Pay", amount=300000, day=24, every=1)
    data = add(data, "savings", today, name="Rainy day", balance=savings, target=0, monthly=10000)
    for amount in allowances:
        data = add(data, "allowance", today, name="Food", amount=amount)
    return data, today


def test_without_estimates_nothing_is_called_spare():
    data, today = month_with_income()
    view = budget.summarise(data, today)
    plan = view["income_plan"]
    assert plan["left"] == 150000 and plan["spare"] is None and plan["split"] == []
    assert plan["per_week"] == 150000 * 7 // 31
    text = insights.prompt(view)
    assert "not free money" in text and "must come out of it" in insights.management(view)


def test_spare_money_is_split_exactly():
    data, today = month_with_income(60000, 10000)
    plan = budget.summarise(data, today)["income_plan"]
    assert plan["spare"] == 80000 and sum(row["amount"] for row in plan["split"]) == 80000
    assert plan["split"][0] == {"label": "Build the emergency fund", "amount": 48000}
    rich, _ = month_with_income(60000, savings=5_000_000)
    labels = [row["label"] for row in budget.summarise(rich, today)["income_plan"]["split"]]
    assert labels == ["Longer-term savings or goals", "Free to enjoy or hold as a buffer"]


def test_estimates_larger_than_what_is_left_warn():
    data, today = month_with_income(200000)
    view = budget.summarise(data, today)
    assert view["income_plan"]["spare"] == -50000 and view["income_plan"]["split"] == []
    assert any("short" in c["text"] and c["level"] == "warn" for c in view["checks"])


def pot(today, **kw):
    item = {"name": "Saver", "balance": 1_000_000, "target": 0, "monthly": 0, "rate": 3.0, **kw}
    return add(budget.empty_data(), "savings", today, **item)


def test_savings_interest_is_credited_monthly_after_dirt():
    data = pot(date(2026, 12, 2))
    row = lambda d: budget.summarise(data, d)["savings"][0]
    assert row(date(2026, 12, 31))["balance"] == 1_000_000 and row(date(2026, 12, 31))["monthly_interest"] == 1675
    assert row(date(2027, 1, 1))["balance"] == 1_001_675
    assert row(date(2027, 2, 1))["balance"] == 1_001_675 + 1678
    gross = pot(date(2026, 12, 2), dirt=False)
    assert budget.summarise(gross, date(2027, 1, 1))["savings"][0]["balance"] == 1_002_500


def test_interest_is_not_lost_or_doubled_by_changes():
    data = pot(date(2026, 12, 2))
    ident = data["savings"][0]["id"]
    data = budget.apply(data, "savings_move", {"id": ident, "amount": -500_000}, date(2027, 1, 10))
    row = budget.summarise(data, date(2027, 1, 20))["savings"][0]
    assert row["balance"] == 501_675 and row["earned"] == 1675
    edited = budget.apply(data, "save", {"kind": "savings", "item": {**data["savings"][0], "balance": 100}}, date(2027, 1, 21))
    assert budget.summarise(edited, date(2027, 1, 21))["savings"][0]["balance"] == 100


def test_plan_pot_earns_interest_until_the_payment_leaves():
    today = date(2026, 12, 2)
    data = add(budget.empty_data(), "plan", today, name="Holiday", type="instalments", saved=1_000_000, rate=12.0,
               dirt=False, payments=[{"date": "2027-01-15", "amount": 600_000}])
    jan = budget.summarise(data, date(2027, 1, 2))["plans"][0]
    assert jan["saved"] == 1_010_000
    assert budget.summarise(data, date(2027, 1, 20))["plans"][0]["saved"] == 410_000
    march = budget.summarise(data, date(2027, 3, 2))["plans"][0]
    assert march["saved"] == 418_241 and march["earned"] == 18_241
    args = {"id": data["plans"][0]["id"], "payment": data["plans"][0]["payments"][0]["id"], "paid": None}
    again = budget.apply(data, "set_payment", args, date(2027, 3, 2))
    assert budget.summarise(again, date(2027, 3, 2))["plans"][0]["saved"] == 418_241


def test_pots_from_earlier_versions_have_no_interest():
    today = date(2026, 12, 2)
    old = {**budget.empty_data(), "savings": [{"id": "a", "name": "Old", "balance": 500, "target": 0, "target_date": "", "monthly": 0, "done": {}}]}
    assert budget.summarise(old, date(2027, 6, 1))["savings"][0]["balance"] == 500


def recurring(today, lots=(), day=5):
    item = {"name": "Monthly ETF", "symbol": "VWCE.DE", "kind": "etf", "lots": list(lots),
            "recurring": {"amount": 20000, "day": day}}
    return budget.apply(budget.empty_data(), "save", {"kind": "holding", "item": item}, today)


def test_recurring_investment_counts_in_the_month_and_records_a_purchase():
    today = date(2026, 12, 2)
    data = recurring(today)
    view = budget.summarise(data, today)
    assert view["totals"]["investing"] == 20000 and view["totals"]["leftover"] == -20000
    assert view["holdings"][0]["recurring"]["rows"][0]["due"] == "2026-12-07"  # the 5th is a Saturday
    data["prices"] = {"VWCE.DE": {"eur": 160.0}}
    budget.record_month(data, date(2026, 12, 6))
    assert data["holdings"][0]["lots"] == []
    budget.record_month(data, date(2026, 12, 7))
    budget.record_month(data, date(2026, 12, 20))
    assert data["holdings"][0]["lots"] == [{"date": "2026-12-07", "units": 1.25, "cost": 20000, "estimated": True}]


def test_recurring_waits_for_a_price_and_catches_up():
    data = recurring(date(2026, 12, 2))
    budget.record_month(data, date(2027, 2, 10))
    assert data["holdings"][0]["lots"] == []
    data["prices"] = {"VWCE.DE": {"eur": 100.0}}
    budget.record_month(data, date(2027, 2, 10))
    assert [lot["date"] for lot in data["holdings"][0]["lots"]] == ["2026-12-07", "2027-01-05", "2027-02-05"]


def test_deleting_an_automatic_purchase_does_not_bring_it_back():
    data = recurring(date(2026, 12, 2))
    data["prices"] = {"VWCE.DE": {"eur": 100.0}}
    budget.record_month(data, date(2026, 12, 8))
    edited = {**data["holdings"][0], "lots": []}
    data = budget.apply(data, "save", {"kind": "holding", "item": edited}, date(2026, 12, 9))
    assert data["holdings"][0]["lots"] == []


def test_plan_set_up_after_this_months_day_shows_the_month_but_records_nothing():
    today = date(2026, 12, 20)
    data = recurring(today, day=5)
    data["prices"] = {"VWCE.DE": {"eur": 100.0}}
    budget.record_month(data, date(2026, 12, 21))
    assert data["holdings"][0]["lots"] == []
    view = budget.summarise(data, date(2026, 12, 21))
    assert view["totals"]["investing"] == 20000
    assert view["holdings"][0]["recurring"]["rows"][0]["earlier"]
    assert "not added to your shares" in insights.management({**view, "income_plan": {**view["income_plan"], "income": 1}})
    assert any("Investments are worth" in c["text"] and "€200.00 added each month" in c["text"] for c in view["checks"])
    budget.record_month(data, date(2027, 1, 6))
    assert [lot["date"] for lot in data["holdings"][0]["lots"]] == ["2027-01-05"]


def test_steps_show_the_split_and_model_figures_are_dropped():
    data, today = month_with_income(60000, 10000)
    steps = insights.management(budget.summarise(data, today))
    assert "Keep €700.00 for everyday" in steps and "Build the emergency fund: €480.00" in steps
    assert "For bills and payments: €1,400.00" in steps and "- Rent: €1,400.00" in steps and "Add to savings: €100.00" in steps
    reply = "**Watch out for**\nSpending creeping up. You only have €475 left.\nGood habits this month\nMove savings on payday. Aim for 3 months."
    assert insights.comments(reply) == "Watch out for\nSpending creeping up.\nGood habits this month\nMove savings on payday."


def test_savings_are_added_on_their_day():
    today = date(2026, 12, 2)
    data = pot(today, rate=0, balance=1000, monthly=5000, save_day=26)  # 26-29 Dec are closed or weekend
    row = lambda d, on: budget.summarise(d, on)["savings"][0]
    assert row(data, today)["save_date"] == "2026-12-30" and not row(data, today)["done"]
    assert row(data, date(2026, 12, 30))["balance"] == 6000 and row(data, date(2026, 12, 30))["done"]
    assert row(data, date(2027, 2, 27))["balance"] == 16000


def test_transfer_stays_inside_its_month():
    assert budget.transfer_date("2027-01", 31) == date(2027, 1, 29)


def test_undoing_an_automatic_transfer_stays_undone():
    data = pot(date(2026, 12, 2), rate=0, balance=1000, monthly=5000, save_day=10)
    ident = data["savings"][0]["id"]
    data = budget.apply(data, "savings_done", {"id": ident, "done": False}, date(2026, 12, 15))
    row = budget.summarise(data, date(2026, 12, 28))["savings"][0]
    assert row["balance"] == 1000 and not row["done"]
    assert budget.summarise(data, date(2027, 1, 12))["savings"][0]["balance"] == 6000


def test_editing_after_a_transfer_does_not_add_it_twice():
    data = pot(date(2026, 12, 2), rate=0, balance=1000, monthly=5000, save_day=10)
    shown = budget.summarise(data, date(2026, 12, 15))["savings"][0]
    item = {**data["savings"][0], "balance": shown["balance"]}
    data = budget.apply(data, "save", {"kind": "savings", "item": item}, date(2026, 12, 15))
    row = budget.summarise(data, date(2026, 12, 20))["savings"][0]
    assert row["balance"] == 6000 and row["done"]


def test_day_already_passed_when_set_waits_until_next_month():
    data = pot(date(2026, 12, 20), rate=0, balance=1000, monthly=5000, save_day=10)
    assert budget.summarise(data, date(2026, 12, 31))["savings"][0]["balance"] == 1000


def test_plan_pot_gets_the_suggested_amount_on_its_day():
    data = add(budget.empty_data(), "plan", date(2026, 12, 2), name="Holiday", type="instalments", saved=0,
               save_day=15, payments=[{"date": "2027-04-12", "amount": 100000}])
    row = lambda on: budget.summarise(data, on)["plans"][0]
    assert row(date(2026, 12, 15))["saved"] == 25000
    assert row(date(2027, 3, 20))["saved"] == 100000


def position(today, data=None, **item):
    base = {"name": "ETF", "symbol": "VWCE.DE", "kind": "etf", "lots": [], **item}
    return budget.apply(data or budget.empty_data(), "save", {"kind": "holding", "item": base}, today)


def test_shares_and_price_are_enough_and_then_follow_the_market():
    today = date(2026, 12, 3)
    data = position(today, shares=10, price=170.0)
    row = budget.summarise(data, today)["holdings"][0]
    assert row["units"] == 10 and row["value"] == 170000 and row["gain"] == 0
    assert row["lots"][0]["assumed"] and row["manual_price"] is None
    data["prices"]["VWCE.DE"] = {"eur": 180.0}
    assert budget.summarise(data, today)["holdings"][0]["value"] == 180000


def test_pinned_price_or_no_ticker_keeps_your_price():
    today = date(2026, 12, 3)
    for kw in ({"pin": True}, {"symbol": ""}):
        assert position(today, shares=2, price=50.0, **kw)["holdings"][0]["manual_price"] == 50.0


def test_changing_the_share_count_adds_or_sells():
    today = date(2026, 12, 3)
    data = position(today, shares=10, price=100.0, paid=80000, bought="2024-01-01")
    assert "assumed" not in data["holdings"][0]["lots"][0]
    more = position(today, data, **{**data["holdings"][0], "shares": 15, "price": 120.0})
    assert [(l["units"], l["cost"]) for l in more["holdings"][0]["lots"]] == [(10, 80000), (5, 60000)]
    less = position(today, more, **{**more["holdings"][0], "shares": 3})
    # Oldest first: the 2024 lot shrinks from 10 to nothing, then 2 of the newer 5.
    assert [(l["units"], l["cost"]) for l in less["holdings"][0]["lots"]] == [(3, 36000)]


def test_small_correction_fixes_estimated_units_without_changing_cost():
    data = recurring(date(2026, 12, 2))
    data["prices"] = {"VWCE.DE": {"eur": 160.0}}
    budget.record_month(data, date(2026, 12, 8))
    fixed = budget.apply(data, "save", {"kind": "holding", "item": {**data["holdings"][0], "shares": 1.27}}, date(2026, 12, 9))
    assert fixed["holdings"][0]["lots"] == [{"date": "2026-12-07", "units": 1.27, "cost": 20000}]


def test_adding_shares_without_any_price_is_refused():
    with pytest.raises(ValueError):
        position(date(2026, 12, 3), shares=5)


def test_review_itemises_savings_and_bills_that_are_not_monthly():
    today = date(2026, 12, 2)
    data, _ = month_with_income(50000)
    data = add(data, "bill", today, name="Insurance", amount=48000, day=3, every=12, anchor="2027-03")
    data = add(data, "savings", today, name="Sofa", balance=0, target=200000, target_date="2027-03-01", monthly=10000)
    view = budget.summarise(data, today)
    assert view["income_plan"]["reserves"] == [{"label": "Insurance", "amount": 4000, "note": "€480.00 next due 3 Mar 2027"}]
    assert view["income_plan"]["split"][0] == {"label": "Set aside for bills that are not monthly", "amount": 4000}
    text = insights.management(view)
    assert "- Sofa: €100.00 (not added yet; the goal date needs €500.00)" in text
    assert "- Insurance: €40.00" in text
    assert sum(r["amount"] for r in view["income_plan"]["split"]) == view["income_plan"]["spare"]


def electricity(today, **kw):
    data = add(budget.empty_data(), "bill", today, name="Electricity", amount=20000, day=27, every=1,
               source="energy", extra=3000, **kw)
    data["energy"] = {"2026-10": {"cost": 12000, "export": 2000}, "2026-11": {"cost": 24000, "export": 150}}
    return data


def test_electricity_bill_follows_last_months_energy_cost():
    today = date(2026, 12, 2)
    row = budget.summarise(electricity(today), today)["bills"][0]
    assert row["month_amount"] == 24000 - 150 + 3000 and "November use" in row["estimate"]
    assert row["amount"] == 20000
    assert budget.summarise(electricity(today, export=False), today)["bills"][0]["month_amount"] == 27000


def test_electricity_falls_back_and_actual_amount_wins():
    today = date(2026, 12, 2)
    data = electricity(today)
    data["energy"] = {}
    assert budget.summarise(data, today)["bills"][0]["month_amount"] == 20000
    data = electricity(today)
    args = {"kind": "bill", "id": data["bills"][0]["id"], "amount": 5150}
    data = budget.apply(data, "set_month_amount", args, today)
    row = budget.summarise(data, today)["bills"][0]
    assert row["month_amount"] == 5150 and row["estimate"] is None


def test_estimate_is_always_a_complete_previous_month():
    data = electricity(date(2027, 1, 20))
    data["energy"]["2026-12"] = {"cost": 30000, "export": 0}
    data["energy"]["2027-01"] = {"cost": 19000, "export": 0}  # unfinished
    item = data["bills"][0]
    assert budget.energy_estimate(data, item, "2027-01", date(2027, 1, 20))[0] == 33000
    assert budget.energy_estimate(data, item, "2027-02", date(2027, 1, 20))[0] == 33000
    assert budget.energy_estimate(data, item, "2027-02", date(2027, 2, 2))[0] == 22000


def test_untapping_an_override_stops_it_counting_as_already_received():
    today = date(2026, 12, 2)
    data = add(budget.empty_data(), "income", today, name="Pay", amount=300000, day=24, every=1)
    ident = data["incomes"][0]["id"]
    data = budget.apply(data, "set_paid", {"kind": "income", "id": ident, "paid": True}, today)
    data = budget.apply(data, "set_account", {"balance": 1000}, today)
    data = budget.apply(data, "set_paid", {"kind": "income", "id": ident, "paid": None}, today)
    assert budget.summarise(data, today)["account"]["income_to_come"] == 300000

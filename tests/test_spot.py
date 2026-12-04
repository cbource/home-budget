"""One-off payments and the loan simulator. All figures are made up."""

from datetime import date

import budget
import pytest
from test_budget import add, loan
from test_new import pot

TODAY = date(2026, 12, 4)


def spot(data, kind, amount, on, today=TODAY, **kw):
    ident = data[budget.LISTS[kind]][0]["id"]
    return budget.apply(data, "add_extra", {"kind": kind, "id": ident, "amount": amount, "date": on, **kw}, today)


def first(data, section, on=TODAY):
    return budget.summarise(data, on)[section][0]


def test_loan_one_off_lowers_balance_and_interest():
    data = loan(TODAY)
    base = first(data, "loans")
    data = spot(data, "loan", 200_000, "2026-12-04")
    row = first(data, "loans")
    assert row["balance"] == 800_000 and row["interest_left"] < base["interest_left"]
    assert row["months_left"] < base["months_left"]
    assert first(data, "loans", date(2026, 12, 15))["balance"] == 800_000 + 4000 - 50000
    totals = budget.summarise(data, TODAY)["totals"]
    assert totals["loan_payments"] == 250_000 and totals["paid"] == 200_000


def test_future_one_off_waits_for_its_date_but_shortens_the_forecast():
    data = loan(TODAY)
    base = first(data, "loans")
    data = spot(data, "loan", 200_000, "2026-12-24")
    row = first(data, "loans")
    assert row["balance"] == 1_000_000 and row["months_left"] < base["months_left"]
    assert first(data, "loans", date(2026, 12, 24))["balance"] == 955_000 - 200_000


def test_editing_a_loan_treats_past_one_offs_as_included():
    data = spot(loan(TODAY), "loan", 200_000, "2026-12-04")
    item = {**data["loans"][0], "balance": 700_000, "taken": None}
    data = budget.apply(data, "save", {"kind": "loan", "item": item}, date(2026, 12, 8))
    assert first(data, "loans", date(2026, 12, 8))["balance"] == 700_000
    assert len(data["loans"][0]["extras"]) == 1


def test_deleting_a_loan_one_off_restores_it():
    data = spot(loan(TODAY), "loan", 200_000, "2026-12-04")
    args = {"kind": "loan", "id": data["loans"][0]["id"], "extra": data["loans"][0]["extras"][0]["id"]}
    data = budget.apply(data, "delete_extra", args, TODAY)
    assert first(data, "loans")["balance"] == 1_000_000


def test_overpaying_clears_the_loan_without_going_negative():
    row = first(spot(loan(TODAY), "loan", 2_000_000, "2026-12-04"), "loans")
    assert row["balance"] == 0 and row["months_left"] == 0


def test_savings_one_offs_in_out_and_future():
    data = pot(TODAY, rate=0, balance=100_000, monthly=0)
    data = spot(data, "savings", 50_000, "2026-12-04")
    data = spot(data, "savings", -20_000, "2026-12-04", budget=False)
    data = spot(data, "savings", 10_000, "2027-01-20")
    assert first(data, "savings")["balance"] == 130_000
    assert budget.summarise(data, TODAY)["totals"]["savings_planned"] == 50_000
    assert first(data, "savings", date(2027, 1, 20))["balance"] == 140_000
    with pytest.raises(ValueError):
        spot(data, "savings", -999_999, "2026-12-04")
    args = {"kind": "savings", "id": data["savings"][0]["id"], "extra": data["savings"][0]["extras"][0]["id"]}
    assert first(budget.apply(data, "delete_extra", args, TODAY), "savings")["balance"] == 80_000


def test_savings_one_off_is_not_applied_twice_after_an_edit():
    data = spot(pot(TODAY, rate=0, balance=100_000, monthly=0), "savings", 50_000, "2026-12-04")
    item = {**data["savings"][0], "balance": 150_000}
    data = budget.apply(data, "save", {"kind": "savings", "item": item}, TODAY)
    assert first(data, "savings", date(2026, 12, 20))["balance"] == 150_000


def test_plan_pot_takes_one_offs():
    data = add(budget.empty_data(), "plan", TODAY, name="Trip", type="instalments", saved=0,
               payments=[{"date": "2027-04-12", "amount": 100000}])
    data = spot(data, "plan", 60000, "2026-12-04")
    assert first(data, "plans")["saved"] == 60000 and first(data, "plans")["needed_next"] < 20000


def test_one_off_stays_out_of_free_balance_once_counted():
    data = spot(loan(TODAY), "loan", 100_000, "2026-12-04")
    data = budget.apply(data, "set_account", {"balance": 500_000}, TODAY)
    assert budget.summarise(data, TODAY)["account"]["free"] == 500_000 - 50_000


def test_simulator_matches_the_card_and_changes_nothing():
    data = loan(TODAY)
    ident = data["loans"][0]["id"]
    same = budget.simulate(data, {"id": ident}, TODAY)
    row = first(data, "loans")
    assert same["base"]["months"] == row["months_left"] and same["base"]["interest"] == row["interest_left"]
    assert same["months_saved"] == 0 and same["interest_saved"] == 0
    better = budget.simulate(data, {"id": ident, "payment": 80_000, "lump": 100_000}, TODAY)
    assert better["months_saved"] > 0 and better["interest_saved"] > 0 and better["balance_after_one_off"] == 900_000
    assert better["years"][0]["new"] < better["years"][0]["base"]
    assert budget.simulate(data, {"id": ident, "payment": 100}, TODAY)["new"]["months"] is None
    later = budget.simulate(data, {"id": ident, "lump": 100_000, "date": "2027-06-01"}, TODAY)
    assert 0 < later["interest_saved"] < budget.simulate(data, {"id": ident, "lump": 100_000}, TODAY)["interest_saved"]
    assert "extras" not in data["loans"][0]


def test_simulator_prediction_comes_true():
    data = loan(TODAY)
    ident = data["loans"][0]["id"]
    promise = budget.simulate(data, {"id": ident, "lump": 300_000, "date": "2027-02-03"}, TODAY)
    data = spot(data, "loan", 300_000, "2027-02-03")
    row = first(data, "loans")
    assert (row["months_left"], row["interest_left"]) == (promise["new"]["months"], promise["new"]["interest"])
    assert first(data, "loans", date(2027, 11, 15))["balance"] == promise["years"][0]["new"]


@pytest.mark.parametrize("bad", [{"amount": 0}, {"amount": -5}, {"date": "nonsense"}, {"date": "2040-01-01"}])
def test_bad_one_off_rejected(bad):
    with pytest.raises(ValueError):
        spot(loan(TODAY), "loan", bad.get("amount", 100), bad.get("date", "2026-12-04"))

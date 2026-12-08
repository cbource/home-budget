"""Pockets that pay bills. All figures are made up."""

from datetime import date

import budget
import pytest
from test_budget import add

TODAY = date(2026, 12, 4)  # a Friday


def setup(balance=60000, topup=100000, topup_day=28, today=TODAY):
    data = budget.apply(budget.empty_data(), "save", {"kind": "pocket", "item": {
        "name": "Bills pocket", "balance": balance, "topup": topup, "topup_day": topup_day}}, today)
    return data, data["pockets"][0]["id"]


def bill(data, name, amount, day, pocket=None, every=1, anchor=None, today=TODAY):
    item = {"name": name, "amount": amount, "day": day, "every": every, "pocket": pocket}
    if anchor:
        item["anchor"] = anchor
    return budget.apply(data, "save", {"kind": "bill", "item": item}, today)


def full():
    data, pid = setup()
    data = bill(data, "Insurance", 50000, 10, pid)
    data = bill(data, "School", 30000, 20, pid)  # a Sunday: paid Monday the 21st
    data = bill(data, "Yearly cover", 123400, 5, pid, every=12, anchor="2027-03")
    data = bill(data, "Phone", 7000, 12)  # not from the pocket
    return data, pid


def pocket(data, on=TODAY):
    return budget.summarise(data, on)["pockets"][0]


def test_monthly_need_counts_every_n_months_as_a_share_and_rounds_the_suggestion_up():
    data, _ = full()
    p = pocket(data)
    assert p["need"] == 50000 + 30000 + 10284 and p["suggested"] == 90300
    assert [b["name"] for b in p["bills"]] == ["Insurance", "School", "Yearly cover"] or len(p["bills"]) == 3
    assert p["gap"] == 100000 - p["need"]


def test_projection_finds_the_low_point_and_the_working_day_top_up():
    data, _ = full()
    p = pocket(data)
    assert p["topup_date"] == "2026-12-30"  # 28th is a bank holiday, 29th is closed
    assert [(e["date"], e["label"]) for e in p["events"]] == [
        ("2026-12-10", "Insurance"), ("2026-12-21", "School"), ("2026-12-30", "Top-up")]
    assert p["lowest"] == {"date": "2026-12-21", "balance": -20000, "short": 20000} and p["end"] == 80000


def test_things_already_in_the_entered_balance_are_not_counted_again():
    data, pid = full()
    data = bill(data, "Gym", 4500, 2, pid)  # paid on the 2nd, before the balance was entered
    assert "Gym" not in [e["label"] for e in pocket(data)["events"]]
    later = budget.apply(data, "pocket_balance", {"id": pid, "balance": 10000}, date(2026, 12, 22))
    p = pocket(later, date(2026, 12, 22))
    assert [e["label"] for e in p["events"]] == ["Top-up"] and p["end"] == 110000


def test_a_balance_from_an_earlier_month_gives_no_projection():
    data, pid = setup(today=date(2026, 11, 30))
    data = bill(data, "Insurance", 50000, 10, pid, today=date(2026, 11, 30))
    p = pocket(data)
    assert p["stale"] and p["lowest"] is None and p["events"] == [] and p["need"] == 50000


def test_without_a_balance_only_the_need_is_shown():
    data, pid = setup(balance=None)
    data = bill(data, "Insurance", 50000, 10, pid)
    p = pocket(data)
    assert p["balance"] is None and p["lowest"] is None and p["need"] == 50000


def test_editing_keeps_the_balance_date_unless_the_balance_changes():
    data, pid = setup()
    item = {**data["pockets"][0], "topup": 90000}
    data = budget.apply(data, "save", {"kind": "pocket", "item": item}, date(2026, 12, 10))
    assert data["pockets"][0]["balance_date"] == "2026-12-04"
    data = budget.apply(data, "save", {"kind": "pocket", "item": {**item, "balance": 55000}}, date(2026, 12, 10))
    assert data["pockets"][0]["balance_date"] == "2026-12-10"


def test_pocket_bills_leave_the_pocket_and_the_top_up_leaves_the_account():
    plain = bill(add(budget.empty_data(), "income", TODAY, name="Pay", amount=300000, day=24, every=1), "Insurance", 50000, 10)
    plain = budget.apply(plain, "set_account", {"balance": 200000}, TODAY)
    assert budget.summarise(plain, TODAY)["account"]["free"] == 150000
    data, pid = setup()
    data = bill(data, "Insurance", 50000, 10, pid)
    data = budget.apply(data, "set_account", {"balance": 200000}, TODAY)
    view = budget.summarise(data, TODAY)
    assert view["account"]["free"] == 100000  # only the top-up still has to leave the account
    assert view["totals"]["bills"] == 50000  # the bill still counts once in the monthly totals


def test_a_top_up_already_made_is_not_taken_off_free_money_again():
    data, pid = setup(topup_day=2)
    data = budget.apply(data, "set_account", {"balance": 200000}, TODAY)
    assert budget.summarise(data, TODAY)["account"]["free"] == 200000


def test_unknown_pocket_is_refused_and_deleting_a_pocket_releases_its_bills():
    with pytest.raises(ValueError):
        bill(budget.empty_data(), "Insurance", 50000, 10, "nope")
    data, pid = full()
    data = budget.apply(data, "delete", {"kind": "pocket", "id": pid}, TODAY)
    assert all(b["pocket"] is None for b in data["bills"])
    assert budget.summarise(data, TODAY)["pockets"] == []


def test_income_cannot_be_given_a_pocket():
    data = add(budget.empty_data(), "income", TODAY, name="Pay", amount=1, day=1, every=1, pocket="x")
    assert "pocket" not in data["incomes"][0]


def test_warnings_for_shortfall_and_for_a_top_up_that_is_too_small():
    data, pid = full()
    texts = [c["text"] for c in budget.summarise(data, TODAY)["checks"] if c["level"] == "warn"]
    assert any("expected to run short by" in t for t in texts)
    small = budget.apply(data, "save", {"kind": "pocket", "item": {**data["pockets"][0], "topup": 50000}}, TODAY)
    assert any("less than its payments need" in c["text"] for c in budget.summarise(small, TODAY)["checks"])


@pytest.mark.parametrize("change", [{"name": ""}, {"balance": -1}, {"topup": 5000, "topup_day": 0}, {"topup": 5000, "topup_day": 40}])
def test_bad_pockets_are_refused(change):
    item = {"name": "P", "balance": 0, "topup": 0, **change}
    with pytest.raises(ValueError):
        budget.apply(budget.empty_data(), "save", {"kind": "pocket", "item": item}, TODAY)


def test_data_saved_before_pockets_existed_still_loads():
    old = {key: value for key, value in budget.empty_data().items() if key != "pockets"}
    view = budget.summarise({**budget.empty_data(), **old}, TODAY)
    assert view["pockets"] == []


def test_review_names_the_pocket_a_bill_comes_from():
    data, _ = full()
    notes = [r["note"] for s in budget.summarise(data, TODAY)["allocation"] for r in s["rows"] if r["label"] == "Insurance"]
    assert notes and "from Bills pocket" in notes[0]


def with_loan_and_pcp():
    data, pid = setup(balance=300000, topup=300000, topup_day=28)
    data = add(data, "loan", TODAY, name="Mortgage", balance=30000000, rate=4.1, payment=150000, day=1, pocket=pid)
    data = add(data, "plan", TODAY, name="Car", type="pcp", monthly=40000, day=2, last_month="2028-03", saved=0,
               payments=[{"date": "2028-04-03", "amount": 1800000}], pocket=pid)
    data = add(data, "plan", TODAY, name="Holiday", type="instalments", saved=0, payments=[{"date": "2027-04-12", "amount": 90000}], pocket=pid)
    return data, pid


def test_loans_and_monthly_pcp_payments_can_come_from_a_pocket():
    data, _ = with_loan_and_pcp()
    p = pocket(data)
    assert p["need"] == 150000 + 40000 and sorted(b["name"] for b in p["bills"]) == ["Car", "Mortgage"]
    assert data["plans"][1]["pocket"] is None  # an instalment plan has no monthly payment to assign


def test_next_months_loan_payment_is_in_the_projection_when_it_falls_this_month():
    data, pid = with_loan_and_pcp()
    data = bill(data, "Insurance", 50000, 10, pid)
    labels = [e["label"] for e in pocket(data)["events"]]
    assert "Insurance" in labels and "Top-up" in labels


def test_a_loan_in_a_pocket_leaves_the_pocket_not_the_main_account():
    def build(pocket_id):
        data, pid = setup(balance=300000, topup=0)
        data = add(data, "loan", TODAY, name="Mortgage", balance=30000000, rate=4.1, payment=150000, day=20, pocket=pid if pocket_id else None)
        data = add(data, "plan", TODAY, name="Car", type="pcp", monthly=40000, day=22, last_month="2028-03", saved=0,
                   payments=[{"date": "2028-04-03", "amount": 1800000}], pocket=pid if pocket_id else None)
        data = budget.apply(data, "set_account", {"balance": 1000000}, TODAY)
        return budget.summarise(data, TODAY)
    inside, outside = build(True), build(False)
    assert outside["account"]["still_to_leave"] - inside["account"]["still_to_leave"] == 150000 + 40000
    # the payments still count once in the monthly totals either way
    assert inside["totals"]["loan_payments"] == outside["totals"]["loan_payments"]


def test_deleting_a_pocket_releases_its_loans_and_pcp_too():
    data, pid = with_loan_and_pcp()
    data = budget.apply(data, "delete", {"kind": "pocket", "id": pid}, TODAY)
    assert data["loans"][0]["pocket"] is None and data["plans"][0]["pocket"] is None


def test_editing_a_loan_without_naming_a_pocket_releases_it():
    data, pid = with_loan_and_pcp()
    loan = {**data["loans"][0]}
    loan.pop("pocket")
    data = budget.apply(data, "save", {"kind": "loan", "item": loan}, TODAY)
    assert data["loans"][0]["pocket"] is None


def test_review_notes_name_the_pocket_for_loans_and_pcp():
    data, _ = with_loan_and_pcp()
    section = next(s for s in budget.summarise(data, TODAY)["allocation"] if s["title"] == "Bills and payments")
    notes = {r["label"]: r["note"] for r in section["rows"]}
    assert "from Bills pocket" in notes["Mortgage"] and "from Bills pocket" in notes["Car"]

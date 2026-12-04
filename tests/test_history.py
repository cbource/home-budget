"""What an imported history suggests. All figures are made up."""

from datetime import date

import budget
import history
import pytest
from test_budget import add, bill

TODAY = date(2026, 12, 4)


def row(when, text, amount, balance=None, section="", detail=""):
    return {"date": when, "text": text, "detail": detail, "amount": amount, "balance": balance, "section": section}


def months(text, amount, day=5, which=(9, 10, 11), **kw):
    return [row(f"2026-{m:02d}-{day:02d}", text, amount, **kw) for m in which]


def store(account="current", name="Main", rows=()):
    return history.add_import(history.empty(), name, account, "a.csv", list(rows), TODAY)[0]


def found(s, data):
    return {(f["group"], f["title"]) for f in history.analyse(s, data, TODAY)["findings"]}


def get(s, data, group):
    return [f for f in history.analyse(s, data, TODAY)["findings"] if f["group"] == group]


def test_missing_bill_is_suggested_with_a_prefilled_form():
    result = get(store(rows=months("Streaming Service", -1599)), budget.empty_data(), "missing")
    assert len(result) == 1
    assert result[0]["form"] == "bill" and result[0]["item"] == {"name": "Streaming Service", "amount": 1599, "day": 5, "every": 1, "anchor": "2026-11"}


def test_covered_and_changed_bills():
    data = bill(TODAY, name="Streaming", amount=1599, day=5)
    assert get(store(rows=months("Streaming Service", -1599)), data, "missing") == []
    changed = get(store(rows=months("Streaming Service", -1999)), data, "differs")
    assert changed[0]["item"]["amount"] == 1999 and changed[0]["item"]["id"] == data["bills"][0]["id"]


def test_two_amounts_from_one_company_are_two_bills():
    rows = months("Phone Co", -14000) + months("Phone Co", -6300)
    assert sorted(f["item"]["amount"] for f in get(store(rows=rows), budget.empty_data(), "missing")) == [6300, 14000]


def test_weekly_payment_is_shown_monthly():
    rows = [row(f"2026-11-{d:02d}", "Daycare", -3500) for d in (3, 10, 17, 24)]
    result = get(store(rows=rows), budget.empty_data(), "missing")[0]
    assert result["item"]["amount"] == round(3500 * 52 / 12) and "weekly" in result["title"]


def test_transfers_between_own_accounts_are_ignored():
    rows = months("Transfer to Joint", -100000, section="Current") + months("Transfer from Main", 100000, section="Pocket")
    assert history.analyse(store(rows=rows), budget.empty_data(), TODAY)["findings"] == []


def test_one_month_only_lists_bank_payments_and_says_so():
    rows = [row("2026-11-01", "Water Company", -3000, detail="Reference: …"), row("2026-11-02", "Corner Shop", -2000)]
    result = history.analyse(store(rows=rows), budget.empty_data(), TODAY)
    missing = [f for f in result["findings"] if f["group"] == "missing"]
    assert [f["item"]["name"] for f in missing] == ["Water Company"] and "Only one month" in missing[0]["detail"]


def test_everyday_spending_average_and_existing_estimate():
    rows = [row(f"2026-{m:02d}-{d:02d}", "Tesco Stores", -a) for m in (9, 10, 11) for d, a in ((2, 4000), (9, 9000), (21, 15000))]
    result = get(store(rows=rows), budget.empty_data(), "everyday")[0]
    assert result["item"] == {"name": "Groceries", "amount": 28000}
    data = add(budget.empty_data(), "allowance", TODAY, name="Food", amount=15000)
    assert get(store(rows=rows), data, "everyday")[0]["item"]["id"] == data["allowances"][0]["id"]


def test_loan_statement_suggests_balance_and_payment():
    rows = months("Repayment", 45000, balance=None) + [row("2026-11-30", "Interest charged", -3000, balance=-912300)]
    data = add(budget.empty_data(), "loan", TODAY, name="Car loan", balance=1_000_000, rate=5.0, payment=40000, day=5)
    result = get(store("loan", "Car loan", rows), data, "loans")[0]
    assert result["item"]["balance"] == 912300 and result["item"]["payment"] == 45000


def test_savings_statement_suggests_pot_balance_and_monthly():
    rows = [row(f"2026-{m:02d}-01", "Standing transfer", 20000, balance=b) for m, b in ((9, 20000), (10, 40000), (11, 60000))]
    titles = found(store("savings", "Holiday fund", rows), budget.empty_data())
    assert any("Regular saving" in t for _, t in titles) and any("balance" in t for _, t in titles)


def test_dismissed_findings_stay_hidden_and_budget_is_untouched():
    s = store(rows=months("Streaming Service", -1599))
    data = budget.empty_data()
    ident = history.analyse(s, data, TODAY)["findings"][0]["id"]
    s = {**s, "dismissed": [ident]}
    assert all(f["id"] != ident for f in history.analyse(s, data, TODAY)["findings"])
    assert data == budget.empty_data()


def test_reimporting_overlapping_statements_does_not_duplicate():
    s = store(rows=months("Rent", -1000))
    s, skipped = history.add_import(s, "Main", "current", "b.csv", months("Rent", -1000, which=(10, 11, 12)), TODAY)
    assert skipped == 2 and sum(len(i["rows"]) for i in s["imports"]) == 4
    with pytest.raises(ValueError):
        history.add_import(s, "Main", "current", "b.csv", months("Rent", -1000), TODAY)


def test_suggested_form_saves_as_a_real_bill():
    result = get(store(rows=months("Streaming Service", -1599)), budget.empty_data(), "missing")[0]
    data = budget.apply(budget.empty_data(), "save", {"kind": "bill", "item": result["item"]}, TODAY)
    assert data["bills"][0]["amount"] == 1599


def test_a_single_transfer_to_a_person_is_not_a_bill():
    rows = [row("2026-11-01", "Transfer to A Friend", -3000, detail="Reference: lunch")]
    assert get(store(rows=rows), budget.empty_data(), "missing") == []

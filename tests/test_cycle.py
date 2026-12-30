"""The pay period runs from one pay day to the next, not from the 1st to the 31st. Made-up figures."""

from datetime import date

import budget
from test_budget import add

TODAY = date(2027, 2, 27)


def build(income_day=25):
    data = budget.empty_data()
    data = add(data, "income", TODAY, name="Pay", amount=400000, day=income_day, every=1)
    data = add(data, "bill", TODAY, name="Rent", amount=100000, day=3, every=1)
    data = add(data, "bill", TODAY, name="Phone", amount=5000, day=10, every=1)
    data = add(data, "bill", TODAY, name="Gym", amount=3000, day=26, every=1)
    return data


def test_the_pay_period_starts_at_the_last_pay_and_ends_at_the_next():
    cycle = budget.summarise(build(), TODAY)["cycle"]
    assert cycle["start"] == "2027-02-25" and cycle["end"] == "2027-03-25"
    assert cycle["days_left"] == 26


def test_pay_has_to_cover_the_bills_into_the_next_month():
    cycle = budget.summarise(build(), TODAY)["cycle"]
    # Gym 26 Feb has left already; Rent 3 Mar and Phone 10 Mar are inside the period too
    assert cycle["income"] == 400000
    assert cycle["committed"] == 3000 + 100000 + 5000
    assert cycle["left"] == 400000 - 108000


def test_upcoming_lists_what_is_still_to_leave_before_the_next_pay_across_the_month_end():
    cycle = budget.summarise(build(), TODAY)["cycle"]
    names = [(u["date"], u["name"]) for u in cycle["upcoming"]]
    assert names == [("2027-03-03", "Rent"), ("2027-03-10", "Phone")]


def test_nothing_is_a_pay_period_without_income():
    data = budget.empty_data()
    data = add(data, "bill", TODAY, name="Rent", amount=100000, day=1, every=1)
    assert budget.summarise(data, TODAY)["cycle"] is None


def test_small_side_income_does_not_split_the_period():
    data = add(build(), "income", TODAY, name="Refund", amount=1000, day=12, every=1)
    cycle = budget.summarise(data, TODAY)["cycle"]
    assert cycle["start"] == "2027-02-25" and cycle["end"] == "2027-03-25"
    assert cycle["income"] == 401000  # the refund on 12 March lands inside this period


def test_forecast_months_do_not_carry_a_pay_period():
    assert budget.summarise(build(), TODAY, lookahead=False)["cycle"] is None

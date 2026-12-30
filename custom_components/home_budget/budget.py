"""Budget calculations. Pure Python, no Home Assistant imports.

All money is held as integer cents. Months are "YYYY-MM" strings. Nothing here
runs on a schedule: paid status and loan balances are derived from the date.
"""

from __future__ import annotations

import calendar
import copy
import re
import uuid
from datetime import date, timedelta

try:
    from . import insights, investments, region, workdays
except ImportError:  # tests import the modules directly
    import insights
    import investments
    import region
    import workdays

INBOUND_KEY = re.compile(r"[a-z0-9]{1,40}:[a-z0-9]{1,40}")
SENSOR = re.compile(r"[a-z_]+\.[a-z0-9_]+")
SYMBOL = re.compile(r"[A-Z0-9.\-=^]{1,20}")
MAX_LOTS = 600
MAX_EXTRAS = 200
MAX_POCKETS = 20
FREQUENCIES = (1, 2, 3, 6, 12)
MAX_CENTS = 100_000_000_000
LISTS = {"bill": "bills", "income": "incomes", "loan": "loans", "savings": "savings", "plan": "plans", "holding": "holdings", "allowance": "allowances", "pocket": "pockets", "transfer": "transfers"}
MOVABLE = ("bill", "income", "loan", "savings", "plan", "holding", "allowance")
MAX_SCENARIOS = 30
MAX_AHEAD = 36  # months a forecast may look ahead
PLAN_TYPES = ("pcp", "instalments")
MAX_PAYMENTS = 24


def empty_data() -> dict:
    return {"bills": [], "incomes": [], "loans": [], "savings": [], "plans": [], "holdings": [], "allowances": [], "pockets": [], "transfers": [], "scenarios": [], "inbound_labels": {}, "account_meta": {}, "prices": {}, "months": {}, "energy": {}, "review": None, "account": None}


# --- dates -----------------------------------------------------------------


def month_of(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def month_index(month: str) -> int:
    year, number = month.split("-")
    return int(year) * 12 + int(number) - 1


def month_from_index(index: int) -> str:
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def due_date(month: str, day: int) -> date:
    """Due date in a month; day 31 means the last day of shorter months."""
    year, number = (int(part) for part in month.split("-"))
    return date(year, number, min(day, calendar.monthrange(year, number)[1]))


def is_due_month(item: dict, month: str) -> bool:
    return (month_index(month) - month_index(item["anchor"])) % item["every"] == 0


def pay_date(month: str, day: int, income: bool = False, exact: bool = False) -> date:
    """Day money actually moves: payments roll forward, income arrives early.

    A credit card can be paid any day, weekends included, so it keeps its own date (exact).
    """
    if exact:
        return due_date(month, day)
    adjust = workdays.previous_working if income else workdays.next_working
    return adjust(due_date(month, day))


def window(item: dict) -> tuple[date | None, date | None]:
    """First and last day an item runs, when it has a start or an end date."""
    first, last = item.get("starts"), item.get("ends")
    return (date.fromisoformat(first) if first else None, date.fromisoformat(last) if last else None)


def runs_on(item: dict, when: date) -> bool:
    first, last = window(item)
    return (first is None or when >= first) and (last is None or when <= last)


# --- electricity from the Energy dashboard ----------------------------------


def energy_estimate(data: dict, item: dict, period: str, today: date) -> tuple[int, str] | None:
    """The previous month's use. Until that month is over, the last complete one."""
    months = data.get("energy", {})
    wanted = month_from_index(month_index(period) - 1)
    finished = sorted(m for m in months if m <= wanted and m < month_of(today))
    if not finished:
        return None
    entry = months[finished[-1]]
    credit = entry["export"] if item.get("export", True) else 0
    amount = max(entry["cost"] - credit + item.get("extra", 0), 0)
    name = date.fromisoformat(f"{finished[-1]}-01").strftime("%B")
    return amount, f"Energy dashboard: {name} use"


# --- bills and income ------------------------------------------------------


def occurrences(item: dict, today: date, income: bool = False, data: dict | None = None) -> list[dict]:
    """Rows for the money moving this month, or one "next due" row if none is.

    A "period" is the month an occurrence is scheduled in; moving to a working
    day can put it in the neighbouring month.
    """
    month = month_of(today)
    now = month_index(month)

    def row(period: str, this_month: bool) -> dict:
        override = item.get("overrides", {}).get(period, {})
        when = pay_date(period, item["day"], income)
        manual = override.get("paid")
        paid = this_month and (manual if manual is not None else when <= today)
        estimate = energy_estimate(data, item, period, today) if data and item.get("source") == "energy" else None
        usual = estimate[0] if estimate else item["amount"]
        return {
            "pocket": item.get("pocket"),
            "source": item.get("source", ""),
            "extra": item.get("extra", 0),
            "export": item.get("export", True),
            "estimate": estimate[1] if estimate and "amount" not in override else None,
            **{key: item[key] for key in ("id", "name", "amount", "day", "every", "anchor")},
            "starts": item.get("starts", ""),
            "ends": item.get("ends", ""),
            "state": "",
            "period": period,
            "due_this_month": this_month,
            "due": when.isoformat(),
            "moved": when != due_date(period, item["day"]),
            "month_amount": override.get("amount", usual),
            "amount_changed": "amount" in override,
            "paid": bool(paid),
            "manual": manual is not None,
        }

    periods = [month_from_index(now + offset) for offset in (-1, 0, 1)]
    rows = [
        row(p, True)
        for p in periods
        if is_due_month(item, p)
        and month_of(pay_date(p, item["day"], income)) == month
        and runs_on(item, pay_date(p, item["day"], income))
    ]
    if rows:
        return rows
    for offset in range(0, 15):
        period = month_from_index(now + offset)
        when = pay_date(period, item["day"], income)
        if is_due_month(item, period) and when > today and runs_on(item, when):
            found = row(period, False)
            found["state"] = "upcoming" if item.get("starts") and date.fromisoformat(item["starts"]) > today else ""
            return [found]
    first, last = window(item)
    if last and last < today:  # finished: shown once, never counted
        found = row(month_of(last), False)
        found["state"] = "ended"
        return [found]
    return [row(month_from_index(now + 12), False)]


def payment_period(day: int, today: date, exact: bool = False) -> int:
    """Month index of "this month's payment" for a monthly payment."""
    now = month_index(month_of(today))
    for index in (now, now - 1):
        if month_of(pay_date(month_from_index(index), day, exact=exact)) == month_of(today):
            return index
    return now


# --- loans -----------------------------------------------------------------


def monthly_interest(balance: int, rate: float) -> int:
    return int(balance * rate / 1200 + 0.5)


def loan_status(loan: dict, today: date) -> dict:
    """Roll the loan forward from the last entered balance to today."""
    current = month_of(today)
    now = month_index(current)
    counted = month_index(loan["counted_through"])
    balance = loan["balance"]
    first_day, last_day = window(loan)
    exact = bool(loan.get("card"))
    rows = []
    pending_current = False
    waiting = _unapplied(loan)  # one-off payments not yet in the entered balance

    def pay_extras(by: date) -> None:
        nonlocal balance
        while waiting and extra_day(waiting[0]) <= by:
            balance -= min(waiting.pop(0)["amount"], balance)

    def row(period: str, amount: int, paid: bool, manual: bool, locked: bool) -> dict:
        when = pay_date(period, loan["day"], exact=exact)
        return {
            "period": period,
            "due": when.isoformat(),
            "moved": when != due_date(period, loan["day"]),
            "month_amount": amount,
            "paid": paid,
            "manual": manual,
            "locked": locked,
        }

    # Payments already inside the entered balance that left the bank this month.
    for index in (now - 1, now):
        period = month_from_index(index)
        if index <= counted and month_of(pay_date(period, loan["day"], exact=exact)) == current and runs_on(loan, pay_date(period, loan["day"], exact=exact)):
            amount = loan.get("counted_payment", loan["payment"]) if index == counted else loan["payment"]
            rows.append(row(period, amount, True, False, True))

    for index in range(counted + 1, now + 1):
        period = month_from_index(index)
        when = pay_date(period, loan["day"], exact=exact)
        if not runs_on(loan, when):
            continue  # not started yet, or already finished
        pay_extras(min(when, today))
        if balance <= 0:
            break
        override = loan.get("overrides", {}).get(period, {}).get("paid")
        due = when <= today
        interest = monthly_interest(balance, loan["rate"])
        payment = min(loan["payment"], balance + interest)
        taken = override if override is not None else due
        if month_of(when) == current and payment:
            rows.append(row(period, payment, bool(taken), override is not None, False))
        if index == now:
            pending_current = not taken
        if taken:
            balance += interest - payment
        elif due:
            balance += interest  # missed payment: interest still accrues

    pay_extras(today)

    first = now + (0 if pending_current or counted < now - 1 else 1)
    outlook = project(balance, loan["rate"], loan["payment"], loan["day"], first, waiting, exact)
    ended = bool(last_day and last_day < today)
    upcoming = bool(first_day and month_of(first_day) > current)
    if ended:  # finished early: nothing is owed and nothing more is paid
        balance, rows = 0, []
    return {
        **{key: loan[key] for key in ("id", "name", "rate", "payment", "day")},
        "pocket": loan.get("pocket"),
        "card": bool(loan.get("card")),
        "mode": loan.get("mode") if loan.get("card") else None,
        "limit": loan.get("limit") or None,
        "available": max(loan["limit"] - balance, 0) if loan.get("card") and loan.get("limit") else None,
        "balance": balance,
        "starts": loan.get("starts", ""),
        "ends": loan.get("ends", ""),
        "state": "ended" if ended else "upcoming" if upcoming else "",
        "rows": rows,
        "extras": extras_view(loan, today),
        "next_period": month_from_index(first),
        "months_left": outlook["months"],
        "payoff_month": outlook["payoff_month"] if balance and not ended else None,
        "interest_left": outlook["interest"],
        "never_repaid": outlook["months"] is None,
        "entered_balance": loan["balance"],
        "entered_on": loan.get("entered_on"),
    }


def project(balance: int, rate: float, payment: int, day: int, first: int, extras: list[dict], exact: bool = False) -> dict:
    """Run a loan forward month by month, with any future one-off payments."""
    waiting = sorted(extras, key=extra_day)
    months = interest_total = paid = 0
    series: list[tuple[str, int]] = []
    last = None
    index = first
    while balance > 0:
        month = month_from_index(index)
        when = pay_date(month, day, exact=exact)
        while waiting and extra_day(waiting[0]) <= when and balance:
            extra = waiting.pop(0)
            used = min(extra["amount"], balance)
            balance -= used
            paid += used
            last = month_of(extra_day(extra))
        if balance <= 0:
            break
        interest = monthly_interest(balance, rate)
        if (payment <= interest and not waiting) or months >= 1200:
            return {"months": None, "interest": None, "paid": None, "payoff_month": None, "series": series}
        amount = min(payment, balance + interest)
        balance += interest - amount
        interest_total += interest
        paid += amount
        months += 1
        last = month
        series.append((month, balance))
        index += 1
    return {"months": months, "interest": interest_total, "paid": paid, "payoff_month": last, "series": series}


def simulate(data: dict, args: dict, today: date) -> dict:
    """Compare a loan as it stands with a different payment and/or a one-off."""
    loan = _find(data, "loan", args.get("id"))
    status = loan_status(loan, today)
    first = month_index(status["next_period"])
    future = [e for e in _unapplied(loan) if extra_day(e) > today]
    payment = loan["payment"] if args.get("payment") is None else _cents(args["payment"], "Monthly payment")
    balance = status["balance"]
    lump = _cents(args.get("lump") or 0, "One-off payment")
    new_balance, new_extras = balance, list(future)
    if lump:
        try:
            when = date.fromisoformat(args.get("date") or today.isoformat())
        except ValueError as err:
            raise ValueError("Date must look like YYYY-MM-DD") from err
        if workdays.next_working(when) <= today:
            new_balance = max(balance - lump, 0)
        else:
            new_extras.append({"amount": lump, "date": when.isoformat()})
    exact = bool(loan.get("card"))
    base = project(balance, loan["rate"], loan["payment"], loan["day"], first, future, exact)
    new = project(new_balance, loan["rate"], payment, loan["day"], first, new_extras, exact)

    def at(run: dict, start: int, years: int) -> int | None:
        index = years * 12 - 1
        if index < len(run["series"]):
            return run["series"][index][1]
        return 0 if run["months"] is not None else None

    longest = max(len(base["series"]), len(new["series"]))
    years = [y for y in (1, 2, 3, 5, 10, 15, 20, 25, 30) if (y - 1) * 12 < longest]
    strip = lambda run: {k: v for k, v in run.items() if k != "series"}  # noqa: E731
    both = base["months"] is not None and new["months"] is not None
    return {
        "balance": balance,
        "balance_after_one_off": new_balance,
        "payment": payment,
        "base": strip(base),
        "new": strip(new),
        "months_saved": base["months"] - new["months"] if both else None,
        "interest_saved": base["interest"] - new["interest"] if both else None,
        "years": [{"years": y, "base": at(base, balance, y), "new": at(new, new_balance, y)} for y in years],
    }


# --- one-off ("spot") payments ----------------------------------------------
#
# Dated payments outside the regular ones: extra off a loan, or into and out of
# a savings or plan pot. "applied" means the stored balance already holds it.


def extra_day(extra: dict) -> date:
    return workdays.next_working(date.fromisoformat(extra["date"]))


def _unapplied(item: dict) -> list[dict]:
    return sorted((e for e in item.get("extras", []) if not e.get("applied")), key=extra_day)


def apply_extras(item: dict, key: str, by: date) -> None:
    """Move due one-offs into a pot's balance."""
    for extra in _unapplied(item):
        if extra_day(extra) > by:
            break
        after = max(item[key] + extra["amount"], 0)
        extra.update(applied=True, moved=after - item[key])
        item[key] = after


def extras_view(item: dict, today: date) -> list[dict]:
    return [
        {
            "id": e["id"], "date": e["date"], "due": extra_day(e).isoformat(), "amount": e["amount"],
            "budget": e.get("budget", True), "done": extra_day(e) <= today,
        }
        for e in sorted(item.get("extras", []), key=extra_day)
    ]


def month_extras(view: dict, section: str) -> list[tuple[dict, dict]]:
    """(owner, one-off) pairs that count against this month's money."""
    return [
        (owner, e)
        for owner in view[section]
        for e in owner["extras"]
        if e["budget"] and e["due"][:7] == view["month"]
    ]


# --- interest on pots --------------------------------------------------------
#
# Savings and plan pots earn interest, credited on the 1st for the month just
# ended, on the balance at that point. "credited" is the month still accruing.



def month_interest(balance: int, item: dict) -> int:
    kept = 1 - region.current.savings_tax if item.get("dirt", True) else 1
    return int(balance * item.get("rate", 0) / 1200 * kept + 0.5)


def accrue(item: dict, key: str, today: date, before=None) -> None:
    """Add interest for finished months. `before` applies money leaving by a date."""
    if not item.get("rate"):
        return
    for index in range(month_index(item.get("credited", month_of(today))), month_index(month_of(today))):
        if before:
            year, number = divmod(index, 12)
            before(date(year, number + 1, calendar.monthrange(year, number + 1)[1]))
        gain = month_interest(item[key], item)
        item[key] += gain
        item["earned"] = item.get("earned", 0) + gain
    item["credited"] = month_of(today)


def _interest_view(item: dict, balance: int) -> dict:
    return {
        "rate": item.get("rate", 0),
        "dirt": item.get("dirt", True),
        "earned": item.get("earned", 0),
        "monthly_interest": month_interest(balance, item),
    }


def _interest_fields(item: dict, old: dict | None, key: str, today: date) -> dict:
    rate = item.get("rate", 0)
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 100:
        raise ValueError("Interest rate must be between 0 and 100")
    earned = 0
    if old:
        earned = old.get("earned", 0)
    return {"rate": float(rate), "dirt": bool(item.get("dirt", True)), "credited": month_of(today), "earned": earned}


# --- automatic transfers into pots -------------------------------------------
#
# A pot with a "save_day" gets its monthly amount added on that day. The day
# moves to a working day but never leaves its month. Undoing a month removes it.


def transfer_date(month: str, day: int) -> date:
    when = pay_date(month, day)
    return when if month_of(when) == month else workdays.previous_working(due_date(month, day))


def transfer(item: dict, key: str, by: date, amount_for) -> None:
    """Record every transfer that has fallen due on or before `by`."""
    if not item.get("save_day"):
        return
    for index in range(month_index(item["auto_through"]) + 1, month_index(month_of(by)) + 1):
        month = month_from_index(index)
        if transfer_date(month, item["save_day"]) > by:
            break
        done = item.setdefault("done", {})
        if month not in done:
            amount = amount_for(item, month)
            if amount:
                item[key] += amount
                done[month] = amount
        item["auto_through"] = month


def savings_amount(pot: dict, month: str) -> int:
    return min(pot["monthly"], max(pot["target"] - pot["balance"], 0)) if pot["target"] else pot["monthly"]


def plan_amount(plan: dict, month: str) -> int:
    """The suggested set-aside for a month, given what is in the pot then."""
    now = month_index(month)
    pot, running, needed = plan["saved"], 0, 0
    for payment in sorted(plan["payments"], key=lambda p: p["date"]):
        if payment.get("settled") or payment.get("paid"):
            continue
        due = month_index(month_of(workdays.next_working(date.fromisoformat(payment["date"]))))
        if due <= now:
            pot -= min(pot, payment["amount"])
            continue
        running += payment["amount"]
        needed = max(needed, -(-max(running - pot, 0) // (due - now)))
    return needed


def roll_savings(pot: dict, today: date) -> None:
    """Bring a savings pot up to date: transfers, one-offs and interest."""

    def moves(by: date) -> None:
        transfer(pot, "balance", by, savings_amount)
        apply_extras(pot, "balance", by)

    accrue(pot, "balance", today, moves)
    moves(today)


def _transfer_fields(item: dict, old: dict | None, today: date) -> dict:
    day = item.get("save_day") or 0
    if day:
        _day(day)
    if not day:
        return {"save_day": 0}
    if old and old.get("save_day") == day:
        return {"save_day": day, "auto_through": old["auto_through"]}
    # The balance entered now already covers any date that has passed.
    now = month_index(month_of(today))
    passed = transfer_date(month_of(today), day) <= today
    return {"save_day": day, "auto_through": month_from_index(now if passed else now - 1)}


def _transfer_view(item: dict, month: str) -> dict:
    day = item.get("save_day", 0)
    return {"save_day": day, "save_date": transfer_date(month, day).isoformat() if day else None}


# --- savings ---------------------------------------------------------------


def savings_status(stored: dict, today: date) -> dict:
    pot = copy.deepcopy(stored)
    roll_savings(pot, today)
    month = month_of(today)
    done = month in pot.get("done", {})
    target = pot["target"]
    remaining = max(target - pot["balance"], 0) if target else None
    if done:
        planned = pot["done"][month]
    elif target:
        planned = min(pot["monthly"], remaining)
    else:
        planned = pot["monthly"]
    needed = None
    if target and pot["target_date"] and remaining:
        until = month_index(pot["target_date"][:7]) - month_index(month)
        months = max(until + (0 if done else 1), 1)
        needed = -(-remaining // months)
    return {
        **{key: pot[key] for key in ("id", "name", "balance", "target", "target_date", "monthly")},
        "remaining": remaining,
        "progress": min(pot["balance"] / target, 1) if target else None,
        "planned": planned,
        "done": done,
        "needed_monthly": needed,
        **_interest_view(pot, pot["balance"]),
        **_transfer_view(pot, month),
        "extras": extras_view(pot, today),
    }


# --- payment plans (PCP, instalments) --------------------------------------
#
# A plan has an optional monthly payment (paid from income, like a loan) and a
# list of dated payments that are saved for in the plan's own pot.


def payment_paid(payment: dict, today: date) -> bool:
    if payment.get("paid") is not None:
        return payment["paid"]
    return payment_day(payment) <= today


def payment_day(payment: dict) -> date:
    return workdays.next_working(date.fromisoformat(payment["date"]))


def _take(plan: dict, payment: dict) -> None:
    used = min(plan["saved"], payment["amount"])
    plan["saved"] -= used
    payment.update(settled=True, from_pot=used)


def settle(plan: dict, today: date) -> None:
    """Bring the pot up to date: interest, and payments taken out as far as it covers them."""

    def leaving(by: date) -> None:
        transfer(plan, "saved", by, plan_amount)
        apply_extras(plan, "saved", by)
        for payment in sorted(plan["payments"], key=lambda p: p["date"]):
            if not payment.get("settled") and payment_paid(payment, by):
                _take(plan, payment)

    accrue(plan, "saved", today, leaving)
    transfer(plan, "saved", today, plan_amount)
    apply_extras(plan, "saved", today)
    for payment in sorted(plan["payments"], key=lambda p: p["date"]):
        paid = payment_paid(payment, today)
        if paid and not payment.get("settled"):
            _take(plan, payment)
        elif not paid and payment.get("settled"):
            plan["saved"] += payment.get("from_pot", 0)
            payment.update(settled=False, from_pot=0)


def plan_status(stored: dict, today: date) -> dict:
    plan = copy.deepcopy(stored)
    settle(plan, today)
    month = month_of(today)
    now = month_index(month)

    monthly_rows = []
    months_left = 0
    if plan["monthly"]:
        for index in range(now - 1, month_index(plan["last_month"]) + 1):
            period = month_from_index(index)
            when = pay_date(period, plan["day"])
            in_month = month_of(when) == month
            if index < now and not in_month:
                continue
            manual = plan.get("overrides", {}).get(period, {}).get("paid")
            paid = manual if manual is not None else when <= today
            months_left += not paid
            if in_month:
                monthly_rows.append({
                    "period": period, "due": when.isoformat(), "moved": when != due_date(period, plan["day"]),
                    "amount": plan["monthly"], "paid": paid, "manual": manual is not None,
                })

    pot = plan["saved"]
    rows = []
    for payment in sorted(plan["payments"], key=lambda p: p["date"]):
        paid = payment_paid(payment, today)
        when = payment_day(payment)
        due_month = month_of(when)
        overdue = not paid and when <= today
        this_month = due_month == month or overdue or (paid and payment.get("paid_month") == month)
        covered = payment.get("from_pot", 0) if paid else 0
        if not paid and this_month:
            covered = min(pot, payment["amount"])
            pot -= covered
        rows.append({
            "id": payment["id"],
            "amount": payment["amount"],
            "date": payment["date"],
            "due": when.isoformat(),
            "paid": paid,
            "manual": payment.get("paid") is not None,
            "overdue": overdue,
            "due_this_month": this_month,
            "from_savings": covered,
            "month_amount": payment["amount"] - covered,
        })

    # What to set aside each month so that every later payment is covered by
    # the end of the month before it falls due.
    done = month in plan.get("done", {})
    needed = needed_next = running = 0
    for row in rows:
        if row["paid"] or row["due_this_month"]:
            continue
        running += row["amount"]
        short = max(running - pot, 0)
        months = max(month_index(row["due"][:7]) - now, 1)
        needed = max(needed, -(-short // months))
        needed_next = max(needed_next, -(-short // max(months - 1, 1)))

    unpaid = sum(row["amount"] for row in rows if not row["paid"])
    return {
        **{key: plan[key] for key in ("id", "name", "type", "monthly", "day", "last_month")},
        "pocket": plan.get("pocket"),
        "save_from": plan.get("save_from", ""),
        "monthly_rows": monthly_rows,
        "months_left": months_left,
        "payments": rows,
        "saved": plan["saved"],
        "to_save_for": unpaid,
        "owed": unpaid + months_left * plan["monthly"],
        "progress": min(plan["saved"] / unpaid, 1) if unpaid else None,
        "planned": plan["done"][month] if done else needed,
        "done": done,
        "needed_next": needed_next if done else needed,
        **_interest_view(plan, plan["saved"]),
        **_transfer_view(plan, month),
        "extras": extras_view(plan, today),
    }


# --- pockets: accounts that pay bills -----------------------------------------
#
# A pocket holds money for bills and is topped up monthly. Bills assigned to it
# leave the pocket, not the main account; the top-up leaves the main account.


def pocket_status(pocket: dict, payments: list[dict], today: date) -> dict:
    month = month_of(today)
    mine = [r for r in payments if r.get("pocket") == pocket["id"]]
    by_bill: dict[str, list[dict]] = {}
    for row in mine:
        by_bill.setdefault(row["id"], []).append(row)
    shares = []
    for rows in by_bill.values():
        average = sum(r["month_amount"] for r in rows) // len(rows)
        shares.append({"id": rows[0]["id"], "name": rows[0]["name"], "every": rows[0]["every"], "amount": average,
                       "share": -(-average // rows[0]["every"])})
    need = sum(s["share"] for s in shares)
    due = [r for r in mine if r["due_this_month"]]
    topup = pocket.get("topup", 0)
    topup_date = transfer_date(month, pocket["topup_day"]).isoformat() if topup and pocket.get("topup_day") else None

    balance, start = pocket.get("balance"), pocket.get("balance_date")
    stale = balance is not None and (start is None or start[:7] != month)
    events: list[tuple] = []
    points: list[dict] = []
    lowest = None
    if balance is not None and not stale:
        for row in due:
            if row["paid"] and row["due"] <= start:
                continue  # already out of the balance that was entered
            when = row["due"] if row["paid"] else max(row["due"], today.isoformat())
            events.append((when, 1, row["name"], -row["month_amount"]))
        if topup_date and topup_date > start:
            events.append((topup_date, 0, "Top-up", topup))
        running = balance
        for when, _, label, amount in sorted(events):
            running += amount
            points.append({"date": when, "label": label, "amount": amount, "balance": running})
        low = min([{"date": start, "label": "Balance entered", "balance": balance}, *points], key=lambda p: p["balance"])
        lowest = {"date": low["date"], "balance": low["balance"], "short": max(-low["balance"], 0)}
    return {
        "id": pocket["id"], "name": pocket["name"], "balance": balance, "balance_date": start, "stale": stale,
        "topup": topup, "topup_day": pocket.get("topup_day", 0), "topup_date": topup_date,
        "bills": shares, "need": need, "suggested": -(-need // 100) * 100 if need else 0,
        "gap": topup - need if topup else None, "due_total": sum(r["month_amount"] for r in due),
        "events": points, "lowest": lowest, "end": points[-1]["balance"] if points else balance if lowest else None,
    }


def pocket_payments(view: dict) -> list[dict]:
    """Everything a pocket can pay as uniform rows: bills, loan payments and monthly PCP payments."""
    rows = [r for r in view["bills"] if r.get("state") != "ended"]
    steady = lambda owner, amount, kind: {  # noqa: E731
        "id": owner["id"], "name": owner["name"], "every": 1, "pocket": owner["pocket"], "kind": kind,
        "month_amount": amount, "due": None, "paid": False, "due_this_month": False,
    }
    for loan in view["loans"]:
        if not loan["pocket"]:
            continue
        found = [{**steady(loan, r["month_amount"], "loan"), "due": r["due"], "paid": r["paid"], "due_this_month": True} for r in loan["rows"]]
        rows += found or ([steady(loan, loan["payment"], "loan")] if loan["balance"] > 0 else [])
    for plan in view["plans"]:
        if not plan["pocket"] or not plan["monthly"]:
            continue
        found = [{**steady(plan, r["amount"], "pcp"), "due": r["due"], "paid": r["paid"], "due_this_month": True} for r in plan["monthly_rows"]]
        rows += found or ([steady(plan, plan["monthly"], "pcp")] if plan["months_left"] else [])
    return rows


# --- recurring investing ----------------------------------------------------
#
# A holding may buy a fixed euro amount each month. Once the day arrives the
# purchase is recorded using the latest known price and marked as estimated, so
# the units can be corrected from the broker's confirmation.


def unit_price(holding: dict, prices: dict) -> float | None:
    manual = holding.get("manual_price")
    quote = prices.get(holding["symbol"], {})
    if quote.get("base", "EUR") != region.current.currency:
        quote = {}
    return manual if manual is not None else quote.get("eur")


def buy_due(data: dict, today: date) -> None:
    for holding in data["holdings"]:
        recurring = holding.get("recurring")
        price = unit_price(holding, data["prices"])
        if not recurring or not price:
            continue
        for index in range(month_index(recurring["through"]) + 1, month_index(month_of(today)) + 1):
            period = month_from_index(index)
            when = pay_date(period, recurring["day"])
            if when > today:
                break
            holding["lots"].append({
                "date": when.isoformat(), "units": round(recurring["amount"] / 100 / price, 6),
                "cost": recurring["amount"], "estimated": True,
            })
            recurring["through"] = period


def recurring_status(holding: dict, today: date) -> dict | None:
    recurring = holding.get("recurring")
    if not recurring:
        return None
    month = month_of(today)
    now = month_index(month)
    rows = []
    upcoming = None
    for index in (now - 1, now, now + 1, now + 2):
        period = month_from_index(index)
        when = pay_date(period, recurring["day"])
        if month_of(when) == month:
            # A month before the plan was set up still costs money, but its
            # purchase is not recorded: the shares entered may already include it.
            earlier = index < month_index(recurring.get("first", period))
            bought = not earlier and index <= month_index(recurring["through"])
            rows.append({"period": period, "due": when.isoformat(), "amount": recurring["amount"],
                         "done": earlier or bought or when <= today, "recorded": bought, "earlier": earlier})
        if upcoming is None and when > today and index > month_index(recurring["through"]):
            upcoming = when.isoformat()
    return {"amount": recurring["amount"], "day": recurring["day"], "rows": rows, "next": upcoming}


# --- summary ---------------------------------------------------------------


def item_key(kind: str, item_id: str, period: str, month: str) -> str:
    return f"{kind}:{item_id}" if period == month else f"{kind}:{item_id}:{period}"


def _outgoing_keys(view: dict) -> list[tuple[str, int, bool, str]]:
    """(key, amount, gone, date) for everything leaving the account this month."""
    month = view["month"]
    year, number = (int(part) for part in month.split("-"))
    end = date(year, number, calendar.monthrange(year, number)[1]).isoformat()  # undated plans count at month end
    rows = [
        (item_key("bill", r["id"], r["period"], month), r["month_amount"], r["paid"], r["due"])
        for r in view["bills"]
        if r["due_this_month"] and not r.get("pocket")
    ]
    rows += [
        (item_key("transfer", r["id"], r["period"], month), r["month_amount"], r["paid"], r["due"])
        for r in view.get("transfers", [])
        if r["due_this_month"]
    ]
    rows += [
        (f"pocket:{p['id']}", p["topup"], p["topup_date"] <= view["today"], p["topup_date"])
        for p in view.get("pockets", [])
        if p["topup_date"] and p["topup_date"][:7] == view["month"]
    ]
    for loan in view["loans"]:
        if not loan["pocket"]:
            rows += [(item_key("loan", loan["id"], r["period"], month), r["month_amount"], r["paid"], r["due"]) for r in loan["rows"]]
    rows += [(f"savings:{pot['id']}", pot["planned"], pot["done"], pot["save_date"] or end) for pot in view["savings"] if pot["planned"]]
    for plan in view["plans"]:
        if not plan["pocket"]:
            rows += [(item_key("plan", plan["id"], r["period"], month), r["amount"], r["paid"], r["due"]) for r in plan["monthly_rows"]]
        rows += [(f"due:{p['id']}", p["month_amount"], p["paid"], p["due"]) for p in plan["payments"] if p["due_this_month"]]
        if plan["planned"] and not plan.get("save_from"):
            rows.append((f"aside:{plan['id']}", plan["planned"], plan["done"], plan["save_date"] or end))
    rows += [(f"fund:{r['plan']}", r["month_amount"], r["paid"], r["due"]) for r in view.get("funded", [])]
    for holding in view["holdings"]:
        if holding["recurring"]:
            rows += [(item_key("invest", holding["id"], r["period"], month), r["amount"], r["done"], r["due"]) for r in holding["recurring"]["rows"]]
    for section in ("loans", "savings", "plans"):
        rows += [(f"extra:{e['id']}", e["amount"], e["done"], e["due"]) for _, e in month_extras(view, section)]
    return rows


def inbound_rows(inbound: list[dict], today: date) -> list[dict]:
    """Money other budgets send here, shaped like income rows so every calculation counts it."""
    month = month_of(today)
    rows = []
    for item in inbound:
        if item.get("kind") == "fund":
            continue
        rows.append({
            "pocket": None, "source": "", "extra": 0, "export": True, "estimate": None,
            "id": item["key"], "name": item["name"], "amount": item["amount"], "day": int(item["due"][8:10]),
            "every": 1, "anchor": item["period"], "period": item["period"], "due_this_month": item["due"][:7] == month,
            "due": item["due"], "moved": False, "month_amount": item["amount"], "amount_changed": False,
            "paid": item["paid"], "manual": False, "transfer": True,
        })
    return rows


def funded_rows(inbound: list[dict], today: date) -> list[dict]:
    """Savings this budget puts aside for a plan that lives in another budget (amount, date and paid state only)."""
    month = month_of(today)
    return [
        {
            "id": item["key"], "plan": item["plan"], "name": item["name"], "amount": item["amount"], "month_amount": item["amount"],
            "due": item["due"], "paid": item["paid"], "period": item["period"], "due_this_month": item["due"][:7] == month,
            "external": True,
        }
        for item in inbound
        if item.get("kind") == "fund"
    ]


def _labels(view: dict) -> dict[str, str]:
    """Names for the keys _outgoing_keys produces, so a projection can say what each payment is."""
    names = {}
    for r in view["bills"]:
        names[f"bill:{r['id']}"] = r["name"]
    for loan in view["loans"]:
        names[f"loan:{loan['id']}"] = loan["name"]
    for plan in view["plans"]:
        names[f"plan:{plan['id']}"] = plan["name"]
        names[f"aside:{plan['id']}"] = f"Put aside for {plan['name']}"
        for p in plan["payments"]:
            names[f"due:{p['id']}"] = plan["name"]
    for r in view["transfers"]:
        names[f"transfer:{r['id']}"] = "Transfer to another budget"
    for r in view.get("funded", []):
        names[f"fund:{r['plan']}"] = r["name"]
    for p in view["pockets"]:
        names[f"pocket:{p['id']}"] = f"Top-up: {p['name']}"
    for pot in view["savings"]:
        names[f"savings:{pot['id']}"] = f"Savings: {pot['name']}"
    for h in view["holdings"]:
        names[f"invest:{h['id']}"] = f"Investing: {h['name']}"
    for r in view["incomes"]:
        names[f"income:{r['id']}"] = r["name"]
    return names


def _event_name(names: dict[str, str], key: str) -> str:
    parts = key.split(":")
    return names.get(":".join(parts[:2]), "Payment")


def account_events(view: dict, account: dict, accounted: set, month: str) -> dict:
    """What will move in the account from the balance date to the end of the month, and the lowest it gets."""
    names = _labels(view)
    events = []
    for key, amount, gone, when in _outgoing_keys(view):
        if gone and key in accounted:
            continue
        events.append({"date": max(when, account["date"]), "label": _event_name(names, key), "amount": -amount})
    for r in view["incomes"]:
        if not r["due_this_month"]:
            continue
        if r["paid"] and item_key("income", r["id"], r["period"], month) in accounted:
            continue
        events.append({"date": max(r["due"], account["date"]), "label": r["name"], "amount": r["month_amount"]})
    events.sort(key=lambda e: (e["date"], e["amount"] > 0, e["label"]))
    running, lowest = account["balance"], {"date": account["date"], "balance": account["balance"]}
    for e in events:
        running += e["amount"]
        e["balance"] = running
        if running < lowest["balance"]:
            lowest = {"date": e["date"], "balance": running}
    return {"events": events, "lowest": lowest, "end": running}


def _month_start(index: int) -> date:
    return date.fromisoformat(f"{month_from_index(index)}-01")


def _neighbours(data: dict, today: date, inbound) -> dict[int, dict]:
    """The months around this one, planned as they will be: what leaves before and after pay day."""
    now = month_index(month_of(today))
    inbound = inbound or (lambda _when: [])
    return {i: summarise(data, _month_start(i), inbound(_month_start(i)), lookahead=False) for i in range(now - 1, now + 4) if i != now}


def _next_pay(neighbours: dict[int, dict], now: int) -> dict | None:
    """The next income that arrives after this month, and everything that leaves before it."""
    owed = []
    for index in range(now + 1, now + 4):
        view = neighbours[index]
        owed += [(amount, when) for _key, amount, _gone, when in _outgoing_keys(view)]
        arriving = [r["due"] for r in view["incomes"] if r["due_this_month"] and r.get("state") != "ended"]
        if arriving:
            return {"date": min(arriving), "owed": owed}
    return None


def pay_cycle(view: dict, neighbours: dict[int, dict], today: date) -> dict | None:
    """Money from one pay day to the next: what the income has to cover and what is left of it.

    Calendar months hide this: pay on the 25th is not free for the rest of the month, because
    it also has to cover the bills up to the next 25th.
    """
    now = month_index(view["month"])
    today_iso = today.isoformat()
    names = _labels(view)
    income, out = [], []
    for index in range(now - 1, now + 3):
        part = view if index == now else neighbours[index]
        label = _labels(part)
        for r in part["incomes"]:
            if r["due_this_month"] and r.get("state") != "ended":
                income.append((r["due"], r["month_amount"], r["name"], r["paid"] if index == now else r["due"] <= today_iso))
        for key, amount, gone, when in _outgoing_keys(part):
            out.append((when, amount, _event_name(label, key), gone if index == now else when <= today_iso))
    big = max((amount for _d, amount, _n, _p in income), default=0)
    main = sorted(when for when, amount, _n, _p in income if big and amount * 2 >= big)
    started = [d for d in main if d <= today_iso]
    if not started:
        return None
    start = started[-1]
    later = [d for d in main if d > today_iso]
    end = later[0] if later else None
    stop = end or _month_start(month_index(start[:7]) + 1).replace(day=min(int(start[8:]), 28)).isoformat()
    inside = lambda when: start <= when < stop  # noqa: E731
    paid_in = sum(a for d, a, _n, p in income if inside(d) and p)
    due_in = sum(a for d, a, _n, p in income if inside(d) and not p)
    items = [o for o in out if inside(o[0])]
    committed = sum(o[1] for o in items)
    spent = sum(o[1] for o in items if o[3])
    return {
        "start": start,
        "end": end,
        "income": paid_in + due_in,
        "income_to_come": due_in,
        "committed": committed,
        "paid": spent,
        "to_go": committed - spent,
        "left": paid_in + due_in - committed,
        "days_left": (date.fromisoformat(end) - today).days if end else None,
        "upcoming": [
            {"date": when, "name": name, "amount": amount}
            for when, amount, name, done in sorted(items, key=lambda o: (o[0], o[2])) if not done
        ],
    }


def summarise(data: dict, today: date, inbound: list[dict] | None = None, lookahead: bool = True, later=None) -> dict:
    """The month as it stands. With lookahead the pay day in the next month, and what leaves before it, count too.

    later(day) gives the money arriving from other budgets in a later month.
    """
    month = month_of(today)
    order = lambda r: (r["due"], r["name"])  # noqa: E731
    view = {
        "today": today.isoformat(),
        "month": month,
        "bills": sorted((r for i in data["bills"] for r in occurrences(i, today, data=data)), key=order),
        "incomes": sorted(
            [*(r for i in data["incomes"] for r in occurrences(i, today, True)), *inbound_rows(inbound or [], today)],
            key=order,
        ),
        "transfers": sorted((r for i in data.get("transfers", []) for r in occurrences(i, today, data=data)), key=order),
        "funded": funded_rows(inbound or [], today),
        "loans": sorted((loan_status(i, today) for i in data["loans"]), key=lambda r: (r["day"], r["name"])),
        "savings": [savings_status(i, today) for i in data["savings"]],
        "plans": [plan_status(i, today) for i in data["plans"]],
        "holdings": [
            {**investments.holding_status(i, data["prices"], today), "recurring": recurring_status(i, today)}
            for i in data["holdings"]
        ],
    }
    view["portfolio"] = investments.portfolio(view["holdings"], today)
    names = {p["id"]: p["name"] for p in data["pockets"]}
    for row in [*view["bills"], *view["loans"], *view["plans"]]:
        row["pocket_name"] = names.get(row["pocket"])
    to_budget = {i["id"]: i.get("to_budget", "") for i in data.get("transfers", [])}
    for row in view["transfers"]:
        row["to_budget"] = to_budget.get(row["id"], "")
    view["pockets"] = [pocket_status(p, pocket_payments(view), today) for p in data["pockets"]]
    view["region"] = region.current.as_dict()
    bills = [r for r in view["bills"] if r["due_this_month"]]
    incomes = [r for r in view["incomes"] if r["due_this_month"]]
    loans = [r for loan in view["loans"] for r in loan["rows"]]
    plan_rows = []
    for plan in view["plans"]:
        plan_rows += [{"month_amount": r["amount"], "paid": r["paid"]} for r in plan["monthly_rows"]]
        plan_rows += [p for p in plan["payments"] if p["due_this_month"]]
    loan_extras = [{"month_amount": e["amount"], "paid": e["done"]} for _, e in month_extras(view, "loans")]
    transfers = [r for r in view["transfers"] if r["due_this_month"]]
    funded = [r for r in view["funded"] if r["due_this_month"]]
    outgoing = bills + loans + plan_rows + loan_extras + transfers + funded
    totals = {
        "income": sum(r["month_amount"] for r in incomes),
        "bills": sum(r["month_amount"] for r in bills),
        "transfers_out": sum(r["month_amount"] for r in transfers),
        "transfers_in": sum(r["month_amount"] for r in incomes if r.get("transfer")),
        "loan_payments": sum(r["month_amount"] for r in loans + plan_rows + loan_extras),
        "savings_planned": sum(p["planned"] for p in view["savings"] + [p for p in view["plans"] if not p["save_from"]])
        + sum(r["month_amount"] for r in funded)
        + sum(e["amount"] for s in ("savings", "plans") for _, e in month_extras(view, s)),
        "paid": sum(r["month_amount"] for r in outgoing if r["paid"]),
        "to_pay": sum(r["month_amount"] for r in outgoing if not r["paid"]),
        "debt": sum(r["balance"] for r in view["loans"] if r.get("state") != "upcoming") + sum(p["owed"] for p in view["plans"]),
        "saved": sum(p["balance"] for p in view["savings"]) + sum(p["saved"] for p in view["plans"]),
    }
    totals["interest"] = sum(p["monthly_interest"] for p in view["savings"] + view["plans"])
    totals["investing"] = sum(r["amount"] for h in view["holdings"] if h["recurring"] for r in h["recurring"]["rows"])
    totals["leftover"] = (
        totals["income"] - totals["bills"] - totals["loan_payments"] - totals["savings_planned"] - totals["investing"]
        - totals["transfers_out"]
    )
    view["totals"] = totals

    neighbours = _neighbours(data, today, later) if lookahead else {}
    account = data.get("account")
    view["account"] = None
    if account:
        stale = account["date"][:7] != month
        accounted = set(account["accounted"])
        owed = [(amount, when) for key, amount, gone, when in _outgoing_keys(view) if not (gone and key in accounted)]
        due = sum(amount for amount, _ in owed)
        # Free money looks only as far as the next income (or the end of this month),
        # because pay arriving before a later payment is what covers that payment.
        following = sorted(max(r["due"], view["today"]) for r in view["incomes"] if not r["paid"] and r.get("state") != "ended")
        year, number = (int(part) for part in month.split("-"))
        month_end = date(year, number, calendar.monthrange(year, number)[1])
        horizon = (month_end + timedelta(days=1)).isoformat()
        until = following[0] if following and following[0] < horizon else None
        before = sum(amount for amount, when in owed if when < (until or horizon))
        if until is None and lookahead:
            # Pay in the next month still has to wait for what leaves between now and then.
            ahead = _next_pay(neighbours, month_index(month))
            if ahead:
                until = ahead["date"]
                before += sum(amount for amount, when in ahead["owed"] if when < until)
        incoming = sum(
            r["month_amount"]
            for r in incomes
            if not (r["paid"] and item_key("income", r["id"], r["period"], month) in accounted)
        )
        view["account"] = {
            "balance": account["balance"],
            "date": account["date"],
            "stale": stale,
            "still_to_leave": None if stale else due,
            "before_income": None if stale else before,
            "until": None if stale else until,
            "horizon": horizon,
            "free": None if stale else account["balance"] - before,
            "income_to_come": None if stale else incoming,
        }
        if not stale:
            view["account"].update(account_events(view, account, accounted, month))
    view["cycle"] = pay_cycle(view, neighbours, today) if lookahead else None
    view["account_meta"] = {"name": "", "sensor": "", **data.get("account_meta", {})}
    view["scenarios"] = list(data.get("scenarios", []))
    view["past"] = {key: value for key, value in data["months"].items() if key < month}
    view["allowances"] = [dict(item) for item in data["allowances"]]
    view["allocation"] = insights.allocation(view)
    view["income_plan"] = insights.income_plan(view)
    view["checks"] = insights.checks(view, view["past"])
    view["review"] = data.get("review")
    return view


# --- looking ahead -------------------------------------------------------------


def _planned(view: dict) -> None:
    """Nothing in a future month has been paid: show it all as still to come."""
    rows = [*view["bills"], *view["incomes"], *view["transfers"], *view["funded"]]
    for loan in view["loans"]:
        rows += loan["rows"]
    for plan in view["plans"]:
        rows += plan["monthly_rows"] + plan["payments"]
    for row in rows:
        row["paid"] = False
        row["manual"] = False
    totals = view["totals"]
    totals["to_pay"] += totals["paid"]
    totals["paid"] = 0


def forecast(data: dict, today: date, month: str, inbound=None) -> dict:
    """The budget as planned for a later month, from today's bills, loans and income.

    Loans and savings roll forward on their schedules; bills, income and
    transfers follow their own dates, including any start or end date. The
    balance is carried forward month by month from what the account will hold
    when this month ends.
    """
    now = month_index(month_of(today))
    target = month_index(_month(month))
    if not now < target <= now + MAX_AHEAD:
        raise ValueError("Choose a month after this one, up to three years ahead")
    inbound = inbound or (lambda _when: [])
    base = summarise(data, today, inbound(today), later=inbound)
    account = base["account"]
    carried = account["end"] if account and not account["stale"] and "end" in account else None
    start = carried
    for index in range(now + 1, target + 1):
        first = date.fromisoformat(f"{month_from_index(index)}-01")
        view = summarise(data, first, inbound(first), lookahead=False)
        start = carried
        if carried is not None:
            carried += view["totals"]["leftover"]
    view["forecast"] = {
        "start_balance": start,
        "end_balance": carried,
        "months_ahead": target - now,
    }
    _planned(view)
    view["today"] = today.isoformat()
    view["account"] = None
    return view


# --- month records ----------------------------------------------------------
#
# Past months are kept as they were, because later edits and deletions would
# otherwise rewrite them. The current month's record is refreshed on every
# change; once the month is over it is closed as of its last day.


def snapshot(data: dict, today: date) -> dict:
    view = summarise(data, today, lookahead=False)
    month = view["month"]
    payments = [("Bill", r["name"], r["due"], r["month_amount"], r["paid"]) for r in view["bills"] if r["due_this_month"]]
    for loan in view["loans"]:
        payments += [("Loan", loan["name"], r["due"], r["month_amount"], r["paid"]) for r in loan["rows"]]
    for plan in view["plans"]:
        payments += [("PCP", plan["name"], r["due"], r["amount"], r["paid"]) for r in plan["monthly_rows"]]
        payments += [("Plan", plan["name"], p["due"], p["amount"], p["paid"]) for p in plan["payments"] if p["due_this_month"]]
    for holding in view["holdings"]:
        if holding["recurring"]:
            payments += [("Investing", holding["name"], r["due"], r["amount"], r["done"]) for r in holding["recurring"]["rows"]]
    payments += [("Extra loan payment", o["name"], e["due"], e["amount"], e["done"]) for o, e in month_extras(view, "loans")]
    payments += [
        ("One-off saving" if e["amount"] > 0 else "Withdrawal", o["name"], e["due"], e["amount"], e["done"])
        for s in ("savings", "plans")
        for o, e in month_extras(view, s)
    ]
    income = [("Income", r["name"], r["due"], r["month_amount"], r["paid"]) for r in view["incomes"] if r["due_this_month"]]
    keys = ("kind", "name", "due", "amount", "paid")
    review = data.get("review")
    return {
        "as_of": view["today"],
        "final": False,
        "totals": view["totals"],
        "invested": view["portfolio"]["value"],
        "invested_cost": view["portfolio"]["cost"],
        "payments": [dict(zip(keys, row)) for row in sorted(payments, key=lambda r: r[2])],
        "income": [dict(zip(keys, row)) for row in income],
        "balances": (
            [{"kind": "Loan owed", "name": r["name"], "amount": r["balance"]} for r in view["loans"]]
            + [{"kind": "Plan owed", "name": r["name"], "amount": r["owed"]} for r in view["plans"]]
            + [{"kind": "Saved for plan", "name": r["name"], "amount": r["saved"]} for r in view["plans"]]
            + [{"kind": "Savings", "name": r["name"], "amount": r["balance"]} for r in view["savings"]]
            + [{"kind": "Investment", "name": r["name"], "amount": r["value"]} for r in view["holdings"] if r["value"] is not None]
        ),
        "review": review if review and review["created"][:7] == month else None,
    }


def close_months(data: dict, today: date) -> None:
    """Close finished months. Call before changing anything."""
    months = data["months"]
    if not months:
        return
    for index in range(month_index(min(months)), month_index(month_of(today))):
        month = month_from_index(index)
        if not months.get(month, {}).get("final"):
            year, number = (int(part) for part in month.split("-"))
            last = date(year, number, calendar.monthrange(year, number)[1])
            months[month] = {**snapshot(data, last), "final": True}


def record_month(data: dict, today: date) -> None:
    close_months(data, today)
    buy_due(data, today)
    data["months"][month_of(today)] = snapshot(data, today)
    for month in sorted(data["months"])[:-120]:
        del data["months"][month]


# --- changes ---------------------------------------------------------------


def _name(value) -> str:
    text = str(value or "").strip()
    if not text or len(text) > 80:
        raise ValueError("Name must be 1-80 characters")
    return text


def _cents(value, label: str, negative: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be a whole number of cents")
    if abs(value) > MAX_CENTS or (value < 0 and not negative):
        raise ValueError(f"{label} is out of range")
    return value


def _day(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 31:
        raise ValueError("Day must be between 1 and 31")
    return value


def _month(value) -> str:
    try:
        date.fromisoformat(f"{value}-01")
    except ValueError as err:
        raise ValueError("Month must look like YYYY-MM") from err
    return str(value)


def _stamp(value, label: str) -> str:
    """An optional calendar date (YYYY-MM-DD), or an empty string."""
    if value in (None, ""):
        return ""
    try:
        return date.fromisoformat(str(value)).isoformat()
    except ValueError as err:
        raise ValueError(f"{label} must be a date") from err


def _span(item: dict) -> dict:
    """Optional start and end dates: a bill or loan that begins later, or stops."""
    starts, ends = _stamp(item.get("starts"), "Start date"), _stamp(item.get("ends"), "End date")
    if starts and ends and ends < starts:
        raise ValueError("The end date cannot be before the start date")
    return {key: value for key, value in (("starts", starts), ("ends", ends)) if value}


def _find(data: dict, kind: str, item_id: str) -> dict:
    if kind not in LISTS:
        raise ValueError("Unknown item type")
    for item in data[LISTS[kind]]:
        if item["id"] == item_id:
            return item
    raise ValueError("Item not found")


def _build_scheduled(item: dict, old: dict | None, today: date) -> dict:
    every = item.get("every", 1)
    if every not in FREQUENCIES:
        raise ValueError("Unsupported frequency")
    anchor = _month(item.get("anchor") or month_of(today))
    linked = {}
    if item.get("source") == "energy":
        linked = {"source": "energy", "extra": _cents(item.get("extra", 0), "Standing charges"), "export": bool(item.get("export", True))}
    return {
        **linked,
        "name": _name(item.get("name")),
        "amount": _cents(item.get("amount"), "Amount"),
        "day": _day(item.get("day")),
        "every": every,
        "anchor": anchor,
        "overrides": old.get("overrides", {}) if old else {},
        **_span(item),
    }


CARD_MODES = ("carry", "full")


def _card_settings(item: dict) -> dict:
    """Credit card fields of a loan: nothing for a plain loan."""
    if not item.get("card"):
        return {}
    mode = item.get("mode", "carry")
    if mode not in CARD_MODES:
        raise ValueError("A card is either paid in full or paid off with a fixed amount")
    limit = item.get("limit")
    limit = 0 if limit in (None, "") else _cents(limit, "Credit limit")
    return {"card": True, "mode": mode, "limit": limit}


def _build_loan(item: dict, old: dict | None, today: date) -> dict:
    """Saving a loan always re-bases it on the balance entered now."""
    rate = item.get("rate")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 100:
        raise ValueError("Interest rate must be between 0 and 100")
    day = _day(item.get("day"))
    balance = _cents(item.get("balance"), "Balance")
    card = _card_settings(item)
    # A card paid in full settles whatever the statement says; otherwise it is a fixed payment.
    payment = balance if card.get("mode") == "full" else _cents(item.get("payment"), "Monthly payment")
    now = month_index(month_of(today))
    exact = bool(card)
    this = payment_period(day, today, exact)
    taken = item.get("taken")
    result = {
        "name": _name(item.get("name")),
        "balance": balance,
        "rate": float(rate),
        **card,
        "payment": payment,
        "day": day,
        "entered_on": today.isoformat(),
        "overrides": {},
        **_span(item),
    }
    if taken is None:
        counted = max(i for i in (now - 2, now - 1, now) if pay_date(month_from_index(i), day, exact=exact) <= today)
    elif taken:
        counted = this
    else:
        counted = this - 1
        if pay_date(month_from_index(this), day, exact=exact) <= today:
            result["overrides"] = {month_from_index(this): {"paid": False}}
    # The balance entered now already includes one-offs dated up to today.
    if old:
        result["extras"] = [{**e, "applied": e.get("applied") or extra_day(e) <= today} for e in old.get("extras", [])]
    result["counted_through"] = month_from_index(counted)
    if month_of(pay_date(month_from_index(counted), day, exact=exact)) == month_of(today):
        rows = loan_status(old, today)["rows"] if old else []
        previous = [r["month_amount"] for r in rows if r["period"] == month_from_index(counted)]
        result["counted_payment"] = previous[0] if previous else payment
    return result


def _build_savings(item: dict, old: dict | None, today: date) -> dict:
    if old:
        old = copy.deepcopy(old)
        roll_savings(old, today)
    target_date = item.get("target_date") or ""
    if target_date:
        try:
            date.fromisoformat(target_date)
        except ValueError as err:
            raise ValueError("Target date must look like YYYY-MM-DD") from err
    return {
        "name": _name(item.get("name")),
        "balance": _cents(item.get("balance"), "Balance"),
        "target": _cents(item.get("target", 0), "Target"),
        "target_date": target_date,
        "monthly": _cents(item.get("monthly", 0), "Monthly amount"),
        "done": old.get("done", {}) if old else {},
        "extras": old.get("extras", []) if old else [],
        **_interest_fields(item, old, "balance", today),
        **_transfer_fields(item, old, today),
    }


def _build_plan(item: dict, old: dict | None, today: date) -> dict:
    """Saving a plan takes the entered pot as already net of anything paid."""
    if old:
        old = copy.deepcopy(old)
        settle(old, today)
    kind = item.get("type")
    if kind not in PLAN_TYPES:
        raise ValueError("Unknown plan type")
    month = month_of(today)
    monthly, day, last_month, overrides = 0, 1, month, {}
    if kind == "pcp":
        monthly = _cents(item.get("monthly"), "Monthly payment")
        day = _day(item.get("day"))
        last_month = _month(item.get("last_month"))
        overrides = copy.deepcopy(old.get("overrides", {})) if old else {}
        current = overrides.setdefault(month_from_index(payment_period(day, today)), {})
        if item.get("taken") is None:
            current.pop("paid", None)
        else:
            current["paid"] = bool(item["taken"])
    entries = item.get("payments")
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_PAYMENTS:
        raise ValueError(f"Enter between 1 and {MAX_PAYMENTS} dated payments")
    previous = {p["id"]: p for p in old["payments"]} if old else {}
    payments = []
    for entry in entries:
        try:
            when = date.fromisoformat(entry.get("date") or "")
        except ValueError as err:
            raise ValueError("Every payment needs a date") from err
        before = previous.pop(entry.get("id"), None)
        paid = None if entry.get("paid") is None else bool(entry["paid"])
        payment = {
            "id": before["id"] if before else uuid.uuid4().hex,
            "amount": _cents(entry.get("amount"), "Payment amount"),
            "date": when.isoformat(),
            "paid": paid,
        }
        if before and "paid_month" in before:
            payment["paid_month"] = before["paid_month"]
        elif paid and month_of(workdays.next_working(when)) > month:
            payment["paid_month"] = month
        payment.update(settled=payment_paid(payment, today), from_pot=0)
        payments.append(payment)
    return {
        "name": _name(item.get("name")),
        "type": kind,
        "monthly": monthly,
        "day": day,
        "last_month": last_month,
        "overrides": overrides,
        "payments": payments,
        "saved": _cents(item.get("saved", 0), "Saved"),
        "save_from": str(item.get("save_from") or "").strip(),
        "done": old.get("done", {}) if old else {},
        "extras": old.get("extras", []) if old else [],
        **_interest_fields(item, old, "saved", today),
        **_transfer_fields(item, old, today),
    }


def _number(value, label: str, minimum: float = 0) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= 1e9:
        raise ValueError(f"{label} is out of range")
    return float(value)


def set_position(data: dict, holding: dict, item: dict, today: date) -> None:
    """Apply "this is what I hold now": a share count and optionally today's price."""
    price = _number(item.get("price"), "Price")
    if price and holding["symbol"] and holding["manual_price"] is None:
        # A starting point; the next successful lookup replaces it.
        data["prices"][holding["symbol"]] = {"eur": price, "base": region.current.currency, "at": f"{today.isoformat()}T00:00", "typed": True}
    target = _number(item.get("shares"), "Number of shares")
    if target is None:
        return
    lots = holding["lots"]
    difference = target - sum(lot["units"] for lot in lots)
    if abs(difference) < 1e-9:
        return
    paid = None if item.get("paid") is None else _cents(item["paid"], "Amount paid")
    estimated = [lot for lot in lots if lot.get("estimated")]
    guessed = sum(lot["units"] for lot in estimated)
    if estimated and paid is None and 0.8 <= (guessed + difference) / guessed <= 1.2:
        # A small difference means the automatic purchases guessed the units slightly wrong.
        factor = (guessed + difference) / guessed
        for lot in estimated:
            lot["units"] = round(lot["units"] * factor, 6)
            del lot["estimated"]
    elif difference > 0:
        price = price or unit_price(holding, data["prices"])
        if paid is None and not price:
            raise ValueError("Enter the current price, or what you paid")
        try:
            bought = date.fromisoformat(item["bought"]) if item.get("bought") else today
        except ValueError as err:
            raise ValueError("Date bought must look like YYYY-MM-DD") from err
        if bought > today:
            raise ValueError("Purchase date is in the future")
        lot = {"date": bought.isoformat(), "units": round(difference, 6),
               "cost": paid if paid is not None else round(difference * price * 100)}
        if paid is None or not item.get("bought"):
            lot["assumed"] = True
        lots.append(lot)
    else:
        selling = -difference  # oldest shares leave first
        for lot in sorted(lots, key=lambda x: x["date"]):
            taken = min(lot["units"], selling)
            lot["cost"] = round(lot["cost"] * (lot["units"] - taken) / lot["units"])
            lot["units"] = round(lot["units"] - taken, 6)
            selling -= taken
            if selling <= 1e-9:
                break
        holding["lots"] = [lot for lot in lots if lot["units"] > 1e-9]


def _build_holding(item: dict, old: dict | None, today: date) -> dict:
    kind = item.get("kind")
    if kind not in investments.KINDS:
        raise ValueError("Unknown investment type")
    manual = item.get("manual_price")
    price = item.get("price")
    if price is not None and (item.get("pin") or not str(item.get("symbol") or "").strip()):
        manual = price
    if manual is not None:
        if isinstance(manual, bool) or not isinstance(manual, (int, float)) or not 0 <= manual <= 1e9:
            raise ValueError("Price is out of range")
        manual = float(manual)
    symbol = str(item.get("symbol") or "").strip().upper()
    if symbol and not SYMBOL.fullmatch(symbol):
        raise ValueError("Ticker may only use letters, digits and . - = ^")
    if not symbol and manual is None:
        raise ValueError("Enter a ticker, or a price yourself")
    recurring = None
    wanted = item.get("recurring")
    if wanted:
        amount, day = _cents(wanted.get("amount"), "Monthly amount"), _day(wanted.get("day"))
        if not amount:
            raise ValueError("Monthly amount must be more than zero")
        before = (old or {}).get("recurring")
        if before:
            through, first = before["through"], before["first"]
        else:
            now = month_index(month_of(today))
            done = max(i for i in (now - 2, now - 1, now) if pay_date(month_from_index(i), day) <= today)
            through, first = month_from_index(done), month_from_index(done + 1)
        recurring = {"amount": amount, "day": day, "through": through, "first": first}
    entries = item.get("lots") or []
    if not isinstance(entries, list) or len(entries) > MAX_LOTS or not (entries or recurring or item.get("shares") is not None):
        raise ValueError("Enter your number of shares, a purchase or a monthly amount")
    lots = []
    for entry in entries:
        try:
            bought = date.fromisoformat(entry.get("date") or "")
        except ValueError as err:
            raise ValueError("Every purchase needs a date") from err
        if bought > today:
            raise ValueError("Purchase date is in the future")
        units = entry.get("units")
        if isinstance(units, bool) or not isinstance(units, (int, float)) or not 0 < units <= 1e9:
            raise ValueError("Units must be more than zero")
        lot = {"date": bought.isoformat(), "units": float(units), "cost": _cents(entry.get("cost"), "Cost")}
        for flag in ("estimated", "assumed"):
            if entry.get(flag):
                lot[flag] = True
        lots.append(lot)
    return {
        "name": _name(item.get("name")), "symbol": symbol, "kind": kind, "manual_price": manual,
        "lots": lots, "recurring": recurring,
    }


def _build_pocket(item: dict, old: dict | None, today: date) -> dict:
    """A pocket's balance is as of the day it was entered; an unchanged balance keeps its date."""
    balance = item.get("balance")
    if balance is not None:
        balance = _cents(balance, "Balance")
    topup = _cents(item.get("topup") or 0, "Monthly top-up")
    when = None
    if balance is not None:
        keep = old and old.get("balance") == balance and old.get("balance_date")
        when = old["balance_date"] if keep else today.isoformat()
    return {
        "name": _name(item.get("name")), "balance": balance, "balance_date": when,
        "topup": topup, "topup_day": _day(item.get("topup_day")) if topup else 0,
    }


def _build_transfer(item: dict, old: dict | None, today: date) -> dict:
    """Money sent on a schedule to another budget (for example from a personal account to the joint one)."""
    target = str(item.get("to_budget") or "").strip()
    if not target or len(target) > 40:
        raise ValueError("Choose the budget it goes to")
    return {**_build_scheduled(item, old, today), "to_budget": target}


def _build_allowance(item: dict, old: dict | None, today: date) -> dict:
    """A monthly estimate for everyday spending that is not tracked item by item."""
    return {"name": _name(item.get("name")), "amount": _cents(item.get("amount"), "Amount")}


BUILDERS = {
    "bill": _build_scheduled,
    "income": _build_scheduled,
    "loan": _build_loan,
    "savings": _build_savings,
    "plan": _build_plan,
    "holding": _build_holding,
    "allowance": _build_allowance,
    "pocket": _build_pocket,
    "transfer": _build_transfer,
}


def goal_plan(data: dict, args: dict, today: date) -> dict:
    """How a savings goal fits: either the monthly amount to reach it by a month, or the month reached by a monthly amount."""
    target = _cents(args.get("target"), "Target")
    saved = _cents(args.get("saved") or 0, "Already saved")
    if not target:
        raise ValueError("Target must be more than zero")
    needed = max(target - saved, 0)
    month = month_of(today)
    clean = {"target": target, "saved": saved}
    if args.get("monthly") not in (None, ""):
        monthly = _cents(args["monthly"], "Monthly amount")
        if not monthly and needed:
            raise ValueError("Monthly amount must be more than zero")
        months = -(-needed // monthly) if needed else 0
        if months > 600:
            raise ValueError("That would take more than 50 years")
        clean["monthly"] = monthly
    else:
        by = _month(args.get("by"))
        months = month_index(by) - month_index(month) + 1  # contributions from this month to "by" inclusive
        if months < 1:
            raise ValueError("Choose a month in the future")
        monthly = -(-needed // months) if needed else 0
        clean["by"] = by
    reach = month_from_index(month_index(month) + max(months - 1, 0))
    view = summarise(data, today)
    account = view["account"]
    free = account["free"] if account and account["free"] is not None else None
    return {
        "args": clean, "needed": needed, "monthly": monthly, "months": months, "reach": reach,
        "free_now": free,
        "free_after": None if free is None else free - monthly,
        "leftover": view["totals"]["leftover"],
        "leftover_after": view["totals"]["leftover"] - monthly,
        "affordable": view["totals"]["leftover"] - monthly >= 0 and (free is None or free - monthly >= 0),
    }


def take_item(data: dict, kind: str, item_id: str) -> tuple[dict, dict]:
    """Remove one item, returning the new data and the item (to be put in another budget)."""
    if kind not in MOVABLE:
        raise ValueError("This kind of item cannot be moved")
    data = copy.deepcopy(data)
    item = _find(data, kind, item_id)
    data[LISTS[kind]].remove(item)
    return data, item


def put_item(data: dict, kind: str, item: dict, today: date) -> dict:
    """Add an item that came from another budget. Its pocket belongs to the old budget, so it is cleared."""
    if kind not in MOVABLE:
        raise ValueError("This kind of item cannot be moved")
    data = copy.deepcopy(data)
    new = {**copy.deepcopy(item), "id": uuid.uuid4().hex}
    if "pocket" in new:
        new["pocket"] = None
    data[LISTS[kind]].append(new)
    record_month(data, today)
    return data


def _period(args: dict, today: date, ahead: int = 1) -> str:
    """Scheduled month being changed: this one or a neighbour (further ahead for planned amounts)."""
    period = _month(args.get("period") or month_of(today))
    gap = month_index(period) - month_index(month_of(today))
    if gap < -1 or gap > ahead:
        raise ValueError("Only payments around this month can be changed" if ahead == 1 else "That month is too far away")
    return period


def _unaccount(data: dict, key: str) -> None:
    if data.get("account") and key in data["account"]["accounted"]:
        data["account"]["accounted"].remove(key)


def apply(data: dict, action: str, args: dict, today: date) -> dict:
    """Return a new data dict with one change applied; raise ValueError if invalid."""
    data = copy.deepcopy(data)
    close_months(data, today)
    kind = args.get("kind")
    month = month_of(today)

    if action == "save":
        if kind not in LISTS:
            raise ValueError("Unknown item type")
        item = args.get("item") or {}
        old = _find(data, kind, item["id"]) if item.get("id") else None
        new = {"id": old["id"] if old else uuid.uuid4().hex, **BUILDERS[kind](item, old, today)}
        if kind == "holding":
            set_position(data, new, item, today)
        if kind in ("bill", "loan", "plan"):
            pocket = item.get("pocket") or None
            if pocket and not any(p["id"] == pocket for p in data["pockets"]):
                raise ValueError("Unknown pocket")
            if kind == "plan" and new.get("type") != "pcp":
                pocket = None  # only a monthly PCP payment can come from a pocket
            new["pocket"] = pocket
        if kind == "pocket" and not old and len(data["pockets"]) >= MAX_POCKETS:
            raise ValueError("Too many pockets")
        rows = data[LISTS[kind]]
        if old:
            rows[rows.index(old)] = new
        else:
            rows.append(new)

    elif action == "delete":
        item = _find(data, kind, args.get("id"))
        data[LISTS[kind]].remove(item)
        if kind == "pocket":
            for owner in (*data["bills"], *data["loans"], *data["plans"]):
                if owner.get("pocket") == item["id"]:
                    owner["pocket"] = None

    elif action == "set_paid":
        # paid: True / False, or None to go back to following the date
        if kind not in ("bill", "income", "loan", "plan", "transfer"):
            raise ValueError("Unknown item type")
        item = _find(data, kind, args.get("id"))
        period = _period(args, today)
        if kind == "loan" and month_index(item["counted_through"]) >= month_index(period):
            raise ValueError("This payment is already in the balance you entered. Edit the loan to change it.")
        override = item.setdefault("overrides", {}).setdefault(period, {})
        if args.get("paid") is None:
            override.pop("paid", None)
        else:
            override["paid"] = bool(args["paid"])
        if args.get("paid") is False:
            _unaccount(data, item_key(kind, item["id"], period, month))

    elif action == "set_month_amount":
        if kind not in ("bill", "income", "transfer"):
            raise ValueError("Unknown item type")
        item = _find(data, kind, args.get("id"))
        override = item.setdefault("overrides", {}).setdefault(_period(args, today, MAX_AHEAD), {})
        if args.get("amount") is None:
            override.pop("amount", None)
        else:
            override["amount"] = _cents(args["amount"], "Amount")

    elif action == "savings_done":
        pot = _find(data, "savings", args.get("id"))
        roll_savings(pot, today)
        done = pot.setdefault("done", {})
        if args.get("done") and month not in done:
            amount = savings_status(pot, today)["planned"]
            pot["balance"] += amount
            done[month] = amount
        elif not args.get("done") and month in done:
            pot["balance"] = max(pot["balance"] - done.pop(month), 0)
            _unaccount(data, f"savings:{pot['id']}")

    elif action == "savings_move":
        pot = _find(data, "savings", args.get("id"))
        roll_savings(pot, today)
        balance = pot["balance"] + _cents(args.get("amount"), "Amount", negative=True)
        pot["balance"] = _cents(balance, "Resulting balance")

    elif action in ("add_extra", "delete_extra"):
        if kind not in ("loan", "savings", "plan"):
            raise ValueError("Unknown item type")
        item = _find(data, kind, args.get("id"))
        key = {"savings": "balance", "plan": "saved"}.get(kind)
        if kind == "savings":
            roll_savings(item, today)
        elif kind == "plan":
            settle(item, today)
        extras = item.setdefault("extras", [])
        if action == "delete_extra":
            found = [e for e in extras if e["id"] == args.get("extra")]
            if not found:
                raise ValueError("Payment not found")
            extras.remove(found[0])
            if key and found[0].get("applied"):
                item[key] = max(item[key] - found[0].get("moved", 0), 0)
            _unaccount(data, f"extra:{found[0]['id']}")
        else:
            amount = _cents(args.get("amount"), "Amount", negative=kind != "loan")
            if not amount:
                raise ValueError("Amount must not be zero")
            try:
                when = date.fromisoformat(args.get("date") or today.isoformat())
            except ValueError as err:
                raise ValueError("Date must look like YYYY-MM-DD") from err
            if not -400 <= (when - today).days <= 1830:
                raise ValueError("Date is too far from today")
            if len(extras) >= MAX_EXTRAS:
                raise ValueError("Too many one-off payments; delete some old ones")
            extra = {"id": uuid.uuid4().hex, "date": when.isoformat(), "amount": amount,
                     "budget": bool(args.get("budget", True)), "applied": False}
            if key and amount < 0 and extra_day(extra) <= today and item[key] + amount < 0:
                raise ValueError("That is more than is in this pot")
            extras.append(extra)
            if kind == "savings":
                roll_savings(item, today)
            elif kind == "plan":
                settle(item, today)

    elif action == "set_payment":
        # A dated payment inside a plan; None goes back to following the date.
        plan = _find(data, "plan", args.get("id"))
        found = [p for p in plan["payments"] if p["id"] == args.get("payment")]
        if not found:
            raise ValueError("Payment not found")
        payment = found[0]
        settle(plan, today)
        paid = None if args.get("paid") is None else bool(args["paid"])
        payment["paid"] = paid
        payment.pop("paid_month", None)
        if paid and payment["date"][:7] != month:
            payment["paid_month"] = month
        settle(plan, today)
        if not payment_paid(payment, today):
            _unaccount(data, f"due:{payment['id']}")

    elif action == "plan_aside":
        # amount: what was put aside this month, or None to undo it
        plan = _find(data, "plan", args.get("id"))
        settle(plan, today)
        done = plan.setdefault("done", {})
        if args.get("amount") is None:
            if month in done:
                plan["saved"] = max(plan["saved"] - done.pop(month), 0)
                _unaccount(data, f"aside:{plan['id']}")
        else:
            if month in done:
                raise ValueError("Already put aside this month; undo it first")
            amount = _cents(args["amount"], "Amount")
            plan["saved"] += amount
            done[month] = amount

    elif action == "pocket_balance":
        pocket = _find(data, "pocket", args.get("id"))
        pocket["balance"] = _cents(args.get("balance"), "Balance")
        pocket["balance_date"] = today.isoformat()

    elif action == "inbound_label":
        key = str(args.get("key") or "")
        if not INBOUND_KEY.fullmatch(key):
            raise ValueError("Unknown transfer")
        label = str(args.get("label") or "").strip()
        if len(label) > 40:
            raise ValueError("Name must be 1 to 40 characters")
        if label:
            data["inbound_labels"][key] = label
        else:
            data["inbound_labels"].pop(key, None)

    elif action == "account_meta":
        sensor = str(args.get("sensor") or "").strip()
        if sensor and not SENSOR.fullmatch(sensor):
            raise ValueError("Choose a sensor, for example sensor.my_balance")
        data["account_meta"] = {"name": _name(args.get("name") or "Current account"), "sensor": sensor}

    elif action == "scenario_save":
        goal = goal_plan(data, args.get("args") or {}, today)  # validates the inputs
        if len(data["scenarios"]) >= MAX_SCENARIOS:
            raise ValueError("Too many saved scenarios; delete some")
        data["scenarios"].append({
            "id": uuid.uuid4().hex, "name": _name(args.get("name")), "created": today.isoformat(),
            "args": goal["args"],
        })

    elif action == "scenario_delete":
        found = [s for s in data["scenarios"] if s["id"] == args.get("id")]
        if not found:
            raise ValueError("Scenario not found")
        data["scenarios"].remove(found[0])

    elif action == "set_account":
        if args.get("balance") is None:
            data["account"] = None
        else:
            balance = _cents(args["balance"], "Balance", negative=True)
            view = summarise(data, today, lookahead=False)
            accounted = [key for key, _, gone, _when in _outgoing_keys(view) if gone]
            accounted += [
                item_key("income", r["id"], r["period"], month)
                for r in view["incomes"]
                if r["due_this_month"] and r["paid"]
            ]
            data["account"] = {"balance": balance, "date": today.isoformat(), "accounted": accounted}

    else:
        raise ValueError("Unknown action")

    record_month(data, today)
    return data

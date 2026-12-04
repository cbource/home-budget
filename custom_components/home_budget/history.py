"""Find what the budget may be missing in imported transactions. Pure Python.

Nothing here changes the budget. Each finding proposes a prefilled form that
the owner checks and saves, or dismisses.
"""

from __future__ import annotations

import hashlib
import re
import statistics
import uuid
from datetime import date

try:
    from . import region
except ImportError:  # tests import the modules directly
    import region

ACCOUNTS = ("current", "savings", "loan")
MAX_IMPORTS = 60
MAX_STORED = 60_000

STOP = set("to from payment transfer the of for and ltd limited dac plc inc gmbh llc corp co sa srl bv ag nv direct debit card ref reference pocket eur gbp usd".split())
CATEGORIES = {
    "Groceries": r"tesco|aldi|lidl|dunnes|supervalu|marks & spencer|sainsbury|asda|morrisons|waitrose|rewe|edeka|carrefour|leclerc|mercadona|albert heijn|walmart|kroger|costco|whole foods|trader joe|超市|盒马|スーパー|イオン|セブン|ローソン|ファミリー",
    "Eating out and takeaway": r"mcdonald|burger|kfc|starbucks|costa|just ?eat|deliveroo|uber ?eats|doordash|grubhub|restaurant|cafe|coffee|pizza|takeaway|美团|饿了么|餐|マクドナルド|飲食",
    "Fuel and transport": r"circle k|applegreen|shell|esso|maxol|texaco|chevron|exxon|aral|petrol|fuel|uber|bolt|taxi|leap card|transport|rail|toll|parking|滴滴|加油|地铁|鉄道|ガソリン",
    "Shopping": r"amazon|aliexpress|ebay|temu|shein|argos|ikea|pepco|penneys|primark|zara|h&m|target|electrical|currys|淘宝|天猫|京东|拼多多|楽天|ヨドバシ",
    "Pets": r"vet|veterinary|doggie|doggy|paws|pet ",
    "Health": r"pharmacy|chemist|boots|dental|doctor|clinic|药|病院|薬",
}


def empty() -> dict:
    return {"imports": [], "dismissed": []}


def add_import(store: dict, name: str, account: str, filename: str, rows: list[dict], today: date) -> tuple[dict, int]:
    """Keep new transactions; ones already imported for the same account name are skipped."""
    if account not in ACCOUNTS:
        raise ValueError("Unknown account type")
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the account a name")
    if len(store["imports"]) >= MAX_IMPORTS:
        raise ValueError("Too many imports; delete some first")

    def key(row):
        return (row["date"], row["amount"], row["text"], row["balance"], row["section"])

    seen: dict = {}
    for old in store["imports"]:
        if old["name"].lower() == name.lower():
            for row in old["rows"]:
                seen[key(row)] = seen.get(key(row), 0) + 1
    fresh = []
    for row in rows:
        if seen.get(key(row)):
            seen[key(row)] -= 1
        else:
            fresh.append(row)
    if not fresh:
        raise ValueError("Every line in this file was imported before")
    if sum(len(i["rows"]) for i in store["imports"]) + len(fresh) > MAX_STORED:
        raise ValueError("History is full; delete older imports first")
    entry = {"id": uuid.uuid4().hex, "name": name, "account": account, "file": filename[:120],
             "added": today.isoformat(), "rows": fresh}
    return {**store, "imports": [*store["imports"], entry]}, len(rows) - len(fresh)


def listing(store: dict) -> list[dict]:
    out = []
    for item in store["imports"]:
        days = [r["date"] for r in item["rows"]]
        out.append({**{k: item[k] for k in ("id", "name", "account", "file", "added")},
                    "count": len(days), "first": min(days), "last": max(days)})
    return out


# --- grouping ----------------------------------------------------------------


def words(text: str) -> list[str]:
    cleaned = re.sub(r"\d+|[^\w\s&]|_", " ", text.lower())
    return [w for w in cleaned.split() if (len(w) > 1 or not w.isascii()) and w not in STOP]


def payee(text: str) -> str:
    return " ".join(words(text)[:3])


def _all_rows(store: dict, account: str) -> list[dict]:
    return [{**row, "source": item["name"]} for item in store["imports"] if item["account"] == account for row in item["rows"]]


def mark_internal(rows: list[dict]) -> None:
    """Pair equal and opposite movements between the owner's own accounts or pockets."""
    incoming: dict[int, list[dict]] = {}
    for row in rows:
        if row["amount"] > 0:
            incoming.setdefault(row["amount"], []).append(row)
    for row in rows:
        if row["amount"] >= 0:
            continue
        for other in incoming.get(-row["amount"], []):
            apart = abs((date.fromisoformat(other["date"]) - date.fromisoformat(row["date"])).days)
            elsewhere = (other["source"], other["section"]) != (row["source"], row["section"])
            if not other.get("internal") and elsewhere and apart <= 3:
                row["internal"] = other["internal"] = True
                break
    for row in rows:
        if re.search(r"\b(to|from) pocket\b|^to [a-z]{3}\b|^from [a-z]{3}\b|umbuchung|own account", row["text"], re.I):
            row["internal"] = True


PERIODS = ((7, 5, 9, "weekly"), (30, 25, 36, 1), (61, 52, 70, 2), (91, 80, 102, 3), (182, 165, 200, 6), (365, 340, 390, 12))


EVERYDAY_ONLY = ("Groceries", "Eating out and takeaway", "Fuel and transport")


def category_of(row: dict) -> str:
    text = f"{row['text']} {row['detail']}".lower()
    return next((name for name, pattern in CATEGORIES.items() if re.search(pattern, text)), "Other spending")


def _clusters(rows: list[dict]) -> list[list[dict]]:
    """Split one payee into separate regular amounts (two phone plans, say)."""
    by_month: dict[str, int] = {}
    for row in rows:
        by_month[row["date"][:7]] = by_month.get(row["date"][:7], 0) + 1
    if not by_month or statistics.median(by_month.values()) <= 1:
        return [rows]
    groups: list[list[dict]] = []
    for row in sorted(rows, key=lambda r: abs(r["amount"])):
        if groups and abs(row["amount"]) <= abs(groups[-1][-1]["amount"]) * 1.12:
            groups[-1].append(row)
        else:
            groups.append([row])
    # Frequent payments of every size are shopping or weekly spending: keep them together.
    return groups if len(groups) <= 3 else [rows]


def recurring(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        if not row.get("internal") and payee(row["text"]):
            groups.setdefault((payee(row["text"]), row["amount"] > 0), []).append(row)
    found = []
    for (name, incoming), members in groups.items():
        # Food shops, restaurants and fuel repeat often but are not bills.
        if not incoming and category_of(members[-1]) in EVERYDAY_ONLY:
            continue
        for cluster in _clusters(members):
            cluster = sorted(cluster, key=lambda r: r["date"])
            days = sorted({r["date"] for r in cluster})
            if len(days) < 2:
                continue
            gaps = [(date.fromisoformat(b) - date.fromisoformat(a)).days for a, b in zip(days, days[1:])]
            middle = statistics.median(gaps)
            match = next((p for p in PERIODS if p[1] <= middle <= p[2]), None)
            if not match:
                continue
            length, low, high, every = match
            regular = sum(any(abs(g - length * k) <= (high - low) / 2 + 2 for k in (1, 2, 3)) for g in gaps)
            if regular < len(gaps) * 0.6 or (every == "weekly" and len(days) < 3):
                continue
            amounts = [abs(r["amount"]) for r in cluster]
            recent = amounts[-6:]
            typical = int(statistics.median(recent))
            steady = max(recent) <= typical * 1.15 and min(recent) >= typical * 0.85
            if not steady and (every == "weekly" or max(recent) > typical * 2.5 or len(days) < 3):
                continue
            monthly = round(typical * 52 / 12) if every == "weekly" else typical
            found.append({
                "key": f"{'in' if incoming else 'out'}:{name}:{every}:{round(typical / 500)}",
                "name": cluster[-1]["text"][:60], "incoming": incoming, "amount": monthly, "each": typical,
                "every": 1 if every == "weekly" else every, "weekly": every == "weekly", "steady": steady,
                "day": int(statistics.median(date.fromisoformat(d).day for d in days[-6:])),
                "last": days[-1], "seen": len(days), "rows": cluster,
            })
    return found


def likely_regular(rows: list[dict], months: int, taken: set[int]) -> list[dict]:
    """With under two months of data nothing can repeat: list bank payments that look like bills."""
    if months >= 2:
        return []
    out = []
    for row in rows:
        looks = re.search(r"reference|direct debit|standing order|lastschrift|dauerauftrag|振替|引落", row["text"] + " " + row["detail"], re.I)
        # A single transfer to someone is usually a one-off, not a bill.
        adhoc = re.match(r"transfer to |überweisung an ", row["text"], re.I)
        if row["amount"] < 0 and looks and not adhoc and not row.get("internal") and id(row) not in taken:
            out.append({
                "key": f"once:{payee(row['text'])}:{round(-row['amount'] / 500)}", "name": row["text"][:60], "incoming": False,
                "amount": -row["amount"], "each": -row["amount"], "every": 1, "weekly": False, "steady": True,
                "day": date.fromisoformat(row["date"]).day, "last": row["date"], "seen": 1, "rows": [row],
            })
    return out


# --- comparing with the budget -----------------------------------------------


def _budget_entries(data: dict) -> list[dict]:
    out = [{"kind": "bill", "id": b["id"], "name": b["name"], "amount": b["amount"], "day": b["day"], "every": b["every"], "item": b} for b in data["bills"]]
    out += [{"kind": "loan", "id": x["id"], "name": x["name"], "amount": x["payment"], "day": x["day"], "every": 1, "item": x} for x in data["loans"]]
    out += [{"kind": "plan", "id": p["id"], "name": p["name"], "amount": p["monthly"], "day": p["day"], "every": 1, "item": p} for p in data["plans"] if p["monthly"]]
    out += [{"kind": "holding", "id": h["id"], "name": h["name"], "amount": h["recurring"]["amount"], "day": h["recurring"]["day"], "every": 1, "item": h}
            for h in data["holdings"] if h.get("recurring")]
    return out


def _incomes(data: dict) -> list[dict]:
    return [{"kind": "income", "id": i["id"], "name": i["name"], "amount": i["amount"], "day": i["day"], "every": i["every"], "item": i} for i in data["incomes"]]


def match(found: dict, entries: list[dict]) -> tuple[dict | None, str]:
    """The budget entry a payment corresponds to, and "same" or "differs"."""
    names = set(words(found["name"] + " " + found["rows"][-1]["detail"]))

    def day_gap(entry):
        gap = abs(entry["day"] - found["day"])
        return min(gap, 31 - gap)

    close = [e for e in entries if abs(e["amount"] - found["amount"]) <= max(e["amount"] * 0.02, 100)]
    named = [e for e in entries if names & set(words(e["name"]))]
    if both := [e for e in close if e in named]:
        return both[0], "same"
    if timely := [e for e in close if day_gap(e) <= 6]:
        return min(timely, key=day_gap), "same"
    if named:
        best = min(named, key=lambda e: abs(e["amount"] - found["amount"]))
        if abs(best["amount"] - found["amount"]) <= max(best["amount"] * 0.6, 500):
            return best, "differs"
    return None, ""


def _bill_form(found: dict) -> dict:
    return {"name": found["name"][:80], "amount": found["amount"], "day": found["day"], "every": found["every"],
            "anchor": found["last"][:7]}


def analyse(store: dict, data: dict, today: date) -> dict:
    money = region.money
    findings: list[dict] = []

    def add(group, key, title, detail, form=None, item=None):
        ident = hashlib.sha1(f"{group}|{key}".encode()).hexdigest()[:12]
        if ident not in store["dismissed"]:
            findings.append({"id": ident, "group": group, "title": title, "detail": detail, "form": form, "item": item})

    how = lambda f: (f"{money(f['each'])} weekly, about {money(f['amount'])} a month" if f["weekly"] else money(f["amount"]))  # noqa: E731
    when = lambda f: f"seen {f['seen']} time{'s' if f['seen'] > 1 else ''}, last {f['last']}"  # noqa: E731

    current = _all_rows(store, "current")
    savings = _all_rows(store, "savings")
    loans = _all_rows(store, "loan")
    mark_internal(current + savings)
    months = len({r["date"][:7] for r in current})
    full_months = 0
    if current:
        span = (date.fromisoformat(max(r["date"] for r in current)) - date.fromisoformat(min(r["date"] for r in current))).days + 1
        full_months = max(round(span / 30.4), 1)

    regular = recurring(current)
    taken = {id(r) for f in regular for r in f["rows"]}
    candidates = regular + likely_regular(current, full_months, taken)
    matched: set[str] = set()
    for found in sorted(candidates, key=lambda f: -f["amount"]):
        entries = _incomes(data) if found["incoming"] else _budget_entries(data)
        entry, verdict = match(found, [e for e in entries if e["id"] not in matched])
        if entry:
            matched.add(entry["id"])
        once = " Only one month of data: check that it repeats." if found["seen"] == 1 else ""
        if verdict == "same":
            continue
        if verdict == "differs" and entry["kind"] in ("bill", "income"):
            add("differs", found["key"], f"{entry['name']}: {how(found)}",
                f"Your budget has {money(entry['amount'])} on day {entry['day']}; statements show {found['name']}, {when(found)}, around day {found['day']}.{once}",
                entry["kind"], {**entry["item"], "amount": found["amount"], "day": found["day"]})
        elif verdict == "differs":
            add("differs", found["key"], f"{entry['name']}: {how(found)}",
                f"Your budget has a payment of {money(entry['amount'])}; statements show {found['name']}, {when(found)}.{once}")
        elif found["incoming"]:
            if found["amount"] >= 2000:
                add("income", found["key"], f"{found['name']}: {how(found)}", f"Money in, {when(found)}, around day {found['day']}.", "income", _bill_form(found))
        else:
            add("missing", found["key"], f"{found['name']}: {how(found)}",
                f"{'Varies; ' if not found['steady'] else ''}{when(found)}, around day {found['day']}.{once}", "bill", _bill_form(found))

    if full_months >= 2:
        names = {w for r in current for w in words(r["text"] + " " + r["detail"])}
        for bill in data["bills"]:
            if bill["id"] not in matched and bill["every"] == 1 and not names & set(words(bill["name"])):
                add("unseen", bill["id"], f"{bill['name']}: {money(bill['amount'])}",
                    "In your budget, but no matching payment in the imported current accounts. It may be paid from elsewhere, or have ended.")

    # Everyday spending: everything that is neither a regular payment nor a transfer between own accounts.
    if current:
        totals: dict[str, int] = {}
        regular_ids = {id(r) for f in candidates if not f["weekly"] or f["steady"] for r in f["rows"]}
        for row in current:
            if row["amount"] >= 0 or row.get("internal") or id(row) in regular_ids:
                continue
            category = category_of(row)
            totals[category] = totals.get(category, 0) - row["amount"]
        have = {w: a for a in data["allowances"] for w in words(a["name"])}
        for category, total in sorted(totals.items(), key=lambda kv: -kv[1]):
            average = round(total / full_months)
            if average < 1000:
                continue
            existing = next((have[w] for w in words(category) if w in have), None)
            if category == "Groceries" and not existing:
                existing = have.get("food")
            if existing and abs(existing["amount"] - average) <= average * 0.15:
                continue
            note = f"Average over about {full_months} month{'s' if full_months > 1 else ''}."
            if category == "Other spending":
                add("everyday", category, f"{category}: {money(average)} a month", f"{note} Includes transfers to people and anything not recognised; check before using.")
                continue
            item = {**existing, "amount": average} if existing else {"name": category, "amount": average}
            add("everyday", category, f"{category}: {money(average)} a month",
                note + (f" Your estimate “{existing['name']}” is {money(existing['amount'])}." if existing else " No estimate yet."), "allowance", item)

    for found in recurring([r for r in savings if r["amount"] > 0]):
        if not any(abs(p["monthly"] - found["amount"]) <= max(found["amount"] * 0.05, 100) for p in data["savings"]) and not any(
            words(p["name"]) and set(words(p["name"])) & set(words(found["name"] + " " + found["rows"][-1]["source"])) and p["monthly"] for p in data["savings"]
        ):
            add("savings", found["key"], f"Regular saving of {how(found)} into {found['rows'][-1]['source']}",
                f"{found['name']}, {when(found)}, around day {found['day']}. No savings pot has this monthly amount.", "savings",
                {"name": found["rows"][-1]["source"], "balance": 0, "target": 0, "target_date": "", "monthly": found["amount"], "save_day": found["day"]})

    for source in sorted({r["source"] for r in savings}):
        rows = [r for r in savings if r["source"] == source and r["balance"] is not None]
        if not rows:
            continue
        last = max(rows, key=lambda r: r["date"])
        pot = next((p for p in data["savings"] if set(words(p["name"])) & set(words(source))), None)
        if pot and abs(pot["balance"] - last["balance"]) > 100:
            add("savings", f"balance:{source}:{last['date']}", f"{pot['name']}: statement balance {money(last['balance'])}",
                f"On {last['date']}. Your budget has {money(pot['balance'])} entered; check before replacing it.", "savings", {**pot, "balance": last["balance"]})
        elif not pot:
            add("savings", f"new:{source}", f"{source}: balance {money(last['balance'])}", f"On {last['date']}. No savings pot has this name.", "savings",
                {"name": source, "balance": last["balance"], "target": 0, "target_date": "", "monthly": 0})

    for source in sorted({r["source"] for r in loans}):
        rows = sorted((r for r in loans if r["source"] == source), key=lambda r: r["date"])
        with_balance = [r for r in rows if r["balance"] is not None]
        balance = abs(with_balance[-1]["balance"]) if with_balance else None
        # Payments reduce the debt; interest and fees add to it.
        payments = [r for r in rows if not re.search(r"interest|zins|intérêt|interes|利息|fee|charge", r["text"], re.I)]
        sizes: dict[int, int] = {}
        for r in payments:
            sizes[abs(r["amount"])] = sizes.get(abs(r["amount"]), 0) + 1
        usual = max(sizes, key=lambda s: (sizes[s], s)) if sizes else None
        days = [date.fromisoformat(r["date"]).day for r in payments if abs(r["amount"]) == usual]
        interest = sum(abs(r["amount"]) for r in rows if re.search(r"interest|zins|利息", r["text"], re.I))
        loan = next((x for x in data["loans"] if set(words(x["name"])) & set(words(source))), None)
        if loan is None and usual:
            loan = next((x for x in data["loans"] if abs(x["payment"] - usual) <= 100), None)
        facts = []
        if balance is not None:
            facts.append(f"balance {money(balance)} on {with_balance[-1]['date']}")
        if usual and sizes[usual] > 1:
            facts.append(f"usual payment {money(usual)} around day {int(statistics.median(days))}")
        if interest:
            facts.append(f"{money(interest)} interest in the file")
        if not facts:
            continue
        detail = "Statement shows " + ", ".join(facts) + "."
        changed = {}
        if loan:
            if balance is not None:
                changed["balance"] = balance
            if usual and sizes[usual] > 1:
                changed["payment"] = usual
            detail += f" Your budget has a payment of {money(loan['payment'])} and last entered balance {money(loan['balance'])}. Check the rate and dates before saving."
            if any(abs(loan[k] - v) > 100 for k, v in changed.items()):
                add("loans", f"{source}:{balance}:{usual}", f"{loan['name']}: check against the statement", detail, "loan", {**loan, **changed})
        else:
            add("loans", f"new:{source}", f"{source}: not matched to a loan", detail, "loan",
                {"name": source, "balance": balance or 0, "payment": usual or 0, "day": int(statistics.median(days)) if days else 1, "rate": 0})
    return {"findings": findings, "months": months, "span_months": full_months, "dismissed": len(store["dismissed"])}

"""Several budgets, and who may see or change each one. Pure logic, no Home Assistant objects.

The owner (chosen when the integration is set up) always has full access to every budget.
Other Home Assistant users get what the owner gives them, per budget.
"""

from __future__ import annotations

import calendar
import copy
import re
import uuid
from datetime import date

try:
    from . import budget
except ImportError:  # tests import the modules directly
    import budget

DEFAULT_ID = "joint"
MAX_BUDGETS = 10
ID_FORMAT = re.compile(r"[a-z0-9]{1,40}")
TEMPLATES = ("just_me", "joint_and_personal", "per_person")


def default_registry() -> dict:
    """The existing data file becomes the first budget, so nothing has to be copied."""
    return {"budgets": [{"id": DEFAULT_ID, "name": "Joint", "store": "home_budget", "history": "home_budget_history", "view": [], "edit": []}]}


def level(record: dict, user_id: str, owner_id: str) -> str | None:
    """"edit", "view" or None for one budget."""
    if user_id == owner_id or user_id in record["edit"]:
        return "edit"
    return "view" if user_id in record["view"] else None


def accessible(registry: dict, user_id: str, owner_id: str) -> list[tuple[dict, str]]:
    return [(r, lv) for r in registry["budgets"] if (lv := level(r, user_id, owner_id))]


def find(registry: dict, budget_id: str) -> dict:
    for record in registry["budgets"]:
        if record["id"] == budget_id:
            return record
    raise ValueError("Budget not found")


def _name(value) -> str:
    name = str(value or "").strip()
    if not name or len(name) > 40:
        raise ValueError("Name must be 1 to 40 characters")
    return name


def _people(value, known: set[str]) -> list[str]:
    people = [str(v) for v in (value or [])]
    if any(p not in known for p in people):
        raise ValueError("Unknown user")
    return sorted(set(people))


def add(registry: dict, name: str, view=None, edit=None, known: set[str] | None = None) -> tuple[dict, dict]:
    registry = copy.deepcopy(registry)
    if len(registry["budgets"]) >= MAX_BUDGETS:
        raise ValueError("Too many budgets")
    name = _name(name)
    if any(r["name"].lower() == name.lower() for r in registry["budgets"]):
        raise ValueError("There is already a budget with that name")
    known = known if known is not None else set()
    new_id = uuid.uuid4().hex[:8]
    record = {
        "id": new_id, "name": name, "store": f"home_budget_{new_id}", "history": f"home_budget_history_{new_id}",
        "view": _people(view, known), "edit": _people(edit, known),
    }
    registry["budgets"].append(record)
    return registry, record


def rename(registry: dict, budget_id: str, name: str) -> dict:
    registry = copy.deepcopy(registry)
    name = _name(name)
    if any(r["name"].lower() == name.lower() and r["id"] != budget_id for r in registry["budgets"]):
        raise ValueError("There is already a budget with that name")
    find(registry, budget_id)["name"] = name
    return registry


def set_access(registry: dict, budget_id: str, view, edit, known: set[str]) -> dict:
    registry = copy.deepcopy(registry)
    record = find(registry, budget_id)
    editors = _people(edit, known)
    record["edit"] = editors
    record["view"] = [p for p in _people(view, known) if p not in editors]
    return registry


def remove(registry: dict, budget_id: str) -> tuple[dict, dict]:
    registry = copy.deepcopy(registry)
    if len(registry["budgets"]) <= 1:
        raise ValueError("Keep at least one budget")
    record = find(registry, budget_id)
    registry["budgets"].remove(record)
    return registry, record


def inbound_for(target_id: str, sources: dict[str, dict], labels: dict[str, str], today: date) -> list[dict]:
    """Planned transfers other budgets send to this one, and savings they ask this one to pay for their plans, for this month.

    Only the amount, date and paid state cross over; the label is whatever this budget chose,
    and the name of the sending budget, account or transfer is never included.
    """
    rows = []
    for source_id, data in sources.items():
        if source_id == target_id:
            continue
        for item in data.get("transfers", []):
            if item.get("to_budget") != target_id:
                continue
            for r in budget.occurrences(item, today):
                if r["due_this_month"]:
                    rows.append({
                        "key": f"in:{source_id}:{item['id']}", "name": labels.get(f"{source_id}:{item['id']}") or "Transfer in",
                        "amount": r["month_amount"], "due": r["due"], "paid": r["paid"], "period": r["period"],
                    })
        for plan in data.get("plans", []):
            if plan.get("save_from") != target_id:
                continue
            status = budget.plan_status(plan, today)
            if not status["planned"]:
                continue
            month = budget.month_of(today)
            year, number = (int(part) for part in month.split("-"))
            rows.append({
                "kind": "fund", "plan": plan["id"], "key": f"fund:{source_id}:{plan['id']}",
                "name": labels.get(f"{source_id}:{plan['id']}") or "Savings for another budget's plan",
                "amount": status["planned"], "paid": status["done"], "period": month,
                "due": status["save_date"] or date(year, number, calendar.monthrange(year, number)[1]).isoformat(),
            })
    return rows

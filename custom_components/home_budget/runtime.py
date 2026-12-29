"""The live objects of an installation: one runtime per budget and the hub that holds them."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from . import budget, history, spaces
from .const import STORAGE_VERSION


@dataclass
class BudgetRuntime:
    """One budget: its data, its imported history and the locks that guard them."""

    id: str
    store: Store
    data: dict
    history_store: Store
    history: dict
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    review_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    inbound: Callable = field(default=lambda today: [])


@dataclass
class Hub:
    """Every budget of this installation, and the list of who may open which."""

    registry_store: Store
    registry: dict
    spaces: dict[str, BudgetRuntime] = field(default_factory=dict)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def name_of(self, budget_id: str) -> str:
        return next((r["name"] for r in self.registry["budgets"] if r["id"] == budget_id), "")

    def connect(self) -> None:
        """Let each budget see what the others send to it (amount and date only)."""
        for space in self.spaces.values():
            space.inbound = lambda today, space=space: spaces.inbound_for(
                space.id, {k: v.data for k, v in self.spaces.items()}, space.data.get("inbound_labels", {}), today
            )


async def async_load_space(hass: HomeAssistant, record: dict) -> BudgetRuntime:
    store: Store = Store(hass, STORAGE_VERSION, record["store"], private=True, atomic_writes=True)
    data = {**budget.empty_data(), **(await store.async_load() or {})}
    history_store: Store = Store(hass, STORAGE_VERSION, record["history"], private=True, atomic_writes=True)
    imported = {**history.empty(), **(await history_store.async_load() or {})}
    return BudgetRuntime(record["id"], store, data, history_store, imported)

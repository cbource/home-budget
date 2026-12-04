"""Which AI task may receive the budget. Pure Python."""

from __future__ import annotations


def is_external(platform: str, local: tuple[str, ...]) -> bool:
    return platform not in local


def may_send(entity_id: str, platform: str, consent: str | None, local: tuple[str, ...]) -> bool:
    """Local models are always allowed; any other only if confirmed for that exact entity."""
    return not is_external(platform, local) or consent == entity_id

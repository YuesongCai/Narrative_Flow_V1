"""Heat scoring + lifecycle staging.

Heuristic for V0/V1 (PRD §10 says lifecycle is heuristic in V1). The
function is isolated so a learned model can replace it later without
touching callers.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Iterable

from ..models import Narrative, RawItem


def compute_heat_score(items: Iterable[RawItem], follower_count: int = 0) -> float:
    """Composite of mention velocity (last 24h vs trailing 7d) and follow density."""
    items = list(items)
    if not items:
        return 0.0
    now = datetime.utcnow()
    last_24h = sum(1 for i in items if i.published_at and (now - i.published_at) < timedelta(days=1))
    last_7d = sum(1 for i in items if i.published_at and (now - i.published_at) < timedelta(days=7))
    last_7d = max(last_7d, 1)
    velocity = (last_24h * 7) / last_7d  # >1 means accelerating
    base = min(1.0, velocity / 3.0)
    follower_boost = min(0.3, follower_count / 200.0)
    return round(min(1.0, base + follower_boost), 3)


def stage_from_heat(prev: str, heat: float, item_count: int) -> str:
    """Lightweight rule. Replace with a calibrated classifier when data exists."""
    if item_count < 3:
        return "emerging"
    if heat >= 0.85:
        return "crowded"
    if heat >= 0.6:
        return "consensus"
    if heat >= 0.35:
        return "accelerating"
    if heat <= 0.1 and prev in ("crowded", "consensus"):
        return "fading"
    return "emerging"


def detect_state_change(prev_stage: str, prev_heat: float, new_stage: str, new_heat: float) -> str | None:
    """Return event_type if a notification-worthy change happened, else None."""
    if prev_stage != new_stage:
        return "heat_shift"
    if abs(new_heat - prev_heat) >= 0.25:
        return "heat_shift"
    return None


def synthesise_narrative_lifecycle(narrative: Narrative, items: list[RawItem]) -> tuple[str, float, str | None]:
    new_heat = compute_heat_score(items, follower_count=narrative.follower_count)
    new_stage = stage_from_heat(narrative.lifecycle_stage, new_heat, len(items))
    change = detect_state_change(narrative.lifecycle_stage, narrative.heat_score, new_stage, new_heat)
    return new_stage, new_heat, change

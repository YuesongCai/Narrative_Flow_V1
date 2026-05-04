"""Feed service — public ingested items + per-narrative state-change feed."""
from __future__ import annotations

from typing import Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import NarrativeEvent, NarrativeItem, RawItem


def list_raw_feed(db: Session, *, limit: int = 50, source: Optional[str] = None) -> list[RawItem]:
    stmt = select(RawItem).order_by(desc(RawItem.fetched_at)).limit(limit)
    if source:
        stmt = select(RawItem).where(RawItem.source == source).order_by(desc(RawItem.fetched_at)).limit(limit)
    return list(db.execute(stmt).scalars())


def list_items_for_narrative(db: Session, narrative_id: str, *, limit: int = 50) -> list[RawItem]:
    stmt = (
        select(RawItem)
        .join(NarrativeItem, NarrativeItem.raw_item_id == RawItem.id)
        .where(NarrativeItem.narrative_id == narrative_id)
        .order_by(desc(RawItem.fetched_at))
        .limit(limit)
    )
    return list(db.execute(stmt).scalars())


def list_events_for_narrative(db: Session, narrative_id: str, *, limit: int = 50) -> list[NarrativeEvent]:
    stmt = (
        select(NarrativeEvent)
        .where(NarrativeEvent.narrative_id == narrative_id)
        .order_by(desc(NarrativeEvent.created_at))
        .limit(limit)
    )
    return list(db.execute(stmt).scalars())

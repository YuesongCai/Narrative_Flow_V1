"""End-to-end pipeline orchestrator (PRD §5.2).

ingest → dedup → tag (raw → narratives) → resynthesise affected narratives.

Designed to be re-runnable, idempotent, and bounded by `max_items_per_cycle`
to control AI cost. Each phase is its own function so a future Celery /
RQ migration can shard them across workers.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Narrative, NarrativeItem, RawItem
from ..sources import get_registry
from .dedup import upsert_items
from .matching import candidate_narratives_for_item
from .narratives import resynthesize

log = logging.getLogger(__name__)


def run_ingest(db: Session) -> int:
    """Pull all sources, dedupe, persist. Returns count of new items."""
    registry = get_registry()
    fetched = registry.fetch_all()
    new_rows = upsert_items(db, fetched)
    log.info("ingest: fetched=%d new=%d", len(fetched), len(new_rows))
    return len(new_rows)


def run_tagging(db: Session, *, min_relevance: float = 0.15) -> int:
    """Tag unprocessed raw items against existing narratives (token overlap).
    A separate AI tagging pass runs only when narratives are confirmed."""
    settings = get_settings()
    unprocessed: Sequence[RawItem] = list(
        db.execute(
            select(RawItem)
            .where(RawItem.processed_at.is_(None))
            .order_by(RawItem.fetched_at.desc())
            .limit(settings.max_items_per_cycle)
        ).scalars()
    )
    if not unprocessed:
        return 0

    narratives = list(db.execute(select(Narrative)).scalars())
    affected: set[str] = set()

    for item in unprocessed:
        candidates = candidate_narratives_for_item(item, narratives, top_k=5)
        for narrative, score in candidates:
            if score < min_relevance:
                continue
            exists = db.execute(
                select(NarrativeItem.id).where(
                    NarrativeItem.narrative_id == narrative.id,
                    NarrativeItem.raw_item_id == item.id,
                )
            ).first()
            if exists:
                continue
            db.add(NarrativeItem(narrative_id=narrative.id, raw_item_id=item.id, relevance=score))
            affected.add(narrative.id)
        item.processed_at = datetime.utcnow()
    db.flush()
    log.info("tagging: items=%d narratives_affected=%d", len(unprocessed), len(affected))
    return len(unprocessed)


def run_resynthesis(db: Session, *, limit: int = 5) -> int:
    """Re-synth the N narratives whose linked items changed most recently."""
    rows = list(
        db.execute(
            select(Narrative)
            .order_by(Narrative.updated_at.desc())
            .limit(limit)
        ).scalars()
    )
    n = 0
    for narrative in rows:
        try:
            resynthesize(db, narrative)
            n += 1
        except Exception:
            log.exception("resynth failed for %s", narrative.id)
    log.info("resynthesis: updated=%d", n)
    return n


def run_full_cycle(db: Session) -> dict:
    new = run_ingest(db)
    tagged = run_tagging(db)
    resynced = run_resynthesis(db)
    return {"new_items": new, "tagged": tagged, "resynced": resynced}

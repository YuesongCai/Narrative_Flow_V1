"""Core narrative service. Wraps DB ops + AI synthesis.

Design notes:
- All synthesis goes through `synthesize_narrative` which calls the
  AIClient. If no key is configured the offline stub keeps the API
  response shape valid.
- Lifecycle scoring is recomputed on every synthesis pass; state
  changes raise NarrativeEvent rows that drive notifications.
- `find_or_create` provides the natural-language entry point from §4.3.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Iterable, Optional

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from ..ai.client import get_ai_client
from ..ai.prompts import SYSTEM_SYNTHESIZER, build_synthesis_user_prompt
from ..models import Narrative, NarrativeEvent, NarrativeItem, RawItem
from ..utils.text import slugify, tokenize
from . import lifecycle

log = logging.getLogger(__name__)


def list_narratives(
    db: Session,
    *,
    limit: int = 50,
    source_type: Optional[str] = None,
    stage: Optional[str] = None,
) -> list[Narrative]:
    stmt = select(Narrative).order_by(desc(Narrative.heat_score), desc(Narrative.updated_at))
    if source_type:
        stmt = stmt.where(Narrative.source_type == source_type)
    if stage:
        stmt = stmt.where(Narrative.lifecycle_stage == stage)
    return list(db.execute(stmt.limit(limit)).scalars())


def get_narrative(db: Session, narrative_id: str) -> Optional[Narrative]:
    return db.get(Narrative, narrative_id)


def get_narrative_by_slug(db: Session, slug: str) -> Optional[Narrative]:
    return db.execute(select(Narrative).where(Narrative.slug == slug)).scalar_one_or_none()


def search_narratives(db: Session, q: str, limit: int = 20) -> list[Narrative]:
    if not q:
        return []
    needle = f"%{q.lower()}%"
    stmt = (
        select(Narrative)
        .where(or_(func.lower(Narrative.title).like(needle), func.lower(Narrative.slug).like(needle)))
        .order_by(desc(Narrative.heat_score))
        .limit(limit)
    )
    return list(db.execute(stmt).scalars())


def _recent_items_for_query(db: Session, query: str, limit: int = 25) -> list[RawItem]:
    """Pull the N most relevant recent raw items for a query — token overlap."""
    tokens = set(tokenize(query))
    if not tokens:
        return []
    # SQLite: do a coarse LIKE filter, then rerank in Python to keep it portable.
    likes = [func.lower(RawItem.title).like(f"%{t}%") for t in list(tokens)[:6]]
    likes += [func.lower(RawItem.summary).like(f"%{t}%") for t in list(tokens)[:6]]
    stmt = select(RawItem).where(or_(*likes)).order_by(desc(RawItem.fetched_at)).limit(200)
    rows = list(db.execute(stmt).scalars())

    def score(r: RawItem) -> int:
        text = f"{r.title or ''} {r.summary or ''}".lower()
        return sum(text.count(t) for t in tokens)

    rows.sort(key=score, reverse=True)
    return rows[:limit]


def find_or_create(db: Session, query: str) -> Narrative:
    """Entry point from §4.3: NL query → matched OR newly synthesised narrative."""
    query = (query or "").strip()
    if not query:
        raise ValueError("query is empty")

    # Match by slug first.
    slug = slugify(query)
    existing = get_narrative_by_slug(db, slug)
    if existing:
        return existing

    # Fuzzy match by title contains.
    fuzzy = search_narratives(db, query, limit=1)
    if fuzzy and fuzzy[0].title.lower() == query.lower():
        return fuzzy[0]

    # Synthesise a new narrative from recent raw items + AI.
    items = _recent_items_for_query(db, query)
    narrative = Narrative(
        slug=_unique_slug(db, slug),
        source_type="user_created",
        title=query,
        keywords=list(set(tokenize(query)))[:8],
    )
    db.add(narrative)
    db.flush()

    _synthesize(db, narrative, items, query=query)
    db.add(NarrativeEvent(narrative_id=narrative.id, event_type="created", payload={"query": query}))
    return narrative


def _unique_slug(db: Session, base: str) -> str:
    candidate = base
    n = 2
    while db.execute(select(Narrative.id).where(Narrative.slug == candidate)).first():
        candidate = f"{base}-{n}"
        n += 1
    return candidate


def _synthesize(db: Session, narrative: Narrative, items: list[RawItem], *, query: Optional[str] = None) -> Narrative:
    """Run the AI synthesis + lifecycle update for one narrative."""
    ai = get_ai_client()
    user_prompt = build_synthesis_user_prompt(
        query or narrative.title,
        [
            {
                "source": i.source,
                "title": i.title,
                "url": i.url,
                "summary": i.summary,
                "published_at": i.published_at.isoformat() if i.published_at else None,
            }
            for i in items
        ],
    )
    try:
        result = ai.complete_json(system=SYSTEM_SYNTHESIZER, user=user_prompt, tier="synthesis", max_tokens=2200)
    except Exception as exc:
        log.exception("synthesis failed for narrative=%s: %s", narrative.id, exc)
        result = {}

    narrative.title = result.get("title") or narrative.title
    narrative.one_liner = result.get("one_liner") or narrative.one_liner
    narrative.causal_chain = list(result.get("causal_chain") or narrative.causal_chain or [])
    narrative.ticker_map = result.get("ticker_map") or narrative.ticker_map or {}
    narrative.catalysts = list(result.get("catalysts") or [])
    narrative.key_evidence = list(result.get("key_evidence") or [])
    narrative.counter_narrative = result.get("counter_narrative") or ""
    if result.get("keywords"):
        narrative.keywords = list({*narrative.keywords, *result["keywords"]})[:16]

    # Lifecycle / heat
    new_stage, new_heat, change = lifecycle.synthesise_narrative_lifecycle(narrative, items)
    # Allow LLM stage suggestion to nudge the heuristic when uncertain.
    if result.get("lifecycle_stage") and new_stage == "emerging":
        new_stage = result["lifecycle_stage"]

    prev_stage, prev_heat = narrative.lifecycle_stage, narrative.heat_score
    narrative.lifecycle_stage = new_stage
    narrative.heat_score = new_heat
    narrative.last_synthesized_at = datetime.utcnow()

    # Sources digest
    narrative.sources_digest = _build_sources_digest(items)

    if change:
        db.add(NarrativeEvent(
            narrative_id=narrative.id,
            event_type=change,
            payload={
                "from": {"stage": prev_stage, "heat": prev_heat},
                "to": {"stage": new_stage, "heat": new_heat},
            },
        ))

    # Link items → narrative.
    for item in items:
        db.add(NarrativeItem(narrative_id=narrative.id, raw_item_id=item.id, relevance=0.5))
    db.flush()
    return narrative


def _build_sources_digest(items: list[RawItem]) -> list[dict]:
    by_source: dict[str, int] = {}
    for i in items:
        by_source[i.source] = by_source.get(i.source, 0) + 1
    return [
        {"bucket": "recent", "summary": f"{count} item(s) from {src}", "item_count": count}
        for src, count in sorted(by_source.items(), key=lambda kv: -kv[1])
    ]


def resynthesize(db: Session, narrative: Narrative, *, max_items: int = 30) -> Narrative:
    """Re-run synthesis using items already linked + freshly tagged ones."""
    items = list(
        db.execute(
            select(RawItem)
            .join(NarrativeItem, NarrativeItem.raw_item_id == RawItem.id)
            .where(NarrativeItem.narrative_id == narrative.id)
            .order_by(desc(RawItem.fetched_at))
            .limit(max_items)
        ).scalars()
    )
    return _synthesize(db, narrative, items)


def attach_items(db: Session, narrative: Narrative, items: Iterable[RawItem], *, relevance: float = 0.5) -> int:
    existing = {
        rid for (rid,) in db.execute(
            select(NarrativeItem.raw_item_id).where(NarrativeItem.narrative_id == narrative.id)
        ).all()
    }
    n = 0
    for item in items:
        if item.id in existing:
            continue
        db.add(NarrativeItem(narrative_id=narrative.id, raw_item_id=item.id, relevance=relevance))
        n += 1
    db.flush()
    return n

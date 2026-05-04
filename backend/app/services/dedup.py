"""Hash-based dedup. PRD §5.2 step 1."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import RawItem
from ..sources.base import FetchedItem
from ..utils.text import content_hash


def upsert_items(db: Session, fetched: list[FetchedItem]) -> list[RawItem]:
    """Insert new raw items, skipping duplicates. Returns the rows that
    were *newly* inserted (so the pipeline only processes fresh content)."""
    if not fetched:
        return []

    existing_keys = {
        (s, sid)
        for s, sid in db.execute(
            select(RawItem.source, RawItem.source_item_id).where(
                RawItem.source.in_({f.source for f in fetched})
            )
        ).all()
    }
    existing_hashes = {
        h for (h,) in db.execute(select(RawItem.content_hash)).all()
    }

    new_rows: list[RawItem] = []
    for f in fetched:
        if (f.source, f.source_item_id) in existing_keys:
            continue
        h = content_hash(f.title, f.url, f.summary or "")
        if h in existing_hashes:
            continue
        existing_hashes.add(h)
        row = RawItem(
            source=f.source,
            source_item_id=f.source_item_id,
            content_hash=h,
            title=f.title[:1024],
            url=f.url[:1024],
            summary=f.summary or None,
            body=f.body or None,
            author=f.author,
            language=f.language or "en",
            published_at=f.published_at,
        )
        db.add(row)
        new_rows.append(row)
    db.flush()
    return new_rows

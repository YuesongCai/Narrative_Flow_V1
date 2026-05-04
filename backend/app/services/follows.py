from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Follow, Narrative


def follow(db: Session, user_id: str, narrative_id: str) -> Follow:
    existing = db.execute(
        select(Follow).where(Follow.user_id == user_id, Follow.narrative_id == narrative_id)
    ).scalar_one_or_none()
    if existing:
        return existing
    row = Follow(user_id=user_id, narrative_id=narrative_id)
    db.add(row)
    narrative = db.get(Narrative, narrative_id)
    if narrative:
        narrative.follower_count = (narrative.follower_count or 0) + 1
    db.flush()
    return row


def unfollow(db: Session, user_id: str, narrative_id: str) -> bool:
    existing = db.execute(
        select(Follow).where(Follow.user_id == user_id, Follow.narrative_id == narrative_id)
    ).scalar_one_or_none()
    if not existing:
        return False
    db.delete(existing)
    narrative = db.get(Narrative, narrative_id)
    if narrative and narrative.follower_count > 0:
        narrative.follower_count -= 1
    db.flush()
    return True


def list_follows(db: Session, user_id: str) -> list[Narrative]:
    stmt = (
        select(Narrative)
        .join(Follow, Follow.narrative_id == Narrative.id)
        .where(Follow.user_id == user_id)
        .order_by(Narrative.heat_score.desc())
    )
    return list(db.execute(stmt).scalars())

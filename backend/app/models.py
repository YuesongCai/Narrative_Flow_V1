"""SQLAlchemy models. JSON columns store flexible nested structures
(causal chain, ticker map, catalysts) so the schema can evolve without
migrations during V0/V1."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.utcnow()


class RawItem(Base):
    """One ingested piece of content from a source. Pre-synthesis raw layer."""
    __tablename__ = "raw_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source: Mapped[str] = mapped_column(String(64), index=True)  # e.g. "yahoo_finance"
    source_item_id: Mapped[str] = mapped_column(String(255), index=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(1024))
    url: Mapped[str] = mapped_column(String(1024))
    summary: Mapped[Optional[str]] = mapped_column(Text, default=None)
    body: Mapped[Optional[str]] = mapped_column(Text, default=None)
    author: Mapped[Optional[str]] = mapped_column(String(255), default=None)
    language: Mapped[str] = mapped_column(String(8), default="en")
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    # Pipeline state
    is_noise: Mapped[bool] = mapped_column(default=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)

    __table_args__ = (
        UniqueConstraint("source", "source_item_id", name="uq_raw_source_item"),
        Index("ix_raw_hash", "content_hash"),
        Index("ix_raw_processed", "processed_at"),
    )


class Narrative(Base):
    """A market-recognised investable theme. Atomic product object."""
    __tablename__ = "narratives"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    source_type: Mapped[str] = mapped_column(String(32), default="user_created")
    # user_created | editor_pick | market_derived | community_surfaced

    title: Mapped[str] = mapped_column(String(255))
    one_liner: Mapped[str] = mapped_column(Text, default="")
    causal_chain: Mapped[list] = mapped_column(JSON, default=list)
    lifecycle_stage: Mapped[str] = mapped_column(String(24), default="emerging")
    # emerging | accelerating | consensus | crowded | fading

    heat_score: Mapped[float] = mapped_column(Float, default=0.0)
    ticker_map: Mapped[dict] = mapped_column(JSON, default=dict)
    catalysts: Mapped[list] = mapped_column(JSON, default=list)
    key_evidence: Mapped[list] = mapped_column(JSON, default=list)
    counter_narrative: Mapped[str] = mapped_column(Text, default="")
    related_narratives: Mapped[list] = mapped_column(JSON, default=list)
    sources_digest: Mapped[list] = mapped_column(JSON, default=list)
    keywords: Mapped[list] = mapped_column(JSON, default=list)

    follower_count: Mapped[int] = mapped_column(Integer, default=0)
    last_synthesized_at: Mapped[Optional[datetime]] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)

    items: Mapped[list["NarrativeItem"]] = relationship(back_populates="narrative", cascade="all,delete-orphan")
    events: Mapped[list["NarrativeEvent"]] = relationship(back_populates="narrative", cascade="all,delete-orphan")


class NarrativeItem(Base):
    """Many-to-many link between a narrative and a raw item, with relevance score."""
    __tablename__ = "narrative_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    narrative_id: Mapped[str] = mapped_column(String(36), ForeignKey("narratives.id", ondelete="CASCADE"), index=True)
    raw_item_id: Mapped[str] = mapped_column(String(36), ForeignKey("raw_items.id", ondelete="CASCADE"), index=True)
    relevance: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    narrative: Mapped[Narrative] = relationship(back_populates="items")
    raw_item: Mapped[RawItem] = relationship()

    __table_args__ = (UniqueConstraint("narrative_id", "raw_item_id", name="uq_narrative_item"),)


class NarrativeEvent(Base):
    """State-change event log. Drives notifications. Replaces a generic news feed."""
    __tablename__ = "narrative_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    narrative_id: Mapped[str] = mapped_column(String(36), ForeignKey("narratives.id", ondelete="CASCADE"), index=True)
    event_type: Mapped[str] = mapped_column(String(48))
    # heat_shift | new_catalyst | ticker_rotation | convergence | exit_signal | created
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, index=True)

    narrative: Mapped[Narrative] = relationship(back_populates="events")


class Follow(Base):
    """User → narrative subscription. User accounts are stubbed in V0."""
    __tablename__ = "follows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    narrative_id: Mapped[str] = mapped_column(String(36), ForeignKey("narratives.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

    __table_args__ = (UniqueConstraint("user_id", "narrative_id", name="uq_user_narrative"),)

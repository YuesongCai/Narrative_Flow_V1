"""Pydantic schemas — exact mirror of the PRD §4.2 narrative data model."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

LifecycleStage = Literal["emerging", "accelerating", "consensus", "crowded", "fading"]
SourceType = Literal["user_created", "editor_pick", "market_derived", "community_surfaced"]


class TickerMap(BaseModel):
    main_trade: list[str] = []
    second_derivative: list[str] = []
    etf_proxy: list[str] = []
    hk_mirror: list[str] = []


class Catalyst(BaseModel):
    title: str
    date: Optional[str] = None  # ISO 8601 or fuzzy
    description: str = ""


class Citation(BaseModel):
    title: str
    url: str
    source: str
    timestamp: Optional[datetime] = None
    excerpt: str = ""


class Digest(BaseModel):
    bucket: str  # e.g. "today", "this_week"
    summary: str
    item_count: int = 0


class NarrativeRead(BaseModel):
    id: str
    slug: str
    source_type: SourceType
    title: str
    one_liner: str
    causal_chain: list[str]
    lifecycle_stage: LifecycleStage
    heat_score: float
    ticker_map: dict[str, list[str]]
    catalysts: list[Catalyst]
    key_evidence: list[Citation]
    counter_narrative: str
    related_narratives: list[str]
    sources_digest: list[Digest]
    keywords: list[str]
    follower_count: int
    last_synthesized_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NarrativeSummary(BaseModel):
    id: str
    slug: str
    title: str
    one_liner: str
    lifecycle_stage: LifecycleStage
    heat_score: float
    source_type: SourceType
    follower_count: int
    updated_at: datetime

    class Config:
        from_attributes = True


class NarrativeCreate(BaseModel):
    query: str = Field(..., description="Natural language input, e.g. '核电' or 'AI infra'")
    user_id: Optional[str] = None


class NarrativeEventRead(BaseModel):
    id: int
    narrative_id: str
    event_type: str
    payload: dict[str, Any]
    created_at: datetime

    class Config:
        from_attributes = True


class FeedItemRead(BaseModel):
    id: str
    source: str
    title: str
    url: str
    summary: Optional[str]
    published_at: Optional[datetime]
    fetched_at: datetime

    class Config:
        from_attributes = True


class FollowRequest(BaseModel):
    user_id: str
    narrative_id: str

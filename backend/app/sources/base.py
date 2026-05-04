"""Abstract source adapter. Adding a new info source = subclass + register.

This is the pluggable layer the PRD describes for V1 (Xingqiu, Twitter,
Xiaohongshu, broker filings...). The contract is small on purpose so
each adapter can do whatever I/O it needs (RSS, REST, scrape, RPA).
"""
from __future__ import annotations

import abc
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Optional


@dataclass
class FetchedItem:
    source: str
    source_item_id: str
    title: str
    url: str
    summary: str = ""
    body: str = ""
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    language: str = "en"
    extra: dict = field(default_factory=dict)


class Source(abc.ABC):
    name: str
    description: str = ""
    requires_key: bool = False
    enabled: bool = True

    @abc.abstractmethod
    def fetch(self) -> Iterable[FetchedItem]:
        """Yield FetchedItem objects. Adapters MUST be idempotent — duplicate
        items are filtered downstream by (source, source_item_id) + content_hash."""
        raise NotImplementedError

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Source {self.name} enabled={self.enabled}>"

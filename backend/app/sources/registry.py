"""Registry of active sources. To add Xingqiu / Twitter / XHS / WeChat
later, write an adapter under `sources/` and register it here."""
from __future__ import annotations

import logging
from typing import Iterable

from ..config import get_settings
from .base import FetchedItem, Source
from .finnhub import FinnhubSource
from .rss import hacker_news_source, yahoo_finance_source

log = logging.getLogger(__name__)


class SourceRegistry:
    def __init__(self, sources: Iterable[Source]) -> None:
        self._sources: list[Source] = [s for s in sources if s.enabled]

    @property
    def sources(self) -> list[Source]:
        return list(self._sources)

    def fetch_all(self) -> list[FetchedItem]:
        items: list[FetchedItem] = []
        for s in self._sources:
            try:
                fetched = list(s.fetch())
                log.info("source=%s fetched=%d", s.name, len(fetched))
                items.extend(fetched)
            except Exception as exc:  # pragma: no cover
                log.exception("source=%s failed: %s", s.name, exc)
        return items


def build_default_registry() -> SourceRegistry:
    settings = get_settings()
    sources: list[Source] = [
        yahoo_finance_source(),
        hacker_news_source(),
    ]
    if settings.finnhub_api_key:
        sources.append(FinnhubSource(settings.finnhub_api_key))
    return SourceRegistry(sources)


_registry: SourceRegistry | None = None


def get_registry() -> SourceRegistry:
    global _registry
    if _registry is None:
        _registry = build_default_registry()
    return _registry

"""Generic RSS adapter. Used by Yahoo Finance + many public feeds — no
API key required. Scales by adding feed URLs to the list."""
from __future__ import annotations

import logging
from datetime import datetime
from time import mktime
from typing import Iterable, Sequence

import feedparser

from ..utils.text import detect_language
from .base import FetchedItem, Source

log = logging.getLogger(__name__)


class RSSSource(Source):
    requires_key = False

    def __init__(self, name: str, feeds: Sequence[str], description: str = "") -> None:
        self.name = name
        self.feeds = list(feeds)
        self.description = description

    def fetch(self) -> Iterable[FetchedItem]:
        for feed_url in self.feeds:
            try:
                parsed = feedparser.parse(feed_url)
            except Exception as exc:  # pragma: no cover — defensive
                log.warning("RSS fetch failed for %s: %s", feed_url, exc)
                continue
            for entry in parsed.entries:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                if not title or not link:
                    continue
                summary = (entry.get("summary") or entry.get("description") or "").strip()
                published_at: datetime | None = None
                if entry.get("published_parsed"):
                    try:
                        published_at = datetime.fromtimestamp(mktime(entry.published_parsed))
                    except Exception:
                        published_at = None
                source_item_id = entry.get("id") or entry.get("guid") or link
                yield FetchedItem(
                    source=self.name,
                    source_item_id=str(source_item_id),
                    title=title,
                    url=link,
                    summary=summary,
                    author=entry.get("author"),
                    published_at=published_at,
                    language=detect_language(f"{title} {summary}"),
                    extra={"feed": feed_url},
                )


def yahoo_finance_source() -> RSSSource:
    """Yahoo Finance public RSS — no API key. THE bootstrap public info feed."""
    feeds = [
        "https://finance.yahoo.com/news/rssindex",
        "https://finance.yahoo.com/rss/topfinstories",
    ]
    return RSSSource(name="yahoo_finance", feeds=feeds, description="Yahoo Finance public RSS")


def hacker_news_source() -> RSSSource:
    """HN front page RSS — useful for early-stage AI/tech narrative signal."""
    return RSSSource(
        name="hackernews",
        feeds=["https://hnrss.org/frontpage"],
        description="Hacker News front page",
    )

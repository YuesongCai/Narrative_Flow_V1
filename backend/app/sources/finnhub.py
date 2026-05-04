"""Finnhub general news adapter — optional second public source.
Free tier requires an API key (FINNHUB_API_KEY). Disabled if key missing.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Iterable

import httpx

from ..utils.text import detect_language
from .base import FetchedItem, Source

log = logging.getLogger(__name__)


class FinnhubSource(Source):
    name = "finnhub"
    description = "Finnhub general financial news (free tier)"
    requires_key = True

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self.enabled = bool(api_key)

    def fetch(self) -> Iterable[FetchedItem]:
        if not self.enabled:
            return
        url = "https://finnhub.io/api/v1/news"
        params = {"category": "general", "token": self.api_key}
        try:
            resp = httpx.get(url, params=params, timeout=15.0)
            resp.raise_for_status()
        except Exception as exc:
            log.warning("finnhub fetch failed: %s", exc)
            return
        for row in resp.json():
            title = (row.get("headline") or "").strip()
            url_ = (row.get("url") or "").strip()
            if not title or not url_:
                continue
            published_at = None
            ts = row.get("datetime")
            if ts:
                try:
                    published_at = datetime.utcfromtimestamp(int(ts))
                except Exception:
                    pass
            summary = row.get("summary") or ""
            yield FetchedItem(
                source=self.name,
                source_item_id=str(row.get("id") or url_),
                title=title,
                url=url_,
                summary=summary,
                published_at=published_at,
                language=detect_language(f"{title} {summary}"),
                extra={"category": row.get("category"), "related": row.get("related")},
            )

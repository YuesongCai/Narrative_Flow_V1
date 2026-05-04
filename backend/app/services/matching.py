"""Lightweight narrative ↔ raw-item matching.

V0 implementation: bilingual token-overlap + keyword index. Cheap, runs
without API calls, good enough to bootstrap the AI tagger pass. Easy to
swap for embedding similarity later — the function signature stays.
"""
from __future__ import annotations

from collections import Counter
from typing import Iterable

from ..models import Narrative, RawItem
from ..utils.text import tokenize


def _profile_tokens(narrative: Narrative) -> Counter[str]:
    text = " ".join(
        [
            narrative.title or "",
            narrative.one_liner or "",
            " ".join(narrative.keywords or []),
            " ".join(narrative.causal_chain or []),
        ]
    )
    return Counter(tokenize(text))


def _item_tokens(item: RawItem) -> Counter[str]:
    return Counter(tokenize(f"{item.title or ''} {item.summary or ''}"))


def score_item_against_narrative(item: RawItem, narrative: Narrative) -> float:
    a = _item_tokens(item)
    b = _profile_tokens(narrative)
    if not a or not b:
        return 0.0
    overlap = sum((a & b).values())
    denom = max(sum(a.values()), 1)
    return round(min(1.0, overlap / denom * 2.0), 3)


def candidate_narratives_for_item(item: RawItem, narratives: Iterable[Narrative], top_k: int = 5) -> list[tuple[Narrative, float]]:
    scored = [(n, score_item_against_narrative(item, n)) for n in narratives]
    scored.sort(key=lambda t: t[1], reverse=True)
    return [(n, s) for n, s in scored[:top_k] if s > 0.0]

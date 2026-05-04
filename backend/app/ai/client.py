"""Single point of contact for the LLM.

THE API KEY SWAP POINT. Replace `ANTHROPIC_API_KEY` in `.env` and the
entire pipeline reroutes — no other code changes. To swap providers
entirely (e.g. add an OpenAI fallback), implement the same `AIClient`
interface and bind it from `get_ai_client()`.

Design choices:
- All structured outputs go through one `complete_json` method that
  enforces JSON parsing + retry. Prompts in `prompts.py` produce JSON.
- Three models are exposed (tagging / synthesis / premium) so the
  pipeline can pick a cost-appropriate model per call without hard-coding.
- Optional offline mode (no key) returns deterministic stub responses
  so V0 boots without credentials — useful for local dev / CI.
"""
from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from typing import Any, Optional

from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import get_settings

log = logging.getLogger(__name__)

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def _extract_json(text: str) -> Any:
    """LLMs occasionally wrap JSON in fences or chatter. Be robust."""
    text = text.strip()
    if not text:
        raise ValueError("empty model response")
    fence = _JSON_FENCE.search(text)
    if fence:
        text = fence.group(1).strip()
    # Find first { or [ and parse from there.
    for opener in ("{", "["):
        idx = text.find(opener)
        if idx >= 0:
            return json.loads(text[idx:])
    return json.loads(text)


class AIClient:
    """Thin facade over Anthropic's SDK. Swap implementation here to
    point at a different provider while keeping callers unchanged."""

    def __init__(self, api_key: str, models: dict[str, str]) -> None:
        self.api_key = api_key
        self.models = models
        self._client: Optional[Anthropic] = None
        if self.has_key:
            self._client = Anthropic(api_key=api_key)

    @property
    def has_key(self) -> bool:
        return bool(self.api_key) and not self.api_key.startswith("sk-ant-replace")

    def model_for(self, tier: str) -> str:
        return self.models.get(tier, self.models["synthesis"])

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10), reraise=True)
    def complete_json(
        self,
        *,
        system: str,
        user: str,
        tier: str = "synthesis",
        max_tokens: int = 2048,
        temperature: float = 0.2,
    ) -> Any:
        if not self.has_key or self._client is None:
            log.warning("AI offline (no key) — returning stub for tier=%s", tier)
            return _offline_stub(tier, user)

        msg = self._client.messages.create(
            model=self.model_for(tier),
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        try:
            return _extract_json(text)
        except Exception:
            log.error("model returned non-JSON output: %s", text[:500])
            raise


def _offline_stub(tier: str, user: str) -> Any:
    """Deterministic stub so the system runs end-to-end without a key.
    Lets users set up the project, run the feed, and see the UI before
    they wire credentials."""
    if tier == "tagging":
        # Crude keyword-based suggestion so the wiring still demonstrates flow.
        keywords: list[str] = []
        for kw in ("ai", "nuclear", "smr", "copper", "glp", "robot", "chip", "ev"):
            if kw in user.lower():
                keywords.append(kw)
        return {"narratives": keywords or ["uncategorised"], "relevance": 0.3}
    if tier == "synthesis":
        return {
            "title": "Stub Narrative (set ANTHROPIC_API_KEY for real synthesis)",
            "one_liner": "Offline stub. Configure ANTHROPIC_API_KEY in .env to enable real AI synthesis.",
            "causal_chain": ["raw signal observed", "stub processing", "stub output"],
            "lifecycle_stage": "emerging",
            "ticker_map": {"main_trade": [], "second_derivative": [], "etf_proxy": [], "hk_mirror": []},
            "catalysts": [],
            "key_evidence": [],
            "counter_narrative": "",
            "keywords": ["stub"],
        }
    return {}


@lru_cache
def get_ai_client() -> AIClient:
    s = get_settings()
    return AIClient(
        api_key=s.anthropic_api_key,
        models={
            "tagging": s.model_tagging,
            "synthesis": s.model_synthesis,
            "premium": s.model_premium,
        },
    )

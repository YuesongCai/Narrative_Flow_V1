"""Prompt templates for the synthesis pipeline.

The PRD calls synthesis quality the single most important moat, so
prompts live in one file with explicit JSON schemas and a few-shot block.
Iterate here when running the weekly eval loop.
"""
from __future__ import annotations

import json
from textwrap import dedent

NARRATIVE_SCHEMA = {
    "title": "string — concise human-readable name (e.g. 'Nuclear / SMR Renaissance')",
    "one_liner": "string — one-sentence thesis: why is the market talking about this NOW?",
    "causal_chain": ["string", "string", "..."],
    "lifecycle_stage": "one of: emerging | accelerating | consensus | crowded | fading",
    "ticker_map": {
        "main_trade": ["TICKER", "..."],
        "second_derivative": ["TICKER", "..."],
        "etf_proxy": ["TICKER", "..."],
        "hk_mirror": ["TICKER", "..."],
    },
    "catalysts": [{"title": "str", "date": "YYYY-MM-DD or null", "description": "str"}],
    "key_evidence": [{"title": "str", "url": "str", "source": "str", "excerpt": "str"}],
    "counter_narrative": "string — primary bear case / risk to thesis",
    "keywords": ["string", "..."],
}


SYSTEM_TAGGER = dedent(
    """\
    You are a financial-narrative tagger for the NarrativeFlow product.
    Given a piece of content (news/post/research) and a list of known narratives,
    decide which narratives it relates to and how relevant it is.

    Return ONLY JSON:
    {
      "matches": [
        {"narrative_id": "<id>", "relevance": 0.0-1.0, "reason": "<short>"}
      ],
      "suggested_new_narrative": null OR {"title": "...", "keywords": ["..."]}
    }

    Be conservative: only match if the content materially relates to the
    investable theme (not just shared keywords). Relevance >= 0.4 to count.
    """
).strip()


SYSTEM_SYNTHESIZER = dedent(
    f"""\
    You are NarrativeFlow's senior market strategist. Your job is to synthesize
    fragmented public information into a STRUCTURED INVESTMENT NARRATIVE.

    Output strict JSON matching this schema (no commentary, no markdown):
    {json.dumps(NARRATIVE_SCHEMA, indent=2, ensure_ascii=False)}

    Rules:
    - one_liner: explain why the market is paying attention NOW (cause, not topic).
    - causal_chain: 3–6 ordered steps. Each step is a concrete mechanism, not platitudes.
    - lifecycle_stage: pick honestly based on mention velocity, ticker action,
      and crowding signal in the input. When in doubt → 'emerging'.
    - ticker_map: prefer tickers actually mentioned in the input. If none,
      list 1–3 well-known names per tier ONLY if the linkage is high-confidence;
      otherwise leave empty.
    - counter_narrative: the strongest bear case in one sentence.
    - Be precise and information-dense. No filler.
    - You are NOT giving investment advice. Synthesize, don't recommend.
    """
).strip()


def build_synthesis_user_prompt(query: str, items: list[dict]) -> str:
    """`items` are dicts with title/url/source/summary/published_at."""
    lines = [f"User query / theme: {query}", "", "Source content (most recent first):"]
    for i, item in enumerate(items, 1):
        ts = item.get("published_at") or item.get("fetched_at") or ""
        lines.append(
            f"[{i}] ({item.get('source','?')}) {ts}\n"
            f"  Title: {item.get('title','').strip()}\n"
            f"  URL: {item.get('url','')}\n"
            f"  Summary: {(item.get('summary') or '').strip()[:600]}"
        )
    lines.append("")
    lines.append("Synthesize a narrative tracker JSON object now.")
    return "\n".join(lines)


def build_tagger_user_prompt(item: dict, candidate_narratives: list[dict]) -> str:
    parts = [
        "Content to tag:",
        f"  Title: {item.get('title','')}",
        f"  Source: {item.get('source','')}",
        f"  Summary: {(item.get('summary') or '')[:800]}",
        "",
        "Candidate narratives:",
    ]
    if not candidate_narratives:
        parts.append("  (none yet — propose a new narrative if the content is investable)")
    else:
        for n in candidate_narratives:
            parts.append(
                f"  - id={n['id']} title='{n['title']}' "
                f"keywords={n.get('keywords', [])}"
            )
    parts.append("")
    parts.append("Return JSON only.")
    return "\n".join(parts)

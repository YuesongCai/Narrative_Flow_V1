from __future__ import annotations

import hashlib
import re
import unicodedata


def slugify(text: str, max_len: int = 80) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9一-鿿]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    return (text or "narrative")[:max_len]


def content_hash(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update((p or "").encode("utf-8", errors="ignore"))
        h.update(b"\x1e")
    return h.hexdigest()


_TOKEN_RE = re.compile(r"[A-Za-z0-9]+|[一-鿿]")


def tokenize(text: str) -> list[str]:
    """Crude bilingual tokenizer used for lightweight matching/dedup."""
    if not text:
        return []
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def detect_language(text: str) -> str:
    if not text:
        return "en"
    cn = sum(1 for ch in text if "一" <= ch <= "鿿")
    return "zh" if cn > max(8, len(text) * 0.1) else "en"

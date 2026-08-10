from __future__ import annotations

import re
from typing import Iterable


def approx_tokens(text: str) -> int:
    # rough heuristic ~4 chars/token
    return max(1, len(text) // 4)


def chunk_text(text: str, chunk_tokens: int = 400, overlap_ratio: float = 0.15) -> list[str]:
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    words = text.split(" ")
    # ~0.75 words per token heuristic
    size = max(50, int(chunk_tokens / 0.75))
    overlap = max(10, int(size * overlap_ratio))
    chunks: list[str] = []
    i = 0
    while i < len(words):
        part = words[i : i + size]
        chunks.append(" ".join(part))
        if i + size >= len(words):
            break
        i += size - overlap
    return chunks


def truncate_to_budget(parts: Iterable[str], budget_tokens: int) -> list[str]:
    out: list[str] = []
    used = 0
    for p in parts:
        t = approx_tokens(p)
        if used + t > budget_tokens:
            break
        out.append(p)
        used += t
    return out

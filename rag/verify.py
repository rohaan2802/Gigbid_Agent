"""Split proposal drafts into atomic claims and label support against evidence."""

from __future__ import annotations

import re
from typing import Any


def split_claims(draft: str) -> list[str]:
    # sentence-ish split; keep meaningful fragments
    parts = re.split(r"(?<=[.!?])\s+|\n+", draft.strip())
    claims = []
    for p in parts:
        p = p.strip().lstrip("-* ").strip()
        if len(p) < 25:
            continue
        if p.lower().startswith(("hi ", "hello", "best regards", "thanks")):
            continue
        claims.append(p)
    return claims


def _overlap_score(claim: str, text: str) -> float:
    ct = set(re.findall(r"[a-z0-9]+", claim.lower()))
    tt = set(re.findall(r"[a-z0-9]+", text.lower()))
    if not ct:
        return 0.0
    return len(ct & tt) / len(ct)


def verify_claims(draft: str, evidence: list[dict]) -> list[dict]:
    claims = split_claims(draft)
    results = []
    for claim in claims:
        best_id = None
        best = 0.0
        for ev in evidence:
            blob = f"{ev.get('title', '')} {ev.get('snippet', '')} {ev.get('text', '')}"
            score = _overlap_score(claim, blob)
            # numbers / metrics need stronger support
            if re.search(r"\d+%", claim) and not re.search(r"\d+%", blob):
                score *= 0.5
            if score > best:
                best = score
                best_id = ev.get("id") or ev.get("case_id")
        if best >= 0.35:
            label = "supported"
        elif best >= 0.18:
            label = "partly_supported"
        else:
            label = "unsupported"
        results.append(
            {
                "claim": claim,
                "label": label,
                "evidence_ids": [best_id] if best_id and label != "unsupported" else [],
                "note": f"overlap={best:.2f}",
            }
        )
    return results

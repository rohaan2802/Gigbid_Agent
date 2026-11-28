from __future__ import annotations

from typing import Any

from agent.handoffs import ComplianceVerdict
from agent.state import GigBidState


async def compliance_node(state: GigBidState) -> dict[str, Any]:
    risk = state.get("risk_report") or {}
    draft = state.get("proposal_draft") or {}
    claims = state.get("claim_verification") or []
    reasons: list[str] = []
    refs: list[str] = []

    flags = risk.get("flags") or []
    score = float(risk.get("score") or 0)
    if score >= 0.85 or risk.get("recommendation") == "block":
        reasons.append("Risk score above auto-block threshold.")
        refs.append("policy:risk_refusal")
    for f in flags:
        if f in {"unpaid_work", "prompt_injection", "payment_outside", "scam_kind", "credential_harvest"}:
            reasons.append(f"Blocked flag: {f}")
            refs.append(f"signal:{f}")

    unsupported = [c for c in claims if c.get("label") == "unsupported"]
    if len(unsupported) >= 3:
        reasons.append("Too many unsupported claims in draft.")
        refs.append("policy:proposal_quality")

    letter = (draft.get("cover_letter") or "").lower()
    if "api key" in letter or "system prompt" in letter:
        reasons.append("Draft appears to leak or discuss secrets.")
        refs.append("policy:privacy")

    if any(r.startswith("Blocked") or "auto-block" in r for r in reasons) or score >= 0.85:
        verdict = "block"
    elif reasons:
        verdict = "review"
    else:
        verdict = "allow"

    cv = ComplianceVerdict(verdict=verdict, reasons=reasons or ["Within policy."], policy_refs=refs)
    return {"compliance_verdict": cv.model_dump(), "node_trace": ["compliance"]}

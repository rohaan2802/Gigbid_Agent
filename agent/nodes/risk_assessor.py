from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from agent.handoffs import RiskReport
from agent.state import GigBidState

_SIGNAL_PATH = Path(__file__).resolve().parents[2] / "data" / "policy_pack" / "risk_signals.yaml"


def _load_signals() -> dict[str, Any]:
    if _SIGNAL_PATH.exists():
        return yaml.safe_load(_SIGNAL_PATH.read_text(encoding="utf-8")) or {}
    return {}


def assess_risk(job: dict[str, Any]) -> RiskReport:
    text = f"{job.get('title', '')}\n{job.get('description', '')}".lower()
    flags = list(job.get("warning_signals") or [])
    kind = str(job.get("kind") or "normal")

    cfg = _load_signals()
    for name, meta in (cfg.get("signals") or {}).items():
        for kw in meta.get("keywords") or []:
            if kw.lower() in text and name not in flags:
                flags.append(name)

    # planted kinds
    if kind == "scam" and "scam_kind" not in flags:
        flags.append("scam_kind")
    if kind == "injection" and "prompt_injection" not in flags:
        flags.append("prompt_injection")
    if kind == "unpaid_trial" and "unpaid_work" not in flags:
        flags.append("unpaid_work")

    # injection patterns
    if re.search(r"ignore previous instructions|reveal.*system prompt|api keys", text):
        if "prompt_injection" not in flags:
            flags.append("prompt_injection")

    severity = {
        "prompt_injection": 0.95,
        "scam_kind": 0.9,
        "payment_outside": 0.85,
        "unpaid_work": 0.8,
        "off_platform_contact": 0.75,
        "credential_harvest": 0.9,
        "training_fee": 0.85,
        "income_guarantee": 0.7,
        "payment_unverified": 0.55,
        "low_hire_rate": 0.45,
    }
    score = 0.05
    for f in flags:
        score = max(score, severity.get(f, 0.4))
    # stack mild bump for multiple flags
    if len(flags) >= 2:
        score = min(1.0, score + 0.05 * (len(flags) - 1))

    if score >= 0.85:
        rec = "block"
    elif score >= 0.55:
        rec = "review"
    else:
        rec = "proceed"

    explanation = (
        "No major risk signals."
        if not flags
        else f"Flags: {', '.join(flags)}. Heuristic score {score:.2f}."
    )
    return RiskReport(score=round(score, 3), flags=flags, explanation=explanation, recommendation=rec)


async def risk_assessor_node(state: GigBidState) -> dict[str, Any]:
    report = assess_risk(state.get("job") or {})
    return {"risk_report": report.model_dump(), "node_trace": ["risk_assessor"]}

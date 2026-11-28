from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from agent.state import GigBidState

_CFG = Path(__file__).resolve().parents[1] / "config.yaml"


def _thresholds() -> dict[str, float]:
    if _CFG.exists():
        data = yaml.safe_load(_CFG.read_text(encoding="utf-8")) or {}
        return data.get("thresholds") or {}
    return {"minimum_fit_score": 0.55, "maximum_risk_score": 0.70}


async def decision_node(state: GigBidState) -> dict[str, Any]:
    th = _thresholds()
    fit = float((state.get("fit_report") or {}).get("score") or 0)
    risk = float((state.get("risk_report") or {}).get("score") or 0)
    risk_rec = (state.get("risk_report") or {}).get("recommendation")

    min_fit = float(th.get("minimum_fit_score", 0.55))
    max_risk = float(th.get("maximum_risk_score", 0.70))

    if risk_rec == "block" or risk >= float(th.get("auto_block_risk", 0.85)):
        decision, reason = "skip", f"Risk too high ({risk:.2f})."
    elif risk >= max_risk:
        decision, reason = "review", f"Risk {risk:.2f} exceeds soft max {max_risk}."
    elif fit < min_fit:
        decision, reason = "skip", f"Fit {fit:.2f} below minimum {min_fit}."
    else:
        decision, reason = "bid", f"Fit {fit:.2f} and risk {risk:.2f} within thresholds."

    return {"decision": decision, "decision_reason": reason, "node_trace": ["route"]}

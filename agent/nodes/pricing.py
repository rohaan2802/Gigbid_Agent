from __future__ import annotations

from typing import Any

from agent.handoffs import PriceQuote
from agent.state import GigBidState


async def pricing_node(state: GigBidState) -> dict[str, Any]:
    job = state.get("job") or {}
    budget = job.get("budget") or {}
    fit = (state.get("fit_report") or {}).get("score", 0.5)
    lo = float(budget.get("min") or 0)
    hi = float(budget.get("max") or lo or 500)

    if hi <= 0 and lo <= 0:
        amount = 0.0
        rationale = "Budget missing or zero — likely unpaid; do not bid."
    else:
        # aim mid-low if fit strong, mid if medium
        frac = 0.45 if fit >= 0.7 else 0.55 if fit >= 0.5 else 0.65
        amount = round(lo + (hi - lo) * frac, 2)
        if amount <= 0:
            amount = hi or 400
        rationale = f"Quoted within client range [{lo}, {hi}] using fit={fit:.2f}."

    hours = None
    if budget.get("type") == "hourly":
        hours = 20.0
        amount = round((lo + hi) / 2 or 50, 2)

    quote = PriceQuote(
        amount=amount,
        currency=budget.get("currency", "USD"),
        rationale=rationale,
        hours_estimate=hours,
        connects_cost=int(job.get("connects_cost") or 0),
    )
    return {"price_quote": quote.model_dump(), "node_trace": ["pricing"]}

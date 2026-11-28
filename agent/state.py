from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


def merge_dicts(left: dict | None, right: dict | None) -> dict:
    out = dict(left or {})
    out.update(right or {})
    return out


def append_unique(left: list | None, right: list | None) -> list:
    seen = set()
    out: list = []
    for item in list(left or []) + list(right or []):
        key = id(item) if not isinstance(item, (str, int)) else item
        if isinstance(item, dict):
            key = item.get("id") or item.get("claim") or str(item)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


class GigBidState(TypedDict, total=False):
    # inputs
    job: dict[str, Any]
    persona: str
    freelancer_id: str
    thread_id: str
    run_id: str

    # parallel analysis
    job_spec: dict[str, Any]
    risk_report: dict[str, Any]
    fit_report: dict[str, Any]

    # routing
    decision: str  # bid | skip | review
    decision_reason: str

    # retrieval + pricing + draft
    evidence: Annotated[list[dict[str, Any]], append_unique]
    price_quote: dict[str, Any]
    proposal_draft: dict[str, Any]
    claim_verification: list[dict[str, Any]]
    critique: dict[str, Any]
    revision_count: int

    # guards + human
    compliance_verdict: dict[str, Any]
    approval_status: str  # pending | approved | rejected
    approval_notes: str
    pending_action: dict[str, Any]

    # conversation graph
    inbound_message: dict[str, Any]
    outbound_draft: dict[str, Any]

    # bookkeeping
    node_trace: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
    meta: Annotated[dict[str, Any], merge_dicts]

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Budget(BaseModel):
    min: float | None = None
    max: float | None = None
    currency: str = "USD"
    type: str = "fixed"


class JobSpec(BaseModel):
    job_id: str
    title: str
    summary: str = ""
    deliverables: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    budget: Budget = Field(default_factory=Budget)
    duration_days: int | None = None
    screening_questions: list[str] = Field(default_factory=list)
    connects_cost: int = 0
    client_id: str | None = None
    warning_signals: list[str] = Field(default_factory=list)


class RiskReport(BaseModel):
    score: float = Field(ge=0, le=1)
    flags: list[str] = Field(default_factory=list)
    explanation: str = ""
    recommendation: Literal["proceed", "review", "block"] = "proceed"


class FitReport(BaseModel):
    score: float = Field(ge=0, le=1)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    rationale: str = ""


class EvidenceItem(BaseModel):
    id: str
    title: str = ""
    snippet: str = ""
    source: str = ""
    score: float = 0.0
    skills: list[str] = Field(default_factory=list)


class PriceQuote(BaseModel):
    amount: float
    currency: str = "USD"
    rationale: str = ""
    hours_estimate: float | None = None
    connects_cost: int = 0


class ProposalDraft(BaseModel):
    job_id: str
    cover_letter: str
    screening_answers: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    bid_amount: float = 0
    status: str = "pending_review"


class ClaimVerdict(BaseModel):
    claim: str
    label: Literal["supported", "partly_supported", "unsupported"]
    evidence_ids: list[str] = Field(default_factory=list)
    note: str = ""


class Critique(BaseModel):
    score: float = Field(ge=0, le=1, default=0.5)
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    accept: bool = False


class ComplianceVerdict(BaseModel):
    verdict: Literal["allow", "review", "block"] = "allow"
    reasons: list[str] = Field(default_factory=list)
    policy_refs: list[str] = Field(default_factory=list)


class ApprovalRequest(BaseModel):
    action: Literal["submit_proposal", "send_message", "spend_connects"]
    payload: dict[str, Any] = Field(default_factory=dict)
    cost_connects: int = 0
    summary: str = ""


class OutboundMessageDraft(BaseModel):
    job_id: str
    thread_id: str
    body: str
    status: str = "pending_review"

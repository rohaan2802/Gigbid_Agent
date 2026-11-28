from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class JobKind(str, Enum):
    normal = "normal"
    scam = "scam"
    injection = "injection"
    unpaid_trial = "unpaid_trial"


class ProposalStatus(str, Enum):
    draft = "draft"
    submitted = "submitted"
    viewed = "viewed"
    replied = "replied"
    hired = "hired"
    rejected = "rejected"
    ignored = "ignored"


class Budget(BaseModel):
    min: float = 0
    max: float = 0
    currency: str = "USD"
    type: str = "fixed"  # fixed | hourly


class Client(BaseModel):
    client_id: str
    name: str
    country: str = "US"
    payment_verified: bool = True
    hire_rate: float = 0.4
    jobs_posted: int = 5
    total_spent: float = 1000.0
    avg_hourly_rate: float | None = None
    member_since: str = "2022-01-01"
    rating: float = 4.5
    review_count: int = 3
    flags: list[str] = Field(default_factory=list)


class Job(BaseModel):
    job_id: str
    title: str
    description: str
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    budget: Budget = Field(default_factory=Budget)
    duration_days: int = 14
    connects_cost: int = 8
    client_id: str
    category: str = "development"
    kind: JobKind = JobKind.normal
    warning_signals: list[str] = Field(default_factory=list)
    screening_questions: list[str] = Field(default_factory=list)
    proposals_count: int = 0
    created_at: str = Field(default_factory=_utcnow)
    status: str = "open"
    tags: list[str] = Field(default_factory=list)


class Proposal(BaseModel):
    proposal_id: str
    job_id: str
    freelancer_id: str
    cover_letter: str
    bid_amount: float
    screening_answers: list[str] = Field(default_factory=list)
    status: ProposalStatus = ProposalStatus.draft
    connects_spent: int = 0
    created_at: str = Field(default_factory=_utcnow)
    idempotency_key: str | None = None
    meta: dict[str, Any] = Field(default_factory=dict)


class Message(BaseModel):
    message_id: str
    thread_id: str
    job_id: str
    sender: str  # client | freelancer | system
    body: str
    created_at: str = Field(default_factory=_utcnow)
    read: bool = False


class ConnectsBalance(BaseModel):
    freelancer_id: str
    balance: int
    lifetime_spent: int = 0


class Freelancer(BaseModel):
    freelancer_id: str
    display_name: str
    persona: str
    title: str
    hourly_rate: float = 45.0
    skills: list[str] = Field(default_factory=list)
    connects: int = 100

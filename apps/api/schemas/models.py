from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    display_name: str | None = None
    persona: str = "ai_ml_engineer"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    persona: str
    display_name: str


class UserOut(BaseModel):
    email: str
    persona: str
    display_name: str
    freelancer_id: str
    role: str | None = None
    onboarded: bool | None = True



class RunBidRequest(BaseModel):
    job_id: str | None = None
    job: dict[str, Any] | None = None
    persona: str | None = None


class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool
    notes: str = ""
    submit: bool = False  # if true, actually call marketplace after approve


class MessageReplyRequest(BaseModel):
    job_id: str
    thread_id: str | None = None
    body: str | None = None  # optional inbound; if omitted, use stored
    inbound_body: str = ""


class SettingsUpdate(BaseModel):
    persona: str | None = None
    rag_variant: str | None = None
    model_profile: str | None = None
    max_proposals_per_day: int | None = None


class PortfolioGithubRequest(BaseModel):
    github_login: str
    max_repos: int = Field(default=8, ge=1, le=30)

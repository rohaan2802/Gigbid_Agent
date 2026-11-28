"""GigSim FastAPI marketplace — bearer auth, rate limits, occasional errors."""

from __future__ import annotations

import os
import random
import time
import uuid
from collections import defaultdict, deque
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from gigsim.models import Message, Proposal, ProposalStatus
from gigsim.seed import run_seed
from gigsim.store import STORE

API_TOKEN = os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
MAX_RPM = int(os.getenv("GIGSIM_MAX_RPM", "60"))
ERROR_RATE = float(os.getenv("GIGSIM_ERROR_RATE", "0.03"))
RNG = random.Random()

app = FastAPI(title="GigSim Marketplace", version="0.1.0", description="Local freelance marketplace simulator")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate(token: str) -> None:
    now = time.time()
    bucket = _rate_buckets[token]
    while bucket and now - bucket[0] > 60:
        bucket.popleft()
    if len(bucket) >= MAX_RPM:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    bucket.append(now)


def _maybe_glitch() -> None:
    if RNG.random() < ERROR_RATE:
        raise HTTPException(status_code=503, detail="Temporary marketplace outage (simulated)")


async def require_auth(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    token = authorization.split(" ", 1)[1].strip()
    if token != API_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")
    _check_rate(token)
    _maybe_glitch()
    return token


@app.on_event("startup")
def _startup() -> None:
    if not STORE.load():
        run_seed(force=True)
    else:
        # ensure at least some jobs exist
        if len(STORE.jobs) < 50:
            run_seed(force=True)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "gigsim",
        "jobs": len(STORE.jobs),
        "clients": len(STORE.clients),
    }


@app.get("/v1/jobs")
async def search_jobs(
    q: str | None = None,
    skill: str | None = None,
    category: str | None = None,
    kind: str | None = None,
    min_budget: float | None = None,
    limit: int = Query(default=25, le=100),
    offset: int = 0,
    _token: str = Depends(require_auth),
):
    results = list(STORE.jobs.values())
    if q:
        ql = q.lower()
        results = [
            j
            for j in results
            if ql in j.title.lower() or ql in j.description.lower() or any(ql in s.lower() for s in j.required_skills)
        ]
    if skill:
        sl = skill.lower()
        results = [j for j in results if any(sl in s.lower() for s in j.required_skills + j.preferred_skills)]
    if category:
        results = [j for j in results if j.category.lower() == category.lower()]
    if kind:
        results = [j for j in results if j.kind.value == kind]
    if min_budget is not None:
        results = [j for j in results if j.budget.max >= min_budget]
    results.sort(key=lambda j: j.created_at, reverse=True)
    page = results[offset : offset + limit]
    return {
        "total": len(results),
        "offset": offset,
        "limit": limit,
        "jobs": [j.model_dump() for j in page],
    }


@app.get("/v1/jobs/{job_id}")
async def get_job(job_id: str, _token: str = Depends(require_auth)):
    job = STORE.jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    client = STORE.clients.get(job.client_id)
    return {"job": job.model_dump(), "client": client.model_dump() if client else None}


@app.get("/v1/clients/{client_id}")
async def get_client(client_id: str, _token: str = Depends(require_auth)):
    client = STORE.clients.get(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    history_jobs = [j.model_dump() for j in STORE.jobs.values() if j.client_id == client_id][:20]
    return {"client": client.model_dump(), "recent_jobs": history_jobs}


@app.get("/v1/freelancers/{freelancer_id}/connects")
async def get_connects(freelancer_id: str, _token: str = Depends(require_auth)):
    bal = STORE.connects.get(freelancer_id)
    if not bal:
        raise HTTPException(status_code=404, detail="Freelancer not found")
    return bal.model_dump()


class ProposalCreate(BaseModel):
    job_id: str
    freelancer_id: str = "fl-ai-ml"
    cover_letter: str
    bid_amount: float
    screening_answers: list[str] = Field(default_factory=list)
    dry_run: bool = False
    idempotency_key: str | None = None


@app.post("/v1/proposals")
async def create_proposal(
    body: ProposalCreate,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    _token: str = Depends(require_auth),
):
    key = body.idempotency_key or idempotency_key
    if key and key in STORE.idempotency:
        existing = STORE.proposals[STORE.idempotency[key]]
        return {"proposal": existing.model_dump(), "idempotent_replay": True}

    job = STORE.jobs.get(body.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    bal = STORE.connects.get(body.freelancer_id)
    if not bal:
        raise HTTPException(status_code=404, detail="Freelancer not found")

    cost = job.connects_cost
    if body.dry_run:
        return {
            "dry_run": True,
            "would_spend_connects": cost,
            "balance_after": bal.balance - cost,
            "job_id": body.job_id,
        }

    if bal.balance < cost:
        raise HTTPException(status_code=402, detail="Insufficient connects")

    pid = f"prop-{uuid.uuid4().hex[:10]}"
    proposal = Proposal(
        proposal_id=pid,
        job_id=body.job_id,
        freelancer_id=body.freelancer_id,
        cover_letter=body.cover_letter,
        bid_amount=body.bid_amount,
        screening_answers=body.screening_answers,
        status=ProposalStatus.submitted,
        connects_spent=cost,
        idempotency_key=key,
    )
    bal.balance -= cost
    bal.lifetime_spent += cost
    job.proposals_count += 1
    STORE.proposals[pid] = proposal
    if key:
        STORE.idempotency[key] = pid
    STORE.audit_log.append(
        {
            "action": "create_proposal",
            "proposal_id": pid,
            "job_id": body.job_id,
            "connects": cost,
            "ip": request.client.host if request.client else None,
        }
    )
    STORE.save()
    return {"proposal": proposal.model_dump(), "connects_remaining": bal.balance}


@app.get("/v1/proposals")
async def list_proposals(
    freelancer_id: str | None = None,
    job_id: str | None = None,
    _token: str = Depends(require_auth),
):
    items = list(STORE.proposals.values())
    if freelancer_id:
        items = [p for p in items if p.freelancer_id == freelancer_id]
    if job_id:
        items = [p for p in items if p.job_id == job_id]
    return {"proposals": [p.model_dump() for p in items]}


@app.get("/v1/proposals/{proposal_id}")
async def get_proposal(proposal_id: str, _token: str = Depends(require_auth)):
    p = STORE.proposals.get(proposal_id)
    if not p:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return p.model_dump()


class MessageCreate(BaseModel):
    job_id: str
    thread_id: str | None = None
    sender: str = "freelancer"
    body: str
    dry_run: bool = False


@app.post("/v1/messages")
async def send_message(body: MessageCreate, _token: str = Depends(require_auth)):
    if body.job_id not in STORE.jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    if body.dry_run:
        return {"dry_run": True, "would_send": body.model_dump()}
    mid = f"msg-{uuid.uuid4().hex[:10]}"
    msg = Message(
        message_id=mid,
        thread_id=body.thread_id or f"thread-{body.job_id}",
        job_id=body.job_id,
        sender=body.sender,
        body=body.body,
    )
    STORE.messages[mid] = msg
    STORE.audit_log.append({"action": "send_message", "message_id": mid, "job_id": body.job_id})
    STORE.save()
    return msg.model_dump()


@app.get("/v1/messages")
async def list_messages(job_id: str | None = None, _token: str = Depends(require_auth)):
    items = list(STORE.messages.values())
    if job_id:
        items = [m for m in items if m.job_id == job_id]
    items.sort(key=lambda m: m.created_at)
    return {"messages": [m.model_dump() for m in items]}


@app.get("/v1/freelancers")
async def list_freelancers(_token: str = Depends(require_auth)):
    return {"freelancers": [f.model_dump() for f in STORE.freelancers.values()]}


@app.get("/v1/audit")
async def audit(_token: str = Depends(require_auth)):
    return {"audit": STORE.audit_log[-200:]}


@app.post("/v1/admin/reseed")
async def reseed(_token: str = Depends(require_auth)):
    result = run_seed(force=True)
    return result


def run() -> None:
    import uvicorn

    uvicorn.run("gigsim.app:app", host="0.0.0.0", port=int(os.getenv("GIGSIM_PORT", "8081")), reload=True)


if __name__ == "__main__":
    run()

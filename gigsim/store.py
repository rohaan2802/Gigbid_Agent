"""In-memory + optional JSON persistence for GigSim."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from gigsim.models import Client, ConnectsBalance, Freelancer, Job, Message, Proposal


class GigSimStore:
    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or Path(__file__).resolve().parent / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.jobs: dict[str, Job] = {}
        self.clients: dict[str, Client] = {}
        self.proposals: dict[str, Proposal] = {}
        self.messages: dict[str, Message] = {}
        self.freelancers: dict[str, Freelancer] = {}
        self.connects: dict[str, ConnectsBalance] = {}
        self.idempotency: dict[str, str] = {}  # key -> proposal_id
        self.request_log: list[dict[str, Any]] = []
        self.audit_log: list[dict[str, Any]] = []

    def snapshot_path(self) -> Path:
        return self.data_dir / "snapshot.json"

    def save(self) -> None:
        with self._lock:
            payload = {
                "jobs": {k: v.model_dump() for k, v in self.jobs.items()},
                "clients": {k: v.model_dump() for k, v in self.clients.items()},
                "proposals": {k: v.model_dump() for k, v in self.proposals.items()},
                "messages": {k: v.model_dump() for k, v in self.messages.items()},
                "freelancers": {k: v.model_dump() for k, v in self.freelancers.items()},
                "connects": {k: v.model_dump() for k, v in self.connects.items()},
                "idempotency": self.idempotency,
            }
            self.snapshot_path().write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> bool:
        path = self.snapshot_path()
        if not path.exists():
            return False
        raw = json.loads(path.read_text(encoding="utf-8"))
        with self._lock:
            self.jobs = {k: Job.model_validate(v) for k, v in raw.get("jobs", {}).items()}
            self.clients = {k: Client.model_validate(v) for k, v in raw.get("clients", {}).items()}
            self.proposals = {
                k: Proposal.model_validate(v) for k, v in raw.get("proposals", {}).items()
            }
            self.messages = {
                k: Message.model_validate(v) for k, v in raw.get("messages", {}).items()
            }
            self.freelancers = {
                k: Freelancer.model_validate(v) for k, v in raw.get("freelancers", {}).items()
            }
            self.connects = {
                k: ConnectsBalance.model_validate(v) for k, v in raw.get("connects", {}).items()
            }
            self.idempotency = dict(raw.get("idempotency", {}))
        return True


STORE = GigSimStore()

from __future__ import annotations

import os
from typing import Any

import httpx


class GigSimAdapter:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
    ):
        self.base_url = (base_url or os.getenv("GIGSIM_BASE_URL", "http://127.0.0.1:8081")).rstrip("/")
        self.token = token or os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
        # Prefer in-process STORE (Render single-service + local API fallback).
        # Set GIGSIM_PREFER_HTTP=1 only when you intentionally want remote GigSim.
        self.prefer_http = os.getenv("GIGSIM_PREFER_HTTP", "").strip().lower() in {
            "1",
            "true",
            "yes",
        }

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        h = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        if idempotency_key:
            h["Idempotency-Key"] = idempotency_key
        return h

    def _local_store(self):
        from gigsim.bootstrap import ensure_gigsim_ready
        from gigsim.store import STORE

        ensure_gigsim_ready()
        return STORE

    def _job_dict(self, job: Any) -> dict[str, Any]:
        if hasattr(job, "model_dump"):
            return job.model_dump()
        if isinstance(job, dict):
            return job
        return dict(job)

    def _http_looks_local(self) -> bool:
        u = (self.base_url or "").lower()
        return "127.0.0.1" in u or "localhost" in u

    async def search_jobs(self, query: str, **filters: Any) -> list[dict[str, Any]]:
        # Render: STORE-first so Inbox matches local demo depth.
        if not self.prefer_http:
            local = self._search_local(query, **filters)
            if local:
                return local
        params: dict[str, Any] = {"q": query, "limit": filters.get("limit", 40)}
        for key in ("skill", "category", "kind", "min_budget", "offset"):
            if key in filters and filters[key] is not None:
                params[key] = filters[key]
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self.base_url}/v1/jobs", params=params, headers=self._headers()
                )
                resp.raise_for_status()
                return resp.json().get("jobs", [])
        except Exception:
            return self._search_local(query, **filters)

    def _search_local(self, query: str, **filters: Any) -> list[dict[str, Any]]:
        store = self._local_store()
        q = (query or "").strip().lower()
        limit = int(filters.get("limit") or 40)
        skill = (filters.get("skill") or "").lower() or None
        kind = filters.get("kind")
        out: list[dict[str, Any]] = []
        for job in store.jobs.values():
            d = self._job_dict(job)
            blob = f"{d.get('title', '')} {d.get('description', '')}".lower()
            if q and q not in blob and not any(q in str(s).lower() for s in d.get("required_skills") or []):
                continue
            if skill and skill not in " ".join(d.get("required_skills") or []).lower():
                continue
            if kind and str(d.get("kind")) != str(kind):
                continue
            out.append(d)
            if len(out) >= limit:
                break
        if not out and not q and not kind:
            for job in list(store.jobs.values())[:limit]:
                out.append(self._job_dict(job))
        return out

    async def get_job(self, job_id: str) -> dict[str, Any]:
        from agent.adapters.demo_jobs import demo_job_as_marketplace

        if not self.prefer_http:
            store = self._local_store()
            job = store.jobs.get(job_id)
            if job:
                d = self._job_dict(job)
                client = store.clients.get(d.get("client_id")) if hasattr(store, "clients") else None
                if not client and isinstance(d.get("client"), dict):
                    client = d["client"]
                return {"job": d, "client": self._job_dict(client) if client else None}
            demo = demo_job_as_marketplace(job_id)
            if demo:
                return demo

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self.base_url}/v1/jobs/{job_id}", headers=self._headers()
                )
                resp.raise_for_status()
                return resp.json()
        except Exception:
            store = self._local_store()
            job = store.jobs.get(job_id)
            if job:
                d = self._job_dict(job)
                client = store.clients.get(d.get("client_id")) if hasattr(store, "clients") else None
                if not client and isinstance(d.get("client"), dict):
                    client = d["client"]
                return {"job": d, "client": self._job_dict(client) if client else None}
            demo = demo_job_as_marketplace(job_id)
            if demo:
                return demo
            raise KeyError(f"job not found: {job_id}") from None

    async def get_client_history(self, client_id: str) -> dict[str, Any]:
        if not self.prefer_http:
            store = self._local_store()
            clients = getattr(store, "clients", {}) or {}
            c = clients.get(client_id)
            if c:
                return self._job_dict(c)

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self.base_url}/v1/clients/{client_id}", headers=self._headers()
                )
                resp.raise_for_status()
                return resp.json()
        except Exception:
            store = self._local_store()
            clients = getattr(store, "clients", {}) or {}
            c = clients.get(client_id)
            if not c:
                return {"client_id": client_id, "history": []}
            return self._job_dict(c)

    async def get_connects_balance(self, freelancer_id: str) -> dict[str, Any]:
        if not self.prefer_http:
            store = self._local_store()
            bal = (getattr(store, "connects", {}) or {}).get(freelancer_id)
            if bal:
                d = self._job_dict(bal)
                return {
                    "freelancer_id": freelancer_id,
                    "connects": d.get("balance", 50),
                    "source": "local_store",
                }

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self.base_url}/v1/freelancers/{freelancer_id}/connects",
                    headers=self._headers(),
                )
                resp.raise_for_status()
                return resp.json()
        except Exception:
            return {"freelancer_id": freelancer_id, "connects": 50, "source": "local_fallback"}

    async def create_proposal(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        body = {**payload, "dry_run": dry_run, "idempotency_key": idempotency_key}
        if self.prefer_http or not self._http_looks_local():
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        f"{self.base_url}/v1/proposals",
                        json=body,
                        headers=self._headers(idempotency_key),
                    )
                    resp.raise_for_status()
                    return resp.json()
            except Exception:
                pass
        return {
            "ok": True,
            "dry_run": dry_run,
            "idempotency_key": idempotency_key,
            "proposal_id": f"local-{idempotency_key[:12]}",
            "status": "queued" if not dry_run else "dry_run",
            "source": "local_fallback",
        }

    async def send_message(
        self,
        payload: dict[str, Any],
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        body = {**payload, "dry_run": dry_run}
        if self.prefer_http or not self._http_looks_local():
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        f"{self.base_url}/v1/messages",
                        json=body,
                        headers=self._headers(),
                    )
                    resp.raise_for_status()
                    return resp.json()
            except Exception:
                pass
        return {
            "ok": True,
            "dry_run": dry_run,
            "message_id": "local-msg",
            "status": "queued" if not dry_run else "dry_run",
            "source": "local_fallback",
        }

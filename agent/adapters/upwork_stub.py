"""Upwork marketplace port.

Live Upwork GraphQL/OAuth is not wired (needs client app + user consent).
For demos, `UpworkDemoAdapter` reuses GigSim data behind the same port surface
and tags responses as `marketplace=upwork` so Settings / dry-run previews look real.
"""

from __future__ import annotations

from typing import Any

from agent.adapters.gigsim_adapter import GigSimAdapter


class UpworkStubAdapter:
    """Hard stub — raises until OAuth credentials exist."""

    async def search_jobs(self, query: str, **filters: Any) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "Live Upwork API is not configured. Use MARKETPLACE_MODE=upwork_demo "
            "for a GigSim-backed demo connector, or MARKETPLACE_MODE=gigsim."
        )

    async def get_job(self, job_id: str) -> dict[str, Any]:
        raise NotImplementedError("Live Upwork API is not configured.")

    async def get_client_history(self, client_id: str) -> dict[str, Any]:
        raise NotImplementedError("Live Upwork API is not configured.")

    async def get_connects_balance(self, freelancer_id: str) -> dict[str, Any]:
        raise NotImplementedError("Live Upwork API is not configured.")

    async def create_proposal(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        raise NotImplementedError("Live Upwork API is not configured.")

    async def send_message(
        self,
        payload: dict[str, Any],
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        raise NotImplementedError("Live Upwork API is not configured.")


class UpworkDemoAdapter:
    """Demo connector: same jobs as GigSim, labeled as Upwork (dry-run safe)."""

    def __init__(self) -> None:
        self._inner = GigSimAdapter()
        self.marketplace = "upwork"

    def _tag_job(self, job: dict[str, Any]) -> dict[str, Any]:
        return {**job, "marketplace": "upwork", "source_label": "Upwork (demo connector)"}

    async def search_jobs(self, query: str, **filters: Any) -> list[dict[str, Any]]:
        jobs = await self._inner.search_jobs(query, **filters)
        return [self._tag_job(j) for j in jobs]

    async def get_job(self, job_id: str) -> dict[str, Any]:
        detail = await self._inner.get_job(job_id)
        job = detail.get("job") or detail
        tagged = self._tag_job(job if isinstance(job, dict) else dict(job))
        return {**detail, "job": tagged, "marketplace": "upwork"}

    async def get_client_history(self, client_id: str) -> dict[str, Any]:
        hist = await self._inner.get_client_history(client_id)
        return {**hist, "marketplace": "upwork"}

    async def get_connects_balance(self, freelancer_id: str) -> dict[str, Any]:
        bal = await self._inner.get_connects_balance(freelancer_id)
        return {**bal, "marketplace": "upwork", "note": "Demo balance via GigSim port"}

    async def create_proposal(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        # Always dry-run for Upwork demo — never hit a real Upwork write API.
        result = await self._inner.create_proposal(
            payload, idempotency_key=idempotency_key, dry_run=True
        )
        return {
            **result,
            "dry_run": True,
            "marketplace": "upwork",
            "note": "Upwork demo connector — proposal stays local until live OAuth is configured.",
        }

    async def send_message(
        self,
        payload: dict[str, Any],
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        result = await self._inner.send_message(payload, dry_run=True)
        return {
            **result,
            "dry_run": True,
            "marketplace": "upwork",
            "note": "Upwork demo connector — message queued locally only.",
        }

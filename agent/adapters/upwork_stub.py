"""Stub Upwork adapter — documents the live path without calling Upwork."""

from __future__ import annotations

from typing import Any


class UpworkStubAdapter:
    """Placeholder for a future OAuth Upwork integration."""

    async def search_jobs(self, query: str, **filters: Any) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "Upwork live mode is not enabled. Set MARKETPLACE_MODE=gigsim for demos."
        )

    async def get_job(self, job_id: str) -> dict[str, Any]:
        raise NotImplementedError("Upwork live mode is not enabled.")

    async def get_client_history(self, client_id: str) -> dict[str, Any]:
        raise NotImplementedError("Upwork live mode is not enabled.")

    async def get_connects_balance(self, freelancer_id: str) -> dict[str, Any]:
        raise NotImplementedError("Upwork live mode is not enabled.")

    async def create_proposal(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        raise NotImplementedError("Upwork live mode is not enabled.")

    async def send_message(
        self,
        payload: dict[str, Any],
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        raise NotImplementedError("Upwork live mode is not enabled.")

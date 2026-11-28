from __future__ import annotations

from typing import Any, Protocol


class MarketplacePort(Protocol):
    async def search_jobs(self, query: str, **filters: Any) -> list[dict[str, Any]]: ...

    async def get_job(self, job_id: str) -> dict[str, Any]: ...

    async def get_client_history(self, client_id: str) -> dict[str, Any]: ...

    async def get_connects_balance(self, freelancer_id: str) -> dict[str, Any]: ...

    async def create_proposal(
        self,
        payload: dict[str, Any],
        *,
        idempotency_key: str,
        dry_run: bool = False,
    ) -> dict[str, Any]: ...

    async def send_message(
        self,
        payload: dict[str, Any],
        *,
        dry_run: bool = False,
    ) -> dict[str, Any]: ...

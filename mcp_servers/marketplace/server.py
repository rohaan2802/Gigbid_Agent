"""Marketplace MCP — read tools + write tools with dry_run and idempotency."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mcp_servers.marketplace import handlers

mcp = FastMCP("gigbid-marketplace")


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True})
async def search_jobs(query: str, limit: int = 20, skill: str | None = None) -> dict:
    return await handlers.search_jobs(query, limit=limit, skill=skill)


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True})
async def get_job(job_id: str) -> dict:
    return await handlers.get_job(job_id)


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True})
async def get_connects(freelancer_id: str = "fl-ai-ml") -> dict:
    return await handlers.get_connects(freelancer_id)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": True})
async def create_proposal_draft(
    job_id: str,
    cover_letter: str,
    bid_amount: float,
    freelancer_id: str = "fl-ai-ml",
    idempotency_key: str | None = None,
    dry_run: bool = True,
) -> dict:
    """Create/submit a proposal. Defaults to dry_run=True."""
    return await handlers.create_proposal_draft(
        job_id=job_id,
        cover_letter=cover_letter,
        bid_amount=bid_amount,
        freelancer_id=freelancer_id,
        idempotency_key=idempotency_key,
        dry_run=dry_run,
    )


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False, "openWorldHint": True})
async def send_message(job_id: str, body: str, thread_id: str | None = None, dry_run: bool = True) -> dict:
    return await handlers.send_message(job_id, body, thread_id=thread_id, dry_run=dry_run)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()

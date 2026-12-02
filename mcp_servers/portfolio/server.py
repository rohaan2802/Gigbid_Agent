"""Portfolio MCP server — evidence search, case studies, X3 GitHub builder."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mcp_servers.portfolio import handlers

mcp = FastMCP("gigbid-portfolio")


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
async def search_evidence(requirement: str, k: int = 5, persona: str = "ai_ml_engineer") -> dict:
    """Search portfolio evidence for a job requirement."""
    return await handlers.search_evidence(requirement, k=k, filters={"persona": persona})


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
async def get_case_study(case_id: str, persona: str = "ai_ml_engineer") -> dict:
    """Fetch a full case study by id."""
    return await handlers.get_case_study(case_id, persona=persona)


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
async def list_skills(persona: str = "ai_ml_engineer") -> dict:
    """List skills covered by the persona corpus."""
    return await handlers.list_skills(persona=persona)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": True})
async def github_to_case_studies(github_login: str, max_repos: int = 8) -> dict:
    """X3: turn a GitHub account's public repos into case-study drafts."""
    return await handlers.github_to_case_studies(github_login, max_repos=max_repos)


@mcp.resource("portfolio://persona/{persona}/cv")
def persona_cv(persona: str) -> str:
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "data" / "personas" / persona / "cv.md"
    return path.read_text(encoding="utf-8") if path.exists() else "Not found"


@mcp.prompt()
def bid_evidence_prompt(job_title: str, skills: str) -> str:
    return (
        f"Find the best case studies for a job titled '{job_title}' "
        f"requiring: {skills}. Prefer quantified outcomes."
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()

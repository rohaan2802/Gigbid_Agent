from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from mcp_servers.common import audit
from rag.retriever import get_retriever

ROOT = Path(__file__).resolve().parents[2]
PERSONAS = ROOT / "data" / "personas"


async def search_evidence(requirement: str, k: int = 5, filters: dict | None = None) -> dict[str, Any]:
    filters = filters or {}
    persona = filters.get("persona") or "ai_ml_engineer"
    variant = filters.get("variant")
    retriever = get_retriever(persona=persona, variant=variant)
    hits = retriever.search(requirement, k=k)
    return {"evidence": hits, "persona": persona, "k": k}


async def get_case_study(case_id: str, persona: str = "ai_ml_engineer") -> dict[str, Any]:
    path = PERSONAS / persona / "case_studies" / f"{case_id}.md"
    if not path.exists():
        # try any persona
        for p in PERSONAS.iterdir():
            candidate = p / "case_studies" / f"{case_id}.md"
            if candidate.exists():
                path = candidate
                persona = p.name
                break
    if not path.exists():
        return {"error": "not_found", "case_id": case_id}
    meta_path = PERSONAS / persona / "case_studies.json"
    meta = {}
    if meta_path.exists():
        for c in json.loads(meta_path.read_text(encoding="utf-8")):
            if c.get("id") == case_id:
                meta = c
                break
    return {
        "case_id": case_id,
        "persona": persona,
        "markdown": path.read_text(encoding="utf-8"),
        "meta": meta,
    }


async def list_skills(persona: str = "ai_ml_engineer") -> dict[str, Any]:
    meta_path = PERSONAS / persona / "case_studies.json"
    skills: set[str] = set()
    if meta_path.exists():
        for c in json.loads(meta_path.read_text(encoding="utf-8")):
            skills.update(c.get("skills") or [])
    cv = PERSONAS / persona / "cv.md"
    return {"persona": persona, "skills": sorted(skills), "cv_exists": cv.exists()}


async def github_to_case_studies(github_login: str, max_repos: int = 8) -> dict[str, Any]:
    """X3 Portfolio builder — public repos + README → draft case studies (no private access)."""
    import base64

    import httpx

    cases = []
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "GigBid-X3",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    # Unauthenticated GitHub API = ~60 req/hr → 403 rate limit. Token raises quota.
    token = (
        os.getenv("GITHUB_TOKEN")
        or os.getenv("GH_TOKEN")
        or os.getenv("GITHUB_API_TOKEN")
        or ""
    ).strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        async with httpx.AsyncClient(timeout=25.0, headers=headers) as client:
            resp = await client.get(
                f"https://api.github.com/users/{github_login}/repos",
                params={"sort": "updated", "per_page": max_repos},
            )
            if resp.status_code == 404:
                return {"error": "user_not_found", "github_login": github_login}
            if resp.status_code == 403:
                return {
                    "error": (
                        "GitHub rate limit (403). Set GITHUB_TOKEN (or GH_TOKEN) in env / Render, "
                        "wait ~1 hour, then retry."
                    ),
                    "github_login": github_login,
                    "cases": [],
                }
            resp.raise_for_status()
            repos = resp.json()
            for repo in repos:
                if repo.get("fork"):
                    continue
                name = repo.get("name")
                desc = repo.get("description") or "No description provided."
                lang = repo.get("language") or "Unknown"
                stars = repo.get("stargazers_count") or 0
                topics = repo.get("topics") or []
                readme_excerpt = ""
                # Pull README (verified against repo contents — assignment X3)
                try:
                    rm = await client.get(
                        f"https://api.github.com/repos/{github_login}/{name}/readme"
                    )
                    if rm.status_code == 200:
                        payload = rm.json()
                        raw = base64.b64decode(payload.get("content") or "").decode(
                            "utf-8", errors="replace"
                        )
                        readme_excerpt = raw.strip()[:1800]
                except Exception:  # noqa: BLE001
                    readme_excerpt = ""

                skills = [lang] if lang != "Unknown" else []
                for t in topics[:5]:
                    if t not in skills:
                        skills.append(t)

                case_id = f"gh-{github_login}-{name}"[:60].replace("/", "-")
                md = (
                    f"# {name}\n\n"
                    f"**Source:** GitHub `{github_login}/{name}`  \n"
                    f"**Language:** {lang} · **Stars:** {stars}\n\n"
                    f"## Summary\n{desc}\n\n"
                )
                if readme_excerpt:
                    md += f"## README (excerpt, verified from repo)\n\n```\n{readme_excerpt}\n```\n\n"
                else:
                    md += "## README\nNot found on default branch.\n\n"
                md += (
                    f"## URL\n{repo.get('html_url')}\n\n"
                    f"## Notes\nAuto-generated by GigBid X3. Edit before treating as ground-truth bid evidence.\n"
                )
                cases.append(
                    {
                        "id": case_id,
                        "title": name,
                        "skills": skills,
                        "markdown": md,
                        "html_url": repo.get("html_url"),
                        "stars": stars,
                        "has_readme": bool(readme_excerpt),
                    }
                )
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc), "github_login": github_login, "cases": []}

    out_dir = PERSONAS / "_github" / github_login / "case_studies"
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = []
    for c in cases:
        (out_dir / f"{c['id']}.md").write_text(c["markdown"], encoding="utf-8")
        meta.append(
            {
                "id": c["id"],
                "title": c["title"],
                "skills": c["skills"],
                "impact": f"GitHub project ({c['stars']}★)"
                + (" · README verified" if c.get("has_readme") else ""),
                "path": f"case_studies/{c['id']}.md",
            }
        )
    (out_dir.parent / "case_studies.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (out_dir.parent / "profile.json").write_text(
        json.dumps(
            {
                "persona": f"github:{github_login}",
                "github_login": github_login,
                "case_study_count": len(meta),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    # Make searchable via RAG under a virtual persona path alias
    try:
        from rag.ingest.loaders import ingest_persona_path

        ingest_persona_path(out_dir.parent, persona_id=f"github_{github_login}")
    except Exception:  # noqa: BLE001
        pass
    return {"github_login": github_login, "cases": meta, "saved_to": str(out_dir.parent)}


async def dispatch(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        if tool == "search_evidence":
            result = await search_evidence(**arguments)
        elif tool == "get_case_study":
            result = await get_case_study(**arguments)
        elif tool == "list_skills":
            result = await list_skills(**arguments)
        elif tool == "github_to_case_studies":
            result = await github_to_case_studies(**arguments)
        else:
            result = {"error": f"unknown tool {tool}"}
        audit("portfolio", tool, arguments, result)
        return result
    except Exception as exc:  # noqa: BLE001
        audit("portfolio", tool, arguments, error=str(exc))
        return {"error": str(exc)}

import os

from fastapi import APIRouter

from apps.api.auth import CurrentUser, USERS
from apps.api.db import get_setting, set_setting
from apps.api.schemas.models import PortfolioGithubRequest, SettingsUpdate
from mcp_servers.portfolio.handlers import github_to_case_studies

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
async def get_settings(user=CurrentUser):
    return {
        "persona": get_setting("persona", user["persona"]),
        "rag_variant": get_setting("rag_variant", os.getenv("RAG_VARIANT", "v2_hybrid")),
        "model_profile": get_setting("model_profile", os.getenv("MODEL_PROFILE", "open")),
        "max_proposals_per_day": get_setting("max_proposals_per_day", 5),
        "marketplace_mode": os.getenv("MARKETPLACE_MODE", "gigsim"),
        "llm_configured": bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("GEMINI_API_KEY")),
    }


@router.patch("")
async def update_settings(body: SettingsUpdate, user=CurrentUser):
    if body.persona:
        set_setting("persona", body.persona)
        # update in-memory reviewer mapping for session
        USERS[user["email"].lower()]["persona"] = body.persona
        if body.persona == "fullstack_web":
            USERS[user["email"].lower()]["freelancer_id"] = "fl-fullstack"
        elif body.persona == "data_analyst":
            USERS[user["email"].lower()]["freelancer_id"] = "fl-analyst"
        else:
            USERS[user["email"].lower()]["freelancer_id"] = "fl-ai-ml"
    if body.rag_variant:
        set_setting("rag_variant", body.rag_variant)
        os.environ["RAG_VARIANT"] = body.rag_variant
    if body.model_profile:
        set_setting("model_profile", body.model_profile)
    if body.max_proposals_per_day is not None:
        set_setting("max_proposals_per_day", body.max_proposals_per_day)
    return await get_settings(user)


@router.post("/portfolio/github")
async def x3_github(body: PortfolioGithubRequest, user=CurrentUser):
    """Signature extension X3 — GitHub → case studies."""
    return await github_to_case_studies(body.github_login, max_repos=body.max_repos)

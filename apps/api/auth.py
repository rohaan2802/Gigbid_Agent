from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any

from fastapi import Depends, Header, HTTPException

from apps.api.db import get_user_by_email, init_db, upsert_user

REVIEWER_EMAIL = os.getenv("REVIEWER_EMAIL", "reviewer@gigbid.local")
REVIEWER_PASSWORD = os.getenv("REVIEWER_PASSWORD", "GigBidReviewer2026!")
STUDENT_EMAIL = os.getenv("DEMO_EMAIL", "i222327@nu.edu.pk")
STUDENT_PASSWORD = os.getenv("DEMO_PASSWORD", "i222327@nu.edu.pk")
SECRET = os.getenv("APP_SECRET_KEY", "dev-secret-change-in-prod")

# In-memory mirror (seeded + runtime registrations)
USERS: dict[str, dict[str, Any]] = {}

# token -> user email
_TOKENS: dict[str, dict[str, Any]] = {}


def _seed_builtin_users() -> None:
    builtins = [
        {
            "email": REVIEWER_EMAIL.lower(),
            "password": REVIEWER_PASSWORD,
            "display_name": "Ayesha Rahman (Reviewer)",
            "persona": os.getenv("DEFAULT_PERSONA", "ai_ml_engineer"),
            "freelancer_id": "fl-ai-ml",
            "role": "reviewer",
            "onboarded": True,
        },
        {
            "email": STUDENT_EMAIL.lower(),
            "password": STUDENT_PASSWORD,
            "display_name": "NU Student (i222327)",
            "persona": os.getenv("DEFAULT_PERSONA", "ai_ml_engineer"),
            "freelancer_id": "fl-ai-ml",
            "role": "freelancer",
            "onboarded": True,
        },
    ]
    for u in builtins:
        USERS[u["email"]] = {**u, "email": u["email"]}
        try:
            upsert_user(u)
        except Exception:  # noqa: BLE001
            pass


def ensure_auth_ready() -> None:
    try:
        init_db()
    except Exception:  # noqa: BLE001
        pass
    _seed_builtin_users()
    # hydrate from sqlite
    try:
        from apps.api.db import list_users

        for row in list_users():
            USERS[row["email"].lower()] = {
                "email": row["email"].lower(),
                "password": row["password"],
                "display_name": row["display_name"],
                "persona": row["persona"],
                "freelancer_id": row["freelancer_id"],
                "role": row.get("role") or "freelancer",
                "onboarded": row.get("onboarded", True),
            }
    except Exception:  # noqa: BLE001
        pass


ensure_auth_ready()


def _token_for(email: str) -> str:
    raw = f"{email}:{SECRET}:{int(time.time()) // 86400}"
    return hmac.new(SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()


def _resolve_user(email: str) -> dict[str, Any] | None:
    key = email.lower().strip()
    if key in USERS:
        return USERS[key]
    row = get_user_by_email(key)
    if row:
        USERS[key] = {
            "email": key,
            "password": row["password"],
            "display_name": row["display_name"],
            "persona": row["persona"],
            "freelancer_id": row["freelancer_id"],
            "role": row.get("role") or "freelancer",
            "onboarded": row.get("onboarded", True),
        }
        return USERS[key]
    return None


def login(email: str, password: str) -> dict[str, Any]:
    user = _resolve_user(email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    allowed = {user["password"]}
    # demo aliases
    if user["email"] == REVIEWER_EMAIL.lower():
        allowed.add("reviewer")
    if password not in allowed:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = _token_for(user["email"])
    _TOKENS[token] = {"email": user["email"], "issued": time.time()}
    return {
        "access_token": token,
        "token_type": "bearer",
        "persona": user["persona"],
        "display_name": user["display_name"],
    }


def register_user(
    email: str,
    password: str,
    display_name: str | None = None,
    persona: str = "ai_ml_engineer",
) -> dict[str, Any]:
    key = email.lower().strip()
    if not key or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    if _resolve_user(key):
        raise HTTPException(status_code=409, detail="Account already exists")
    freelancer_id = {
        "ai_ml_engineer": "fl-ai-ml",
        "fullstack_web": "fl-fullstack",
        "data_analyst": "fl-analyst",
    }.get(persona, f"fl-{key.split('@')[0][:12]}")
    user = {
        "email": key,
        "password": password,
        "display_name": display_name or key.split("@")[0],
        "persona": persona,
        "freelancer_id": freelancer_id,
        "role": "freelancer",
        "onboarded": True,
    }
    upsert_user(user)
    USERS[key] = user
    return login(key, password)


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ", 1)[1].strip()
    meta = _TOKENS.get(token)
    if not meta:
        for email in list(USERS.keys()):
            if hmac.compare_digest(token, _token_for(email)):
                meta = {"email": email}
                _TOKENS[token] = meta
                break
    if not meta:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = _resolve_user(meta["email"])
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {
        "email": user["email"],
        "persona": user["persona"],
        "display_name": user["display_name"],
        "freelancer_id": user["freelancer_id"],
        "role": user["role"],
        "onboarded": user.get("onboarded", True),
    }


CurrentUser = Depends(get_current_user)

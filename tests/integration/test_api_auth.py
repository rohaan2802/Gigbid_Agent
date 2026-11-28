"""HTTP-level auth harsh cases via FastAPI TestClient."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_path = Path(path)

    import apps.api.db as db
    import apps.api.auth as auth

    monkeypatch.setattr(db, "DB_PATH", db_path)
    auth.USERS.clear()
    auth._TOKENS.clear()
    db.init_db()
    auth.ensure_auth_ready()

    from apps.api.main import app

    with TestClient(app) as c:
        yield c

    db_path.unlink(missing_ok=True)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json().get("api") == "ok"


def test_login_reviewer(client):
    r = client.post(
        "/api/auth/login",
        json={"email": "reviewer@gigbid.local", "password": "GigBidReviewer2026!"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body.get("token")
    assert body["user"]["email"] == "reviewer@gigbid.local"


def test_login_student_default(client):
    r = client.post(
        "/api/auth/login",
        json={"email": "i222327@nu.edu.pk", "password": "i222327@nu.edu.pk"},
    )
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "i222327@nu.edu.pk"


def test_register_then_duplicate(client):
    payload = {
        "email": "apiharsh@test.local",
        "password": "Pass123!",
        "display_name": "API Harsh",
        "persona": "ai_ml_engineer",
    }
    ok = client.post("/api/auth/register", json=payload)
    assert ok.status_code == 200, ok.text
    assert ok.json().get("token")

    dup = client.post("/api/auth/register", json=payload)
    assert dup.status_code == 409
    assert "already" in dup.json()["detail"].lower()


def test_register_seeded_email_conflict(client):
    r = client.post(
        "/api/auth/register",
        json={
            "email": "reviewer@gigbid.local",
            "password": "x",
            "display_name": "Nope",
            "persona": "ai_ml_engineer",
        },
    )
    assert r.status_code == 409


def test_me_requires_auth(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_token(client):
    login = client.post(
        "/api/auth/login",
        json={"email": "reviewer@gigbid.local", "password": "GigBidReviewer2026!"},
    )
    token = login.json()["token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "reviewer@gigbid.local"


def test_jobs_requires_auth(client):
    assert client.get("/api/jobs").status_code == 401


def test_jobs_list_authenticated(client):
    login = client.post(
        "/api/auth/login",
        json={"email": "reviewer@gigbid.local", "password": "GigBidReviewer2026!"},
    )
    token = login.json()["token"]
    jobs = client.get("/api/jobs?limit=5", headers={"Authorization": f"Bearer {token}"})
    assert jobs.status_code == 200
    data = jobs.json()
    assert isinstance(data, list) or "jobs" in data or isinstance(data, dict)

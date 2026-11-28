"""Harsh HTTP API fuzzing — auth gates, bad JSON, method abuse."""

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


PROTECTED = [
    "/api/jobs",
    "/api/pipeline",
    "/api/messages",
    "/api/analytics",
    "/api/settings",
    "/api/memory",
    "/api/auth/me",
]


@pytest.mark.parametrize("path", PROTECTED)
def test_protected_without_token(client, path):
    r = client.get(path)
    assert r.status_code in (401, 403, 405, 422)


def test_protected_with_garbage_token(client):
    r = client.get("/api/jobs", headers={"Authorization": "Bearer not-a-real-token"})
    assert r.status_code == 401


def test_login_empty_body(client):
    r = client.post("/api/auth/login", json={})
    assert r.status_code in (400, 422)


def test_login_wrong_types(client):
    r = client.post("/api/auth/login", json={"email": 123, "password": True})
    assert r.status_code in (400, 422)


def test_register_missing_password(client):
    r = client.post("/api/auth/register", json={"email": "x@y.z"})
    assert r.status_code in (400, 422)


def test_duplicate_register_http(client):
    body = {"email": "dupharsh@t.local", "password": "x", "display_name": "D", "persona": "ai_ml_engineer"}
    assert client.post("/api/auth/register", json=body).status_code == 200
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_health_never_500(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert "api" in r.json()


def test_unknown_api_is_404(client):
    r = client.get("/api/this-does-not-exist-ever")
    assert r.status_code == 404


def test_jobs_after_login_never_500(client):
    login = client.post(
        "/api/auth/login",
        json={"email": "reviewer@gigbid.local", "password": "GigBidReviewer2026!"},
    )
    assert login.status_code == 200
    token = login.json()["token"]
    r = client.get("/api/jobs?limit=3", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_settings_get_patch(client):
    login = client.post(
        "/api/auth/login",
        json={"email": "reviewer@gigbid.local", "password": "GigBidReviewer2026!"},
    )
    token = login.json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    g = client.get("/api/settings", headers=h)
    assert g.status_code == 200
    p = client.patch("/api/settings", headers=h, json={"hourly_rate_usd": 42})
    assert p.status_code in (200, 204)


def test_login_get_rejected(client):
    r = client.get("/api/auth/login")
    assert r.status_code in (404, 405)
    if r.headers.get("content-type", "").startswith("application/json"):
        body = r.json()
        assert "token" not in body and "access_token" not in body

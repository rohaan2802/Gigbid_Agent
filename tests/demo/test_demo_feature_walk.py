"""
Demo feature walk — API path reviewers can re-run before a viva.

Covers the same story as docs/DEMO_PLAYBOOK.md without a browser:
  login → jobs inbox → settings → analytics → duplicate register blocked
"""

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
    import apps.api.auth as auth
    import apps.api.db as db

    monkeypatch.setattr(db, "DB_PATH", db_path)
    auth.USERS.clear()
    auth._TOKENS.clear()
    db.init_db()
    auth.ensure_auth_ready()
    from apps.api.main import app

    with TestClient(app) as c:
        yield c
    db_path.unlink(missing_ok=True)


def _login(client: TestClient) -> str:
    r = client.post(
        "/api/auth/login",
        json={"email": "i222327@nu.edu.pk", "password": "i222327@nu.edu.pk"},
    )
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    assert token
    return token


def test_demo_01_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["api"] == "ok"


def test_demo_02_login_student(client):
    token = _login(client)
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "i222327@nu.edu.pk"


def test_demo_03_inbox_jobs(client):
    token = _login(client)
    jobs = client.get("/api/jobs?limit=8", headers={"Authorization": f"Bearer {token}"})
    assert jobs.status_code == 200
    data = jobs.json()
    assert isinstance(data, list) and len(data) >= 1
    row = data[0]
    assert "job_id" in row or "id" in row or "title" in row


def test_demo_04_settings_and_analytics(client):
    token = _login(client)
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/settings", headers=h).status_code == 200
    assert client.get("/api/analytics", headers=h).status_code == 200
    assert client.get("/api/pipeline", headers=h).status_code == 200


def test_demo_05_duplicate_register_blocked(client):
    body = {
        "email": "i222327@nu.edu.pk",
        "password": "x",
        "display_name": "Nope",
        "persona": "ai_ml_engineer",
    }
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 409


def test_demo_06_new_account_then_jobs(client):
    body = {
        "email": "demo.walk@gigbid.local",
        "password": "DemoWalk123!",
        "display_name": "Demo Walk",
        "persona": "ai_ml_engineer",
    }
    reg = client.post("/api/auth/register", json=body)
    assert reg.status_code == 200, reg.text
    token = reg.json()["token"]
    jobs = client.get("/api/jobs?limit=3", headers={"Authorization": f"Bearer {token}"})
    assert jobs.status_code == 200

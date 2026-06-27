"""Tests auth."""

import os
import tempfile

import pytest
from httpx import ASGITransport, AsyncClient

os.environ["DATABASE_PATH"] = tempfile.mktemp(suffix=".db")
os.environ["JWT_SECRET"] = "test-secret"

from server.db.database import init_db
from server.main import app


@pytest.fixture
async def client():
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login(client):
    r = await client.post(
        "/api/auth/register",
        json={"username": "testuser1", "password": "password123", "display_name": "Test"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "token" in data
    assert data["user"]["display_name"] == "Test"

    r2 = await client.post(
        "/api/auth/login",
        json={"username": "testuser1", "password": "password123"},
    )
    assert r2.status_code == 200
    token = r2.json()["token"]

    r3 = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r3.status_code == 200
    assert r3.json()["user"]["username"] == "testuser1"

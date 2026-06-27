"""Tests WebSocket basiques."""

import os
import tempfile
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from starlette.testclient import TestClient

os.environ["DATABASE_PATH"] = tempfile.mktemp(suffix=".db")
os.environ["JWT_SECRET"] = "test-secret-ws-32-bytes-minimum!!"

from server.db.database import init_db
from server.main import app
from server.room import room_manager


@pytest.fixture
async def setup():
    await init_db()
    room_manager._rooms.clear()
    room_manager._session_to_code.clear()


@pytest.mark.asyncio
async def test_room_create_and_join(setup):
    uid = uuid.uuid4().hex[:8]
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r1 = await client.post(
            "/api/auth/register",
            json={
                "username": f"host_{uid}",
                "password": "password123",
                "display_name": "Host",
            },
        )
        r2 = await client.post(
            "/api/auth/register",
            json={
                "username": f"guest_{uid}",
                "password": "password123",
                "display_name": "Guest",
            },
        )
        token1 = r1.json()["token"]
        token2 = r2.json()["token"]
        host_user_id = str(r1.json()["user"]["id"])

    with TestClient(app) as tc:
        with tc.websocket_connect(f"/ws?token={token1}") as ws1:
            ws1.send_json({"type": "CREATE_ROOM", "maxPlayers": 4})
            created = ws1.receive_json()
            assert created["type"] == "ROOM_CREATED"
            code = created["code"]

            with tc.websocket_connect(f"/ws?token={token2}") as ws2:
                ws2.send_json({"type": "JOIN_ROOM", "code": code})
                joined = ws2.receive_json()
                assert joined["type"] == "ROOM_JOINED"
                assert joined["code"] == code

                update = ws1.receive_json()
                assert update["type"] == "LOBBY_UPDATE"
                assert len(update["lobby"]["players"]) == 2

                ws1.send_json({"type": "START_GAME"})
                started = ws1.receive_json()
                assert started["type"] == "GAME_STARTED"
                assert "state" in started
                assert started["yourPlayerId"]
                host_session = created["sessionId"]
                assert started["yourPlayerId"] == host_user_id

        # Simule la navigation lobby → partie : nouvelle WS + RECONNECT
        with tc.websocket_connect(f"/ws?token={token1}") as ws_game:
            ws_game.send_json(
                {
                    "type": "RECONNECT",
                    "code": code,
                    "sessionId": host_session,
                }
            )
            rejoined = ws_game.receive_json()
            assert rejoined["type"] == "GAME_STARTED"
            assert rejoined["code"] == code

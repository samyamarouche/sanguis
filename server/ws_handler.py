"""Handler WebSocket."""

from __future__ import annotations

import json
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from server.auth.jwt_utils import decode_token
from server.config import WIN_REWARD_GEMS
from server.db.database import get_db
from server.gacha.routes import award_gems
from server.room import _catalog_summary, room_manager


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, session_id: str, ws: WebSocket) -> None:
        self._connections[session_id] = ws

    def disconnect(self, session_id: str, ws: WebSocket | None = None) -> None:
        current = self._connections.get(session_id)
        if current is None:
            return
        if ws is None or current is ws:
            self._connections.pop(session_id, None)

    async def send_to_session(self, session_id: str, message: dict) -> None:
        ws = self._connections.get(session_id)
        if ws:
            await ws.send_json(message)

    async def broadcast_room(
        self, code: str, message: dict, exclude_session: str | None = None
    ) -> None:
        room = room_manager._rooms.get(code)
        if not room:
            return
        for sid in room.players:
            if exclude_session and sid == exclude_session:
                continue
            await self.send_to_session(sid, message)


manager = ConnectionManager()


async def authenticate_ws(token: str) -> dict | None:
    payload = decode_token(token)
    if not payload:
        return None
    db = await get_db()
    try:
        async with db.execute(
            "SELECT id, username, display_name, gems FROM users WHERE id = ?",
            (int(payload["sub"]),),
        ) as cursor:
            row = await cursor.fetchone()
        return dict(row) if row else None
    finally:
        await db.close()


def _game_payload(room) -> dict[str, Any]:
    state = room.engine.get_state()
    all_legal = {
        str(p.user_id): room.engine.get_legal_actions(str(p.user_id)).to_dict()
        for p in room.players.values()
    }
    return {
        "state": state.to_dict(),
        "legal_actions": all_legal,
        "catalog": _catalog_summary(),
    }


async def _send_game_event(room, event_type: str, extra: dict | None = None) -> None:
    """Envoie un événement de partie personnalisé (yourPlayerId) à chaque joueur."""
    base = _game_payload(room)
    if extra:
        base.update(extra)
    for sid, p in room.players.items():
        await manager.send_to_session(
            sid,
            {
                "type": event_type,
                "code": room.code,
                "sessionId": sid,
                "yourPlayerId": str(p.user_id),
                **base,
            },
        )


async def handle_websocket(ws: WebSocket, token: str) -> None:
    user = await authenticate_ws(token)
    if not user:
        await ws.accept()
        await ws.send_json(
            {"type": "ERROR", "code": "UNAUTHORIZED", "message": "Token invalide"}
        )
        await ws.close()
        return

    await ws.accept()
    session_id: str | None = None

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            responses = await _handle_message(user, session_id, msg, ws)

            for response in responses:
                if response.get("_set_session"):
                    session_id = response["_set_session"]
                    await manager.connect(session_id, ws)
                    del response["_set_session"]

                broadcast = response.pop("_broadcast", None)
                exclude = response.pop("_exclude_session", None)
                if broadcast:
                    await manager.broadcast_room(broadcast, response, exclude)
                else:
                    await ws.send_json(response)

    except WebSocketDisconnect:
        pass
    finally:
        if session_id:
            # Déconnexion WS seulement (navigation lobby → partie, rechargement).
            # LEAVE_ROOM retire explicitement le joueur de la salle.
            manager.disconnect(session_id, ws)


async def _handle_message(
    user: dict, session_id: str | None, msg: dict, ws: WebSocket
) -> list[dict[str, Any]]:
    msg_type = msg.get("type", "")

    if msg_type == "CREATE_ROOM":
        max_players = msg.get("maxPlayers", 5)
        room, new_session = room_manager.create_room(
            user["id"], user["username"], user["display_name"], max_players
        )
        return [
            {
                "type": "ROOM_CREATED",
                "code": room.code,
                "sessionId": new_session,
                "lobby": room.to_lobby_dict(),
                "_set_session": new_session,
            }
        ]

    if msg_type == "JOIN_ROOM":
        code = msg.get("code", "").upper()
        room, result = room_manager.join_room(
            code, user["id"], user["username"], user["display_name"]
        )
        if room is None:
            return [{"type": "ERROR", "code": result, "message": result}]
        new_session = result
        return [
            {
                "type": "ROOM_JOINED",
                "code": room.code,
                "sessionId": new_session,
                "lobby": room.to_lobby_dict(),
                "_set_session": new_session,
            },
            {
                "type": "LOBBY_UPDATE",
                "lobby": room.to_lobby_dict(),
                "_broadcast": room.code,
                "_exclude_session": new_session,
            },
        ]

    if msg_type == "RECONNECT":
        code = msg.get("code", "").upper()
        sid = msg.get("sessionId", "")
        room, err = room_manager.reconnect(code, sid)
        if not room:
            return [{"type": "ERROR", "code": err, "message": err}]
        payload: dict[str, Any] = {
            "type": "ROOM_JOINED",
            "code": room.code,
            "sessionId": sid,
            "lobby": room.to_lobby_dict(),
            "_set_session": sid,
        }
        if room.status == "playing" and room.engine:
            p = room.players[sid]
            return [
                {
                    "_set_session": sid,
                    "type": "GAME_STARTED",
                    "code": room.code,
                    "sessionId": sid,
                    "yourPlayerId": str(p.user_id),
                    **_game_payload(room),
                }
            ]
        return [payload]

    if not session_id:
        return [{"type": "ERROR", "code": "UNAUTHORIZED", "message": "Non connecté"}]

    if msg_type == "LEAVE_ROOM":
        code = room_manager.leave_room(session_id)
        manager.disconnect(session_id, ws)
        responses = [{"type": "LEFT", "message": "Salon quitté"}]
        if code and code in room_manager._rooms:
            responses.append(
                {
                    "type": "LOBBY_UPDATE",
                    "lobby": room_manager._rooms[code].to_lobby_dict(),
                    "_broadcast": code,
                }
            )
        return responses

    if msg_type == "START_GAME":
        ok, err = room_manager.start_game(session_id)
        if not ok:
            return [{"type": "ERROR", "code": err, "message": err}]
        room = room_manager.get_room_by_session(session_id)
        assert room and room.engine
        await _send_game_event(room, "GAME_STARTED")
        return []

    if msg_type == "DISPATCH":
        action = msg.get("action", {})
        ok, err, data = room_manager.dispatch_action(session_id, action)
        if not ok:
            return [{"type": "ERROR", "code": err, "message": err}]
        room = room_manager.get_room_by_session(session_id)
        assert room and data

        if room.status == "finished" and room.winner_user_id:
            await award_gems(room.winner_user_id, WIN_REWARD_GEMS)

        await _send_game_event(room, "STATE_UPDATE", data)
        return []

    return [{"type": "ERROR", "code": "INVALID_ACTION", "message": "Type inconnu"}]

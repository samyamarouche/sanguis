"""Gestion des salles multijoueur."""

from __future__ import annotations

import random
import string
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from rosa_engine.engine import GameEngine
from rosa_engine.types import GameAction

ROOM_TTL_SECONDS = 30 * 60


@dataclass
class RoomPlayer:
    user_id: int
    username: str
    display_name: str
    session_id: str
    is_host: bool = False
    player_index: int | None = None


@dataclass
class Room:
    code: str
    host_session_id: str
    max_players: int = 5
    players: dict[str, RoomPlayer] = field(default_factory=dict)  # session_id -> player
    status: str = "lobby"  # lobby | playing | finished
    engine: GameEngine | None = None
    last_activity: float = field(default_factory=time.time)
    winner_user_id: int | None = None

    def touch(self) -> None:
        self.last_activity = time.time()

    def to_lobby_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "status": self.status,
            "max_players": self.max_players,
            "players": [
                {
                    "session_id": p.session_id,
                    "display_name": p.display_name,
                    "username": p.username,
                    "is_host": p.is_host,
                }
                for p in self.players.values()
            ],
        }


class RoomManager:
    def __init__(self) -> None:
        self._rooms: dict[str, Room] = {}
        self._session_to_code: dict[str, str] = {}

    def _generate_code(self) -> str:
        chars = string.ascii_uppercase + string.digits
        for _ in range(100):
            code = "ROSA-" + "".join(random.choices(chars, k=4))
            if code not in self._rooms:
                return code
        return "ROSA-" + uuid.uuid4().hex[:4].upper()

    def cleanup_expired(self) -> None:
        now = time.time()
        expired = [
            code
            for code, room in self._rooms.items()
            if now - room.last_activity > ROOM_TTL_SECONDS
            and room.status != "playing"
        ]
        for code in expired:
            self._delete_room(code)

    def _delete_room(self, code: str) -> None:
        room = self._rooms.pop(code, None)
        if room:
            for sid in room.players:
                self._session_to_code.pop(sid, None)

    def create_room(
        self, user_id: int, username: str, display_name: str, max_players: int = 5
    ) -> tuple[Room, str]:
        self.cleanup_expired()
        if max_players < 2:
            max_players = 2
        if max_players > 5:
            max_players = 5

        session_id = str(uuid.uuid4())
        code = self._generate_code()
        player = RoomPlayer(
            user_id=user_id,
            username=username,
            display_name=display_name,
            session_id=session_id,
            is_host=True,
        )
        room = Room(code=code, host_session_id=session_id, max_players=max_players)
        room.players[session_id] = player
        self._rooms[code] = room
        self._session_to_code[session_id] = code
        room.touch()
        return room, session_id

    def join_room(
        self, code: str, user_id: int, username: str, display_name: str
    ) -> tuple[Room, str] | tuple[None, str]:
        self.cleanup_expired()
        room = self._rooms.get(code.upper())
        if not room:
            return None, "ROOM_NOT_FOUND"
        if room.status != "lobby":
            return None, "ROOM_IN_GAME"
        if len(room.players) >= room.max_players:
            return None, "ROOM_FULL"
        for p in room.players.values():
            if p.user_id == user_id:
                return None, "ALREADY_IN_ROOM"

        session_id = str(uuid.uuid4())
        room.players[session_id] = RoomPlayer(
            user_id=user_id,
            username=username,
            display_name=display_name,
            session_id=session_id,
        )
        self._session_to_code[session_id] = code
        room.touch()
        return room, session_id

    def reconnect(
        self, code: str, session_id: str
    ) -> tuple[Room | None, str]:
        room = self._rooms.get(code.upper())
        if not room:
            return None, "ROOM_NOT_FOUND"
        if session_id not in room.players:
            return None, "UNAUTHORIZED"
        room.touch()
        return room, ""

    def get_room_by_session(self, session_id: str) -> Room | None:
        code = self._session_to_code.get(session_id)
        if not code:
            return None
        room = self._rooms.get(code)
        if room:
            room.touch()
        return room

    def leave_room(self, session_id: str) -> str | None:
        code = self._session_to_code.pop(session_id, None)
        if not code:
            return None
        room = self._rooms.get(code)
        if not room:
            return None
        room.players.pop(session_id, None)
        if not room.players:
            self._delete_room(code)
            return code
        if session_id == room.host_session_id:
            new_host = next(iter(room.players.values()))
            new_host.is_host = True
            room.host_session_id = new_host.session_id
        room.touch()
        return code

    def start_game(self, session_id: str) -> tuple[bool, str]:
        room = self.get_room_by_session(session_id)
        if not room:
            return False, "ROOM_NOT_FOUND"
        if room.host_session_id != session_id:
            return False, "NOT_HOST"
        if len(room.players) < 2:
            return False, "Pas assez de joueurs (min 2)"
        if room.status != "lobby":
            return False, "ROOM_IN_GAME"

        specs = []
        for i, p in enumerate(room.players.values()):
            p.player_index = i
            specs.append((str(p.user_id), p.display_name))

        room.engine = GameEngine.create_game(specs)
        room.status = "playing"
        room.touch()
        return True, ""

    def dispatch_action(
        self, session_id: str, action_dict: dict
    ) -> tuple[bool, str, dict | None]:
        room = self.get_room_by_session(session_id)
        if not room or not room.engine:
            return False, "ROOM_NOT_FOUND", None

        player = room.players.get(session_id)
        if not player:
            return False, "UNAUTHORIZED", None

        action = GameAction.from_dict(action_dict)
        player_id = str(player.user_id)
        ok, msg = room.engine.dispatch(player_id, action)
        if not ok:
            if msg == "NOT_YOUR_TURN":
                return False, "NOT_YOUR_TURN", None
            return False, msg or "INVALID_ACTION", None

        state = room.engine.get_state()
        if state.finished:
            room.status = "finished"
            if state.winner_id:
                room.winner_user_id = int(state.winner_id)

        legal = room.engine.get_legal_actions(player_id)
        all_legal = {}
        for p in room.players.values():
            pid = str(p.user_id)
            all_legal[pid] = room.engine.get_legal_actions(pid).to_dict()

        room.touch()
        return True, "", {
            "state": state.to_dict(),
            "legal_actions": all_legal,
            "catalog": _catalog_summary(),
        }


def _catalog_summary() -> dict:
    from rosa_engine.catalog import GRIMOIRE_BY_ID, INVOCATION_BY_ID, MONSTER_BY_ID

    return {
        "grimoires": {k: v.to_dict() for k, v in GRIMOIRE_BY_ID.items()},
        "monsters": {k: v.to_dict() for k, v in MONSTER_BY_ID.items()},
        "invocations": {k: v.to_dict() for k, v in INVOCATION_BY_ID.items()},
    }


room_manager = RoomManager()

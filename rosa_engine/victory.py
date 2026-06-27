"""Conditions de victoire."""

from __future__ import annotations

from rosa_engine.types import (
    GameState,
    LogEntry,
    PlayerState,
    VICTORY_BLOOD,
    VICTORY_INVOCATION_POINTS,
)


def check_standard_victory(player: PlayerState) -> bool:
    return (
        player.blood >= VICTORY_BLOOD
        and player.invocation_points >= VICTORY_INVOCATION_POINTS
    )


def check_victory_after_dice(state: GameState, player: PlayerState) -> None:
    if state.finished:
        return
    if check_standard_victory(player):
        state.winner_id = player.player_id
        state.finished = True
        state.log.append(
            LogEntry(
                message=f"🏆 {player.display_name} remporte la victoire ! "
                f"({player.blood} Sang, {player.invocation_points} pts invocation)",
                player_id=player.player_id,
                kind="victory",
            )
        )

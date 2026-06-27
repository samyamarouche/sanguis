"""Tests du moteur de jeu."""

from rosa_engine.dice import init_rng, set_roll_override
from rosa_engine.engine import GameEngine
from rosa_engine.types import GameAction, INITIAL_BLOOD, RECRUIT_COST


def test_create_game_two_players():
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=42)
    state = engine.get_state()
    assert len(state.players) == 2
    assert len(state.pit) == 5
    assert state.players[0].blood == INITIAL_BLOOD
    assert state.players[0].grimoire_id.startswith("G-")


def test_roll_dice_advances_phase():
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=1)
    set_roll_override(lambda: (3, 4))
    current = engine.get_state().current_player.player_id
    ok, msg = engine.dispatch(current, GameAction(type="rollDice"))
    assert ok, msg
    assert engine.get_state().phase.value == "recruitOrSkip"
    set_roll_override(None)


def test_recruit_costs_blood():
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=2)
    set_roll_override(lambda: (3, 3))
    current = engine.get_state().current_player
    engine.dispatch(current.player_id, GameAction(type="rollDice"))
    blood_before = engine.get_state().current_player.blood
    ok, _ = engine.dispatch(
        current.player_id, GameAction(type="recruit", pit_index=0)
    )
    assert ok
    assert engine.get_state().current_player.blood == blood_before - RECRUIT_COST
    assert len(engine.get_state().current_player.army) == 1
    set_roll_override(None)


def test_full_turn_cycle():
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=3)
    set_roll_override(lambda: (2, 2))
    p = engine.get_state().current_player.player_id
    engine.dispatch(p, GameAction(type="rollDice"))
    engine.dispatch(p, GameAction(type="recruitOrSkip"))
    engine.dispatch(p, GameAction(type="ritualOrSkip"))
    ok, _ = engine.dispatch(p, GameAction(type="endTurn"))
    assert ok
    assert engine.get_state().phase.value == "rollDice"
    set_roll_override(None)


def test_legal_actions_only_current_player():
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=4)
    current = engine.get_state().current_player.player_id
    other = "p2" if current == "p1" else "p1"
    legal_current = engine.get_legal_actions(current)
    legal_other = engine.get_legal_actions(other)
    assert legal_current.can_roll_dice
    assert not legal_other.can_roll_dice


def test_ritual_completion_and_dice_effect():
    from rosa_engine.types import MonsterInstance, Phase

    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=10)
    state = engine.get_state()
    player = state.current_player
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
    ]
    state.phase = Phase.RITUAL
    blood_before = player.blood

    ok, msg = engine.dispatch(
        player.player_id,
        GameAction(
            type="ritual",
            invocation_id="GI-01",
            monster_instance_ids=["m1", "m2"],
        ),
    )
    assert ok, msg
    ritual_logs = [e for e in engine.get_state().log if e.kind == "ritual"]
    assert any("Pacte Infernal" in e.message for e in ritual_logs)
    assert player.invocation_points == 2
    assert len(player.invocations) == 1

    from rosa_engine.effects import resolve_dice_phase

    resolve_dice_phase(engine.get_state(), player, 8)
    assert player.blood == blood_before + 3
    set_roll_override(None)


def test_victory_instant_with_gl01():
    init_rng(99)
    engine = GameEngine.create_game([("p1", "Alice"), ("p2", "Bob")], seed=99)
    player = engine.get_state().current_player
    player.invocations.append(
        __import__("rosa_engine.types", fromlist=["InvocationInstance"]).InvocationInstance(
            "GL-01", 5
        )
    )
    player.completed_invocation_ids.append("GL-01")
    set_roll_override(lambda: (6, 6))
    ok, _ = engine.dispatch(player.player_id, GameAction(type="rollDice"))
    assert ok
    assert engine.get_state().finished
    assert engine.get_state().winner_id == player.player_id
    set_roll_override(None)

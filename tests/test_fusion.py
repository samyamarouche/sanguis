"""Tests des fusions."""

from rosa_engine.catalog import INVOCATION_BY_ID
from rosa_engine.fusion import (
    can_fulfill_recipe,
    get_available_rituals,
    get_ritual_options,
    validate_ritual_monsters,
)
from rosa_engine.types import InvocationInstance, MonsterInstance, PlayerState


def test_fusion_requires_two_archetypes():
    player = PlayerState(player_id="p1", display_name="Test")
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
        MonsterInstance("m3", "MA-01", 2),
        MonsterInstance("m4", "MA-02", 3),
    ]
    inv = INVOCATION_BY_ID["CF-01"]
    ok, msg = validate_ritual_monsters(
        player, ["m1", "m2", "m3", "m4"], inv
    )
    assert ok, msg


def test_fusion_rejects_wrong_archetypes():
    player = PlayerState(player_id="p1", display_name="Test")
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
        MonsterInstance("m3", "MD-03", 2),
        MonsterInstance("m4", "MD-04", 3),
    ]
    inv = INVOCATION_BY_ID["CF-01"]
    ok, _ = validate_ritual_monsters(
        player, ["m1", "m2", "m3", "m4"], inv
    )
    assert not ok


def test_invocation_cap_blocks_at_15():
    player = PlayerState(player_id="p1", display_name="Test")
    player.invocations = [
        InvocationInstance("GI-06", 5),
        InvocationInstance("GI-03", 4),
        InvocationInstance("GI-02", 3),
        InvocationInstance("GI-01", 2),
        InvocationInstance("GI-07", 1),
    ]
    assert player.invocation_points == 15
    player.army = [
        MonsterInstance(f"m{i}", "MD-01", i) for i in range(2)
    ]
    inv = INVOCATION_BY_ID["GI-01"]
    ok, msg = validate_ritual_monsters(
        player, ["m0", "m1"], inv
    )
    assert not ok
    assert "15" in msg


def test_invocation_allows_overshoot_above_15():
    player = PlayerState(player_id="p1", display_name="Test")
    player.invocations = [
        InvocationInstance("GI-03", 4),
        InvocationInstance("GI-02", 3),
        InvocationInstance("GI-01", 2),
    ]
    assert player.invocation_points == 9
    player.army = [
        MonsterInstance(f"m{i}", "MD-01", i) for i in range(4)
    ]
    inv = INVOCATION_BY_ID["GI-03"]
    ok, msg = validate_ritual_monsters(
        player, ["m0", "m1", "m2", "m3"], inv
    )
    assert ok, msg


def test_invocation_allows_14_plus_4():
    player = PlayerState(player_id="p1", display_name="Test")
    player.invocations = [
        InvocationInstance("GI-03", 4),
        InvocationInstance("GI-02", 3),
        InvocationInstance("GI-01", 2),
        InvocationInstance("GI-07", 3),
    ]
    assert player.invocation_points == 12
    player.army = [MonsterInstance(f"m{i}", "MD-01", i) for i in range(4)]
    inv = INVOCATION_BY_ID["GI-03"]
    ok, _ = validate_ritual_monsters(player, ["m0", "m1", "m2", "m3"], inv)
    assert ok


def test_can_fulfill_gi10_requires_two_dragons():
    player = PlayerState(player_id="p1", display_name="Test")
    player.army = [
        MonsterInstance("m1", "MDR-01", 0),
        MonsterInstance("m2", "MDR-02", 1),
        MonsterInstance("m3", "MD-01", 2),
    ]
    inv = INVOCATION_BY_ID["GI-10"]
    assert can_fulfill_recipe(player, inv)
    ok, _ = validate_ritual_monsters(player, ["m1", "m2", "m3"], inv)
    assert ok

    player.army = [
        MonsterInstance("m1", "MDR-01", 0),
        MonsterInstance("m2", "MD-01", 1),
        MonsterInstance("m3", "MD-02", 2),
    ]
    assert not can_fulfill_recipe(player, inv)


def test_get_available_empty_when_locked():
    player = PlayerState(player_id="p1", display_name="Test")
    player.invocations = [InvocationInstance("GI-06", 5)]
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
    ]
    assert player.invocation_points == 5
    player.invocations.append(InvocationInstance("GI-03", 4))
    player.invocations.append(InvocationInstance("GI-02", 3))
    player.invocations.append(InvocationInstance("GI-01", 2))
    assert player.invocation_points == 14
    assert "GI-01" in get_available_rituals(player)
    player.invocations.append(InvocationInstance("GI-07", 1))
    assert player.invocation_points == 15
    assert get_available_rituals(player) == []


def test_get_ritual_options_only_feasible():
    player = PlayerState(player_id="p1", display_name="Test")
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
    ]
    options = get_ritual_options(player)
    ids = [o["id"] for o in options]
    assert "GI-01" in ids
    assert all(can_fulfill_recipe(player, INVOCATION_BY_ID[oid]) for oid in ids)
    for opt in options:
        assert opt["name"]
        assert opt["recipe_text"]
        assert opt["invocation_cost"] > 0


def test_get_ritual_options_empty_at_15_points():
    player = PlayerState(player_id="p1", display_name="Test")
    player.invocations = [
        InvocationInstance("GI-06", 5),
        InvocationInstance("GI-03", 4),
        InvocationInstance("GI-02", 3),
        InvocationInstance("GI-01", 2),
        InvocationInstance("GI-07", 1),
    ]
    player.army = [
        MonsterInstance("m1", "MD-01", 0),
        MonsterInstance("m2", "MD-02", 1),
    ]
    assert player.invocation_points == 15
    assert get_ritual_options(player) == []

"""Validation des rituels et fusions."""

from __future__ import annotations

from collections import Counter

from rosa_engine.catalog import INVOCATION_BY_ID, MONSTER_BY_ID
from rosa_engine.types import (
    Archetype,
    InvocationDef,
    MonsterInstance,
    PlayerState,
    VICTORY_INVOCATION_POINTS,
)

_ARCHETYPE_LABELS = {
    Archetype.DEMON: "Démon",
    Archetype.ANGEL: "Ange",
    Archetype.GOBLIN: "Gobelin",
    Archetype.DRAGON: "Dragon",
    Archetype.UNDEAD: "Mort-Vivant",
    Archetype.ELEMENTAL: "Élémentaire",
    Archetype.CHIMERA: "Chimère",
}


def get_monster_archetype(card_id: str) -> Archetype | None:
    card = MONSTER_BY_ID.get(card_id)
    return card.archetype if card else None


def army_archetype_counts(player: PlayerState) -> Counter[str]:
    counts: Counter[str] = Counter()
    for m in player.army:
        arch = get_monster_archetype(m.card_id)
        if arch:
            counts[arch.value] += 1
    return counts


def _archetype_label(archetype: Archetype) -> str:
    return _ARCHETYPE_LABELS.get(archetype, archetype.value)


def format_recipe(invocation: InvocationDef) -> str:
    parts: list[str] = []
    if invocation.requirements:
        req_parts = [
            f"{r.count} {_archetype_label(r.archetype)}"
            for r in invocation.requirements
        ]
        extra = invocation.ritual_cost - sum(r.count for r in invocation.requirements)
        if extra > 0:
            req_parts.append(f"{extra} libre")
        parts.append(" + ".join(req_parts))
    elif invocation.min_total_monsters:
        parts.append(f"{invocation.min_total_monsters} monstres libres")
    if invocation.min_archetypes >= 3:
        parts.append(f"{invocation.min_archetypes} archétypes (min. 2 chacun)")
    parts.append(f"sacrifice {invocation.ritual_cost}")
    parts.append(f"coût {invocation.invocation_cost}")
    if invocation.is_fusion:
        parts.append("Fusion")
    return " · ".join(parts)


def _rituals_locked(player: PlayerState) -> bool:
    return player.invocation_points >= VICTORY_INVOCATION_POINTS


def _validate_archetype_selection(
    invocation: InvocationDef, archetype_counts: Counter[str]
) -> tuple[bool, str]:
    if invocation.min_archetypes and len(archetype_counts) < invocation.min_archetypes:
        return False, f"Minimum {invocation.min_archetypes} archétypes différents requis"

    for req in invocation.requirements:
        count = archetype_counts.get(req.archetype.value, 0)
        if count < req.count:
            return False, (
                f"{req.count} monstres {_archetype_label(req.archetype)} requis "
                f"({count} fournis)"
            )

    if invocation.is_fusion and len(archetype_counts) < 2:
        return False, "Fusion : au moins 2 archétypes différents requis"

    if invocation.min_archetypes >= 3:
        for arch, count in archetype_counts.items():
            if count < 2:
                return False, f"Minimum 2 monstres par archétype ({arch})"

    return True, ""


def can_fulfill_recipe(player: PlayerState, invocation: InvocationDef) -> bool:
    if invocation.id in player.completed_invocation_ids:
        return False
    if _rituals_locked(player):
        return False

    needed_monsters = max(
        invocation.ritual_cost,
        invocation.min_total_monsters or 0,
    )
    if len(player.army) < needed_monsters:
        return False

    army_counts = army_archetype_counts(player)
    for req in invocation.requirements:
        if army_counts.get(req.archetype.value, 0) < req.count:
            return False

    if invocation.is_fusion:
        present = sum(
            1 for req in invocation.requirements if army_counts.get(req.archetype.value, 0) > 0
        )
        if present < 2:
            return False

    if invocation.min_archetypes >= 3:
        eligible = [c for c in army_counts.values() if c >= 2]
        if len(eligible) < invocation.min_archetypes:
            return False
        if len(player.army) < invocation.min_total_monsters:
            return False

    return True


def validate_ritual_monsters(
    player: PlayerState,
    monster_ids: list[str],
    invocation: InvocationDef,
) -> tuple[bool, str]:
    if invocation.id in player.completed_invocation_ids:
        return False, "Recette déjà complétée"

    if _rituals_locked(player):
        return False, "Seuil d'invocation atteint (15+) — plus de rituel possible"

    army_by_id = {m.instance_id: m for m in player.army}
    selected: list[MonsterInstance] = []
    for mid in monster_ids:
        if mid not in army_by_id:
            return False, f"Monstre {mid} introuvable"
        m = army_by_id[mid]
        if mid in player.flags.get("immune_sacrifice_ids", []):
            return False, f"Monstre {mid} non sacrifiable"
        selected.append(m)

    if len(selected) != invocation.ritual_cost:
        return False, f"{invocation.ritual_cost} monstres requis"

    if invocation.min_total_monsters and len(selected) < invocation.min_total_monsters:
        return False, f"Minimum {invocation.min_total_monsters} monstres requis"

    archetype_counts: Counter[str] = Counter()
    for m in selected:
        arch = get_monster_archetype(m.card_id)
        if arch:
            archetype_counts[arch.value] += 1

    ok, msg = _validate_archetype_selection(invocation, archetype_counts)
    if not ok:
        return False, msg

    return True, ""


def get_available_rituals(player: PlayerState) -> list[str]:
    if _rituals_locked(player):
        return []
    available: list[str] = []
    for inv_id, inv in INVOCATION_BY_ID.items():
        if can_fulfill_recipe(player, inv):
            available.append(inv_id)
    return available


def get_ritual_options(player: PlayerState) -> list[dict[str, str | int]]:
    options: list[dict[str, str | int]] = []
    for inv_id in get_available_rituals(player):
        inv = INVOCATION_BY_ID[inv_id]
        options.append(
            {
                "id": inv_id,
                "name": inv.name,
                "recipe_text": format_recipe(inv),
                "invocation_cost": inv.invocation_cost,
            }
        )
    return options

"""Pool gacha et métadonnées collection."""

from __future__ import annotations

from rosa_engine.catalog.grimoires import GRIMOIRES
from rosa_engine.catalog.invocations import INVOCATIONS
from rosa_engine.catalog.monsters import MONSTERS
from rosa_engine.types import Rarity

RARITY_WEIGHTS: dict[Rarity, int] = {
    Rarity.COMMON: 50,
    Rarity.RARE: 30,
    Rarity.EPIC: 15,
    Rarity.LEGENDARY: 5,
}

ALL_COLLECTIBLES: list[dict] = []

for card in GRIMOIRES + MONSTERS + INVOCATIONS:
    rarity = card.rarity or Rarity.COMMON
    ALL_COLLECTIBLES.append(
        {
            "id": card.id,
            "name": card.name,
            "category": (
                "grimoire"
                if card.id.startswith("G-")
                else "monster"
                if card.id.startswith(("M",))
                else "invocation"
            ),
            "archetype": card.archetype.value if card.archetype else None,
            "rarity": rarity.value,
        }
    )

COLLECTIBLE_BY_ID = {c["id"]: c for c in ALL_COLLECTIBLES}

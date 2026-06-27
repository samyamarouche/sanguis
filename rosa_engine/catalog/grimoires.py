from rosa_engine.catalog._helpers import gb, t_values
from rosa_engine.types import Archetype, CardDef

GRIMOIRES: list[CardDef] = [
    CardDef(
        "G-01",
        "Grimoire de l'Abîsse",
        Archetype.DEMON,
        None,
        t_values(6, 8),
        [gb(1)],
    ),
    CardDef(
        "G-02",
        "Grimoire Céleste",
        Archetype.ANGEL,
        None,
        t_values(9, 10, 11, 12),
        [gb(1)],
    ),
    CardDef(
        "G-03",
        "Grimoire des Runes",
        Archetype.DRAGON,
        None,
        t_values(2, 3, 4, 5),
        [gb(1)],
    ),
    CardDef(
        "G-04",
        "Grimoire de la Vermine",
        Archetype.GOBLIN,
        None,
        t_values(5, 7),
        [gb(1)],
    ),
    CardDef(
        "G-05",
        "Grimoire Osseux",
        Archetype.UNDEAD,
        None,
        t_values(7, 9),
        [gb(1)],
    ),
    CardDef(
        "G-06",
        "Grimoire Primordial",
        Archetype.ELEMENTAL,
        None,
        t_values(3, 7, 11),
        [gb(1)],
    ),
]

GRIMOIRE_BY_ID = {g.id: g for g in GRIMOIRES}

from rosa_engine.catalog._helpers import eff, gb, t_always, t_parity, t_values
from rosa_engine.types import (
    Archetype,
    ArchetypeRequirement,
    InvocationDef,
    Rarity,
    EffectType,
)

INVOCATIONS: list[InvocationDef] = [
    InvocationDef(
        "GI-01", "Pacte Infernal", Archetype.DEMON, Rarity.RARE,
        t_values(8), [gb(3)], ritual_cost=2, invocation_cost=2,
        requirements=[ArchetypeRequirement(Archetype.DEMON, 2)],
    ),
    InvocationDef(
        "GI-02", "Cercle Démoniaque", Archetype.DEMON, Rarity.RARE,
        t_values(10), [gb(5)], ritual_cost=3, invocation_cost=3,
        requirements=[ArchetypeRequirement(Archetype.DEMON, 3)],
    ),
    InvocationDef(
        "GI-03", "Trône des Ténèbres", Archetype.DEMON, Rarity.EPIC,
        t_values(11), [gb(6)], ritual_cost=4, invocation_cost=4,
        requirements=[ArchetypeRequirement(Archetype.DEMON, 4)],
    ),
    InvocationDef(
        "GI-04", "Conclave Angélique", Archetype.ANGEL, Rarity.RARE,
        t_values(6), [gb(4), eff(EffectType.CONDITIONAL_BONUS, amount=1, condition_roll=[8], condition_type="per_angel")],
        ritual_cost=3, invocation_cost=3,
        requirements=[ArchetypeRequirement(Archetype.ANGEL, 3)],
    ),
    InvocationDef(
        "GI-05", "Sanctuaire Céleste", Archetype.ANGEL, Rarity.EPIC,
        t_values(5), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=3, archetype=Archetype.ANGEL.value)],
        ritual_cost=4, invocation_cost=4,
        requirements=[ArchetypeRequirement(Archetype.ANGEL, 4)],
    ),
    InvocationDef(
        "GI-06", "Jugement Divin", Archetype.ANGEL, Rarity.EPIC,
        t_values(3), [gb(7)], ritual_cost=5, invocation_cost=5,
        requirements=[ArchetypeRequirement(Archetype.ANGEL, 5)],
    ),
    InvocationDef(
        "GI-07", "Légion Gobeline", Archetype.GOBLIN, Rarity.RARE,
        t_values(5), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=1, archetype=Archetype.GOBLIN.value)],
        ritual_cost=3, invocation_cost=3,
        requirements=[ArchetypeRequirement(Archetype.GOBLIN, 3)],
    ),
    InvocationDef(
        "GI-08", "Horde Grouillante", Archetype.GOBLIN, Rarity.RARE,
        t_values(6), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=2, archetype=Archetype.GOBLIN.value)],
        ritual_cost=4, invocation_cost=4,
        requirements=[ArchetypeRequirement(Archetype.GOBLIN, 4)],
    ),
    InvocationDef(
        "GI-09", "Marée Verte", Archetype.GOBLIN, Rarity.EPIC,
        t_values(7, 8), [gb(10)], ritual_cost=5, invocation_cost=5,
        requirements=[ArchetypeRequirement(Archetype.GOBLIN, 5)],
    ),
    InvocationDef(
        "GI-10", "Éveil du Dragon", Archetype.DRAGON, Rarity.RARE,
        t_values(11), [gb(6)], ritual_cost=3, invocation_cost=3,
        requirements=[ArchetypeRequirement(Archetype.DRAGON, 2)], min_total_monsters=3,
    ),
    InvocationDef(
        "GI-11", "Seigneur Dragon", Archetype.DRAGON, Rarity.EPIC,
        t_values(10), [gb(7)], ritual_cost=4, invocation_cost=4,
        requirements=[ArchetypeRequirement(Archetype.DRAGON, 2)], min_total_monsters=4,
    ),
    InvocationDef(
        "GI-12", "Armée des Ombres", Archetype.UNDEAD, Rarity.EPIC,
        t_values(9, 3),
        [
            eff(EffectType.GAIN_BLOOD, amount=5, condition_roll=[9]),
            eff(EffectType.RESURRECT_MONSTER, condition_roll=[3]),
        ],
        ritual_cost=4, invocation_cost=4,
        requirements=[ArchetypeRequirement(Archetype.UNDEAD, 4)],
    ),
    # Fusions
    InvocationDef(
        "CF-01", "Ange Déchu", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.DEMON, 2),
            ArchetypeRequirement(Archetype.ANGEL, 2),
        ],
        permanent_effects=[
            (t_values(10), [gb(4)]),
            (t_values(6), [gb(3)]),
        ],
        fusion_effects=[
            eff(EffectType.STEAL_BLOOD, amount=3),
            eff(EffectType.RESURRECT_MONSTER),
        ],
    ),
    InvocationDef(
        "CF-02", "Démon de la Terre", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.DEMON, 2),
            ArchetypeRequirement(Archetype.ELEMENTAL, 2),
        ],
        permanent_effects=[
            (t_values(11), [gb(5)]),
            (t_parity("even"), [gb(2)]),
        ],
        fusion_effects=[gb(8, condition_roll=[2])],
    ),
    InvocationDef(
        "CF-03", "Gobeldragon", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.GOBLIN, 2),
            ArchetypeRequirement(Archetype.DRAGON, 2),
        ],
        permanent_effects=[
            (t_values(5), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=2, archetype=Archetype.GOBLIN.value)]),
            (t_values(12), [gb(6)]),
        ],
        fusion_effects=[eff(EffectType.FREE_RECRUIT)],
    ),
    InvocationDef(
        "CF-04", "Seigneur Funèbre", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=5, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.UNDEAD, 2),
            ArchetypeRequirement(Archetype.DRAGON, 2),
        ],
        permanent_effects=[
            (t_values(3), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=3, archetype=Archetype.UNDEAD.value)]),
            (t_values(11), [gb(5)]),
        ],
        fusion_effects=[gb(5, condition_roll=[2]), eff(EffectType.RESURRECT_MONSTER, amount=2)],
    ),
    InvocationDef(
        "CF-05", "Tempête de Cendres", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.ELEMENTAL, 2),
            ArchetypeRequirement(Archetype.DRAGON, 2),
        ],
        permanent_effects=[
            (t_parity("even"), [gb(3)]),
            (t_values(12), [gb(7)]),
        ],
        fusion_effects=[eff(EffectType.PASSIVE_ON_ODD_ROLL, amount=1)],
    ),
    InvocationDef(
        "CF-06", "Liche Angélique", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.UNDEAD, 2),
            ArchetypeRequirement(Archetype.ANGEL, 2),
        ],
        permanent_effects=[
            (t_values(4), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=2, archetype=Archetype.UNDEAD.value)]),
            (t_values(7), [gb(3)]),
        ],
        fusion_effects=[eff(EffectType.IMMUNE_STEAL)],
    ),
    InvocationDef(
        "CF-07", "Chaman des Ombres", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=4, invocation_cost=4, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.GOBLIN, 2),
            ArchetypeRequirement(Archetype.UNDEAD, 2),
        ],
        permanent_effects=[
            (t_values(5), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=1, archetype=Archetype.GOBLIN.value)]),
            (t_values(8), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=2, archetype=Archetype.UNDEAD.value)]),
        ],
        fusion_effects=[eff(EffectType.AUTO_BLOOD_ON_SACRIFICE, amount=3)],
    ),
    InvocationDef(
        "CF-08", "Titan Primordial", Archetype.CHIMERA, Rarity.EPIC, None, [],
        ritual_cost=5, invocation_cost=5, is_fusion=True,
        requirements=[
            ArchetypeRequirement(Archetype.ELEMENTAL, 3),
            ArchetypeRequirement(Archetype.ANGEL, 2),
        ],
        permanent_effects=[
            (t_parity("even"), [gb(3)]),
            (t_values(6), [eff(EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE, amount=2, archetype=Archetype.ANGEL.value)]),
        ],
        fusion_effects=[eff(EffectType.PASSIVE_END_ROUND, amount=2)],
    ),
    # Légendaires
    InvocationDef(
        "GL-01", "L'Ancien — Ruine Absolue", Archetype.CHIMERA, Rarity.LEGENDARY,
        t_values(10, 11, 12), [gb(6), eff(EffectType.WIN_INSTANTLY, condition_roll=[12])],
        ritual_cost=5, invocation_cost=5, min_total_monsters=5,
    ),
    InvocationDef(
        "GL-02", "Apokalypsis", Archetype.DEMON, Rarity.LEGENDARY,
        t_values(11, 12),
        [
            eff(EffectType.GAIN_BLOOD, amount=8, condition_roll=[11]),
            eff(EffectType.STEAL_BLOOD, amount=5, target="all_enemies", condition_roll=[12]),
        ],
        ritual_cost=5, invocation_cost=5,
        requirements=[ArchetypeRequirement(Archetype.DEMON, 5)],
    ),
    InvocationDef(
        "GL-03", "Jugement Final", Archetype.ANGEL, Rarity.LEGENDARY,
        t_values(2), [gb(10), eff(EffectType.BLOCK_INSTANT_WIN)],
        ritual_cost=5, invocation_cost=5,
        requirements=[ArchetypeRequirement(Archetype.ANGEL, 5)],
    ),
    InvocationDef(
        "GL-04", "Chaos Primordial", Archetype.CHIMERA, Rarity.LEGENDARY,
        t_always(), [gb(3), eff(EffectType.CONDITIONAL_BONUS, amount=10, condition_roll=[2, 12])],
        ritual_cost=6, invocation_cost=5, min_total_monsters=6, min_archetypes=3,
    ),
]

INVOCATION_BY_ID = {i.id: i for i in INVOCATIONS}

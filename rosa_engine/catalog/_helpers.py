"""Helpers pour définir des cartes."""

from __future__ import annotations

from rosa_engine.types import (
    Archetype,
    CardDef,
    CardEffect,
    EffectType,
    Rarity,
    Trigger,
    TriggerKind,
)


def t_values(*values: int) -> Trigger:
    return Trigger(kind=TriggerKind.VALUES, values=list(values))


def t_parity(parity: str) -> Trigger:
    return Trigger(kind=TriggerKind.PARITY, parity=parity)


def t_always() -> Trigger:
    return Trigger(kind=TriggerKind.ALWAYS)


def gb(amount: int, **kw) -> CardEffect:
    return CardEffect(type=EffectType.GAIN_BLOOD, amount=amount, **kw)


def eff(effect_type: EffectType, **kw) -> CardEffect:
    return CardEffect(type=effect_type, **kw)


def monster(
    id: str,
    name: str,
    archetype: Archetype,
    rarity: Rarity,
    trigger: Trigger,
    effects: list[CardEffect],
    description: str = "",
) -> CardDef:
    return CardDef(
        id=id,
        name=name,
        archetype=archetype,
        rarity=rarity,
        trigger=trigger,
        effects=effects,
        description=description,
    )

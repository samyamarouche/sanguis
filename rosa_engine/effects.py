"""Résolution des effets de cartes."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from rosa_engine.catalog import GRIMOIRE_BY_ID, INVOCATION_BY_ID, MONSTER_BY_ID
from rosa_engine.dice import get_rng
from rosa_engine.types import (
    Archetype,
    CardDef,
    CardEffect,
    EffectType,
    InvocationDef,
    LogEntry,
    MonsterInstance,
    PlayerState,
    Trigger,
    TriggerKind,
)

if TYPE_CHECKING:
    from rosa_engine.types import GameState


class EffectContext:
    def __init__(
        self,
        state: GameState,
        player: PlayerState,
        roll: int,
        source_name: str,
        source_id: str = "",
        forced: bool = False,
        target_player_id: str | None = None,
    ):
        self.state = state
        self.player = player
        self.roll = roll
        self.source_name = source_name
        self.source_id = source_id
        self.forced = forced
        self.target_player_id = target_player_id
        self.pending_reactivations: list[tuple[MonsterInstance, CardDef]] = []

    def log(self, message: str, kind: str = "effect") -> None:
        self.state.log.append(
            LogEntry(message=message, player_id=self.player.player_id, kind=kind)
        )

    def count_archetype(self, archetype: str) -> int:
        count = 0
        for m in self.player.army:
            card = MONSTER_BY_ID.get(m.card_id)
            if card and card.archetype and card.archetype.value == archetype:
                count += 1
        return count

    def enemy_players(self) -> list[PlayerState]:
        return [p for p in self.state.players if p.player_id != self.player.player_id]

    def pick_enemy(self) -> PlayerState | None:
        enemies = [p for p in self.enemy_players() if p.army or p.blood > 0]
        if not enemies:
            return None
        if self.target_player_id:
            for e in enemies:
                if e.player_id == self.target_player_id:
                    return e
        return get_rng().choice(enemies)

    def can_steal(self, target: PlayerState) -> bool:
        if target.flags.get("immune_steal"):
            return False
        return True

    def apply_blood(self, amount: int) -> None:
        self.player.blood += amount
        if amount:
            self.log(f"{self.source_name} : +{amount} Sang (total {self.player.blood})")


def trigger_matches(trigger: Trigger | None, roll: int) -> bool:
    if trigger is None:
        return False
    return trigger.matches(roll)


def _trigger_label(trigger: Trigger | None) -> str:
    if not trigger:
        return "—"
    if trigger.kind == TriggerKind.ALWAYS:
        return "toujours"
    if trigger.kind == TriggerKind.PARITY:
        return "pair" if trigger.parity == "even" else "impair"
    if trigger.values:
        return "sur " + "/".join(str(v) for v in sorted(trigger.values))
    return "—"


def _effect_label(effect: CardEffect) -> str:
    if effect.type == EffectType.GAIN_BLOOD:
        return f"+{effect.amount} Sang"
    if effect.type == EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE:
        return f"+{effect.amount} Sang par {effect.archetype}"
    if effect.type == EffectType.STEAL_BLOOD:
        return f"vole {effect.amount} Sang"
    if effect.type == EffectType.RESURRECT_MONSTER:
        return "ressuscite un monstre"
    if effect.type == EffectType.WIN_INSTANTLY:
        return "victoire instantanée"
    if effect.type == EffectType.CONDITIONAL_BONUS:
        extra = f" sur {effect.condition_roll}" if effect.condition_roll else ""
        return f"bonus +{effect.amount}{extra}"
    if effect.type == EffectType.IMMUNE_STEAL:
        return "immunité au vol de Sang"
    if effect.type == EffectType.PASSIVE_END_ROUND:
        return f"+{effect.amount} Sang en fin de manche"
    if effect.type == EffectType.PASSIVE_ON_ODD_ROLL:
        return f"+{effect.amount} Sang sur lancer impair"
    if effect.type == EffectType.AUTO_BLOOD_ON_SACRIFICE:
        return f"+{effect.amount} Sang à chaque sacrifice"
    if effect.type == EffectType.FREE_RECRUIT:
        return "recrutement gratuit"
    return effect.type.value


def describe_invocation_effects(inv: InvocationDef) -> str:
    if inv.is_fusion:
        parts = []
        for trigger, effects in inv.permanent_effects:
            fx = ", ".join(_effect_label(e) for e in effects)
            parts.append(f"{_trigger_label(trigger)} : {fx}")
        if inv.fusion_effects:
            fx = ", ".join(_effect_label(e) for e in inv.fusion_effects)
            parts.append(f"Fusion : {fx}")
        return " | ".join(parts) if parts else "effets passifs"
    trigger = _trigger_label(inv.trigger)
    effects = ", ".join(_effect_label(e) for e in inv.effects) if inv.effects else "—"
    return f"{trigger} → {effects}"


_RITUAL_PASSIVE_EFFECTS = {
    EffectType.IMMUNE_STEAL,
    EffectType.PASSIVE_END_ROUND,
    EffectType.PASSIVE_ON_ODD_ROLL,
    EffectType.AUTO_BLOOD_ON_SACRIFICE,
}


def resolve_ritual_completion(
    state: GameState, player: PlayerState, invocation: InvocationDef
) -> None:
    summary = describe_invocation_effects(invocation)
    state.log.append(
        LogEntry(
            message=f"{invocation.name} complété — {summary}",
            player_id=player.player_id,
            kind="ritual",
        )
    )
    if invocation.is_fusion and invocation.fusion_effects:
        ctx = EffectContext(state, player, 0, invocation.name, invocation.id)
        for effect in invocation.fusion_effects:
            if effect.type in _RITUAL_PASSIVE_EFFECTS:
                resolve_effect(ctx, effect)


def resolve_effect(ctx: EffectContext, effect: CardEffect) -> None:
    if effect.condition_roll and ctx.roll not in effect.condition_roll:
        return

    et = effect.type
    p = ctx.player
    s = ctx.state

    if et == EffectType.GAIN_BLOOD:
        ctx.apply_blood(effect.amount)

    elif et == EffectType.GAIN_BLOOD_PER_SAME_ARCHETYPE:
        arch = effect.archetype or ""
        count = ctx.count_archetype(arch)
        amount = effect.amount * count
        if effect.max_amount is not None:
            amount = min(amount, effect.max_amount)
        ctx.apply_blood(amount)

    elif et == EffectType.GAIN_BLOOD_PER_MONSTER:
        amount = effect.amount * len(p.army)
        ctx.apply_blood(amount)

    elif et == EffectType.GAIN_BLOOD_PER_SACRIFICED:
        count = len(p.sacrificed_this_turn)
        amount = effect.amount * count
        if effect.max_amount is not None:
            amount = min(amount, effect.max_amount)
        ctx.apply_blood(amount)

    elif et == EffectType.GAIN_BLOOD_PER_INVOCATION:
        amount = effect.amount * len(p.invocations)
        ctx.apply_blood(amount)

    elif et == EffectType.GAIN_BLOOD_PER_GRAVEYARD:
        amount = effect.amount * len(p.graveyard)
        ctx.apply_blood(amount)

    elif et == EffectType.CONDITIONAL_BONUS:
        if effect.condition_type == "only_demon":
            demons = ctx.count_archetype(Archetype.DEMON.value)
            if demons == len(p.army) and len(p.army) > 0:
                ctx.apply_blood(effect.amount)
        elif effect.condition_type == "per_angel" and effect.condition_roll:
            if ctx.roll in effect.condition_roll:
                amount = ctx.count_archetype(Archetype.ANGEL.value)
                ctx.apply_blood(amount)
        elif effect.condition_roll and ctx.roll in effect.condition_roll:
            ctx.apply_blood(effect.amount)

    elif et == EffectType.STEAL_BLOOD:
        if p.flags.get("immune_steal"):
            return
        if effect.target == "all_enemies":
            for enemy in ctx.enemy_players():
                if ctx.can_steal(enemy):
                    stolen = min(effect.amount, enemy.blood)
                    enemy.blood -= stolen
                    p.blood += stolen
                    ctx.log(f"{ctx.source_name} vole {stolen} Sang à {enemy.display_name}")
        else:
            enemy = ctx.pick_enemy()
            if enemy and ctx.can_steal(enemy):
                stolen = min(effect.amount, enemy.blood)
                enemy.blood -= stolen
                p.blood += stolen
                ctx.log(f"{ctx.source_name} vole {stolen} Sang à {enemy.display_name}")

    elif et == EffectType.RESURRECT_MONSTER:
        arch = effect.archetype
        candidates = [
            cid
            for cid in p.graveyard
            if not arch
            or (
                MONSTER_BY_ID.get(cid)
                and MONSTER_BY_ID[cid].archetype
                and MONSTER_BY_ID[cid].archetype.value == arch
            )
        ]
        limit = effect.amount if effect.amount else 1
        revived = 0
        for cid in list(candidates):
            if revived >= limit:
                break
            if cid in p.graveyard:
                p.graveyard.remove(cid)
                instance_id = f"{p.player_id}-m-{len(p.army)}-{cid}"
                p.army.append(
                    MonsterInstance(instance_id, cid, len(p.army))
                )
                name = MONSTER_BY_ID[cid].name
                ctx.log(f"{ctx.source_name} ressuscite {name}")
                revived += 1

    elif et == EffectType.ACTIVATE_OTHER_CARDS:
        arch = effect.archetype
        for m in p.army:
            card = MONSTER_BY_ID.get(m.card_id)
            if card and card.archetype and card.archetype.value == arch:
                if card.id != ctx.source_id:
                    resolve_card_effects(ctx, card, m, forced=True)

    elif et == EffectType.DESTROY_ENEMY_MONSTER:
        enemy = ctx.pick_enemy()
        if enemy and enemy.army:
            victim = get_rng().choice(enemy.army)
            enemy.army.remove(victim)
            enemy.graveyard.append(victim.card_id)
            name = MONSTER_BY_ID[victim.card_id].name
            ctx.log(f"{ctx.source_name} détruit {name} de {enemy.display_name}")

    elif et == EffectType.FORCE_ENEMY_SACRIFICE:
        enemy = ctx.pick_enemy()
        if enemy and enemy.army:
            sacrificial = [
                m for m in enemy.army if not m.instance_id in enemy.flags.get("immune_sacrifice_ids", [])
            ]
            if sacrificial:
                victim = get_rng().choice(sacrificial)
                enemy.army.remove(victim)
                enemy.graveyard.append(victim.card_id)
                name = MONSTER_BY_ID[victim.card_id].name
                ctx.log(f"{ctx.source_name} force {enemy.display_name} à sacrifier {name}")

    elif et == EffectType.RECRUIT_ENEMY_SACRIFICE:
        for enemy in ctx.enemy_players():
            if enemy.sacrificed_this_turn:
                cid = enemy.sacrificed_this_turn[-1]
                instance_id = f"{p.player_id}-m-{len(p.army)}-{cid}"
                p.army.append(MonsterInstance(instance_id, cid, len(p.army)))
                name = MONSTER_BY_ID.get(cid, CardDef(cid, cid, None, None, None, [])).name
                ctx.log(f"{ctx.source_name} recrute {name} depuis le sacrifice adverse")
                break

    elif et == EffectType.FREE_RECRUIT:
        s.free_recruit_pending[p.player_id] = True
        ctx.log(f"{ctx.source_name} : prochain recrutement gratuit")

    elif et == EffectType.DISCOUNT_NEXT_RECRUIT:
        s.discount_recruit[p.player_id] = s.discount_recruit.get(p.player_id, 0) + effect.amount
        ctx.log(f"{ctx.source_name} : −{effect.amount} Sang sur le prochain recrutement")

    elif et == EffectType.SELF_SACRIFICE:
        for m in p.army:
            if m.card_id == ctx.source_id or MONSTER_BY_ID.get(m.card_id, CardDef("", "", None, None, None, [])).name == ctx.source_name:
                p.army.remove(m)
                p.graveyard.append(m.card_id)
                p.sacrificed_this_turn.append(m.card_id)
                ctx.log(f"{ctx.source_name} se sacrifie")
                break

    elif et == EffectType.IMMUNE_STEAL:
        p.flags["immune_steal"] = True
        ctx.log(f"{ctx.source_name} : immunité au vol de Sang")

    elif et == EffectType.IMMUNE_SACRIFICE:
        immune_ids = p.flags.setdefault("immune_sacrifice_ids", [])
        for m in p.army:
            if m.card_id == ctx.source_id:
                immune_ids.append(m.instance_id)
        ctx.log(f"{ctx.source_name} : non sacrifiable ce tour")

    elif et == EffectType.CANCEL_ENEMY_STEAL:
        for enemy in ctx.enemy_players():
            enemy.flags["steal_cancelled"] = True
        ctx.log(f"{ctx.source_name} annule le vol adverse ce tour")

    elif et == EffectType.ALL_ENEMIES_LOSE_BLOOD:
        for enemy in ctx.enemy_players():
            enemy.blood = max(0, enemy.blood - effect.amount)
            ctx.log(f"{enemy.display_name} perd {effect.amount} Sang")

    elif et == EffectType.BONUS_ANGELS_THIS_TURN:
        p.flags["angel_bonus"] = p.flags.get("angel_bonus", 0) + effect.amount
        ctx.log(f"{ctx.source_name} : +{effect.amount} Sang pour les Anges ce tour")

    elif et == EffectType.FREE_INVOCATION:
        p.flags["free_invocation"] = True
        ctx.log(f"{ctx.source_name} : une invocation sans coût de points")

    elif et == EffectType.PASSIVE_END_ROUND:
        p.flags["passive_end_round"] = effect.amount

    elif et == EffectType.PASSIVE_ON_ODD_ROLL:
        p.flags["passive_odd_roll"] = effect.amount

    elif et == EffectType.AUTO_BLOOD_ON_SACRIFICE:
        p.flags["auto_blood_on_sacrifice"] = effect.amount

    elif et == EffectType.BLOCK_INSTANT_WIN:
        for enemy in ctx.enemy_players():
            s.block_instant_win_rounds[enemy.player_id] = 2
        ctx.log(f"{ctx.source_name} bloque les victoires instantanées adverses (2 manches)")

    elif et == EffectType.WIN_INSTANTLY:
        if effect.condition_roll and ctx.roll not in effect.condition_roll:
            return
        blocked = s.block_instant_win_rounds.get(p.player_id, 0)
        if blocked > 0:
            ctx.log(f"Victoire instantanée bloquée pour {p.display_name}")
            return
        s.winner_id = p.player_id
        s.finished = True
        ctx.log(f"🏆 {p.display_name} remporte la victoire instantanée !", kind="victory")

    elif et == EffectType.REACTIVATE_ON_SACRIFICE:
        pass  # handled on sacrifice event

    elif et == EffectType.FUSE_BONUS:
        ctx.apply_blood(effect.amount)


def resolve_card_effects(
    ctx: EffectContext,
    card: CardDef,
    monster: MonsterInstance | None = None,
    forced: bool = False,
) -> None:
    if card.trigger and not forced:
        if not trigger_matches(card.trigger, ctx.roll):
            return
    source_id = monster.instance_id if monster else card.id
    for effect in card.effects:
        if effect.type == EffectType.STEAL_BLOOD and ctx.player.flags.get("steal_cancelled"):
            continue
        resolve_effect(ctx, effect)


def resolve_grimoire(state: GameState, player: PlayerState, roll: int) -> None:
    grimoire = GRIMOIRE_BY_ID.get(player.grimoire_id)
    if not grimoire:
        return
    ctx = EffectContext(state, player, roll, grimoire.name, grimoire.id)
    resolve_card_effects(ctx, grimoire)


def resolve_monster(state: GameState, player: PlayerState, roll: int, monster: MonsterInstance) -> None:
    card = MONSTER_BY_ID.get(monster.card_id)
    if not card:
        return
    ctx = EffectContext(state, player, roll, card.name, card.id)
    resolve_card_effects(ctx, card, monster)
    bonus = player.flags.get("angel_bonus", 0)
    if bonus and card.archetype == Archetype.ANGEL:
        ctx.apply_blood(bonus)


def resolve_invocation(
    state: GameState,
    player: PlayerState,
    roll: int,
    inv: InvocationDef,
    target_player_id: str | None = None,
) -> None:
    ctx = EffectContext(
        state, player, roll, inv.name, inv.id, target_player_id=target_player_id
    )
    if inv.is_fusion:
        for trigger, effects in inv.permanent_effects:
            if trigger_matches(trigger, roll):
                for effect in effects:
                    resolve_effect(ctx, effect)
        if inv.fusion_effects:
            for effect in inv.fusion_effects:
                if effect.condition_roll and roll not in effect.condition_roll:
                    if effect.type != EffectType.FREE_RECRUIT and effect.type != EffectType.IMMUNE_STEAL:
                        continue
                resolve_effect(ctx, effect)
    else:
        if not inv.trigger or not trigger_matches(inv.trigger, roll):
            return
        active = [
            _effect_label(e)
            for e in inv.effects
            if not e.condition_roll or roll in e.condition_roll
        ]
        if active:
            ctx.log(f"{inv.name} ({_trigger_label(inv.trigger)}) : {', '.join(active)}")
        resolve_card_effects(ctx, inv)


def resolve_dice_phase(
    state: GameState,
    player: PlayerState,
    roll: int,
    target_player_id: str | None = None,
) -> None:
    resolve_grimoire(state, player, roll)
    for monster in list(player.army):
        resolve_monster(state, player, roll, monster)
    for inv_inst in player.invocations:
        inv = INVOCATION_BY_ID.get(inv_inst.card_id)
        if inv:
            resolve_invocation(state, player, roll, inv, target_player_id)

    if player.flags.get("passive_odd_roll") and roll % 2 != 0:
        bonus = player.flags["passive_odd_roll"]
        player.blood += bonus
        state.log.append(
            LogEntry(
                f"Bonus passif impair : +{bonus} Sang",
                player_id=player.player_id,
                kind="effect",
            )
        )


def on_sacrifice(state: GameState, player: PlayerState, card_ids: list[str]) -> None:
    auto = player.flags.get("auto_blood_on_sacrifice")
    if auto:
        player.blood += auto
        state.log.append(
            LogEntry(
                f"Sacrifice automatique : +{auto} Sang",
                player_id=player.player_id,
                kind="effect",
            )
        )
    for m in list(player.army):
        card = MONSTER_BY_ID.get(m.card_id)
        if card:
            for effect in card.effects:
                if effect.type == EffectType.REACTIVATE_ON_SACRIFICE:
                    state.log.append(
                        LogEntry(
                            f"{card.name} se réactive suite à un sacrifice",
                            player_id=player.player_id,
                            kind="effect",
                        )
                    )
                    ctx = EffectContext(state, player, state.current_player.turn_dice_sum or 7, card.name, card.id)
                    resolve_card_effects(ctx, card, m, forced=True)

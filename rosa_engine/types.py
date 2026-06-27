"""Types et constantes du moteur Sanguis."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# --- Constantes CDC §3.1 ---
INITIAL_BLOOD = 8
RECRUIT_COST = 4
VICTORY_BLOOD = 40
VICTORY_INVOCATION_POINTS = 15  # Seuil victoire ET verrouillage des rituels (>=15 : plus de rituel)
PIT_SIZE = 5
MIN_PLAYERS = 2
MAX_PLAYERS = 5
DECK_COPIES = 3


class Archetype(str, Enum):
    DEMON = "demon"
    ANGEL = "angel"
    GOBLIN = "goblin"
    DRAGON = "dragon"
    UNDEAD = "undead"
    ELEMENTAL = "elemental"
    CHIMERA = "chimera"


class Rarity(str, Enum):
    COMMON = "common"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


class Phase(str, Enum):
    ROLL_DICE = "rollDice"
    RECRUIT = "recruitOrSkip"
    RITUAL = "ritualOrSkip"
    END_TURN = "endTurn"


class EffectType(str, Enum):
    GAIN_BLOOD = "gainBlood"
    GAIN_BLOOD_PER_SAME_ARCHETYPE = "gainBloodPerSameArchetype"
    GAIN_BLOOD_PER_MONSTER = "gainBloodPerMonster"
    GAIN_BLOOD_PER_SACRIFICED = "gainBloodPerSacrificed"
    GAIN_BLOOD_PER_INVOCATION = "gainBloodPerInvocation"
    GAIN_BLOOD_PER_GRAVEYARD = "gainBloodPerGraveyard"
    ACTIVATE_OTHER_CARDS = "activateOtherCards"
    STEAL_BLOOD = "stealBlood"
    RESURRECT_MONSTER = "resurrectMonster"
    FUSE_BONUS = "fuseBonus"
    WIN_INSTANTLY = "winInstantly"
    # Extensions catalogue
    FORCE_ENEMY_SACRIFICE = "forceEnemySacrifice"
    RECRUIT_ENEMY_SACRIFICE = "recruitEnemySacrifice"
    DESTROY_ENEMY_MONSTER = "destroyEnemyMonster"
    FREE_RECRUIT = "freeRecruit"
    DISCOUNT_NEXT_RECRUIT = "discountNextRecruit"
    SELF_SACRIFICE = "selfSacrifice"
    IMMUNE_STEAL = "immuneSteal"
    IMMUNE_SACRIFICE = "immuneSacrifice"
    CANCEL_ENEMY_STEAL = "cancelEnemySteal"
    REACTIVATE_ON_SACRIFICE = "reactivateOnSacrifice"
    ALL_ENEMIES_LOSE_BLOOD = "allEnemiesLoseBlood"
    FREE_INVOCATION = "freeInvocation"
    PASSIVE_END_ROUND = "passiveEndRound"
    PASSIVE_ON_ODD_ROLL = "passiveOnOddRoll"
    AUTO_BLOOD_ON_SACRIFICE = "autoBloodOnSacrifice"
    BLOCK_INSTANT_WIN = "blockInstantWin"
    BONUS_ANGELS_THIS_TURN = "bonusAngelsThisTurn"
    CONDITIONAL_BONUS = "conditionalBonus"


class TriggerKind(str, Enum):
    VALUES = "values"
    PARITY = "parity"
    ALWAYS = "always"


@dataclass
class Trigger:
    kind: TriggerKind
    values: list[int] = field(default_factory=list)
    parity: str | None = None  # "even" | "odd"

    def matches(self, roll: int, effective_roll: int | None = None) -> bool:
        value = effective_roll if effective_roll is not None else roll
        if self.kind == TriggerKind.ALWAYS:
            return True
        if self.kind == TriggerKind.PARITY:
            if self.parity == "even":
                return value % 2 == 0
            if self.parity == "odd":
                return value % 2 != 0
        if self.kind == TriggerKind.VALUES:
            return value in self.values
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "values": self.values,
            "parity": self.parity,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Trigger:
        return cls(
            kind=TriggerKind(data["kind"]),
            values=data.get("values", []),
            parity=data.get("parity"),
        )


@dataclass
class CardEffect:
    type: EffectType
    amount: int = 0
    archetype: str | None = None
    max_amount: int | None = None
    target: str = "random_enemy"  # random_enemy | all_enemies | self
    condition_roll: list[int] | None = None
    condition_type: str | None = None  # e.g. "only_demon"

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"type": self.type.value, "amount": self.amount}
        if self.archetype:
            d["archetype"] = self.archetype
        if self.max_amount is not None:
            d["max_amount"] = self.max_amount
        if self.target:
            d["target"] = self.target
        if self.condition_roll:
            d["condition_roll"] = self.condition_roll
        if self.condition_type:
            d["condition_type"] = self.condition_type
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CardEffect:
        return cls(
            type=EffectType(data["type"]),
            amount=data.get("amount", 0),
            archetype=data.get("archetype"),
            max_amount=data.get("max_amount"),
            target=data.get("target", "random_enemy"),
            condition_roll=data.get("condition_roll"),
            condition_type=data.get("condition_type"),
        )


@dataclass
class CardDef:
    id: str
    name: str
    archetype: Archetype | None
    rarity: Rarity | None
    trigger: Trigger | None
    effects: list[CardEffect]
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "archetype": self.archetype.value if self.archetype else None,
            "rarity": self.rarity.value if self.rarity else None,
            "trigger": self.trigger.to_dict() if self.trigger else None,
            "effects": [e.to_dict() for e in self.effects],
            "description": self.description,
        }


@dataclass
class ArchetypeRequirement:
    archetype: Archetype
    count: int


@dataclass
class InvocationDef(CardDef):
    ritual_cost: int = 0
    invocation_cost: int = 0
    requirements: list[ArchetypeRequirement] = field(default_factory=list)
    min_total_monsters: int = 0
    min_archetypes: int = 0
    is_fusion: bool = False
    fusion_effects: list[CardEffect] = field(default_factory=list)
    permanent_effects: list[tuple[Trigger, list[CardEffect]]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        from rosa_engine.fusion import format_recipe

        d = super().to_dict()
        d.update(
            {
                "ritual_cost": self.ritual_cost,
                "invocation_cost": self.invocation_cost,
                "requirements": [
                    {"archetype": r.archetype.value, "count": r.count}
                    for r in self.requirements
                ],
                "min_total_monsters": self.min_total_monsters,
                "min_archetypes": self.min_archetypes,
                "is_fusion": self.is_fusion,
                "fusion_effects": [e.to_dict() for e in self.fusion_effects],
                "recipe_text": format_recipe(self),
            }
        )
        return d


@dataclass
class MonsterInstance:
    instance_id: str
    card_id: str
    recruited_order: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "card_id": self.card_id,
            "recruited_order": self.recruited_order,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MonsterInstance:
        return cls(
            instance_id=data["instance_id"],
            card_id=data["card_id"],
            recruited_order=data["recruited_order"],
        )


@dataclass
class InvocationInstance:
    card_id: str
    invocation_cost: int

    def to_dict(self) -> dict[str, Any]:
        return {"card_id": self.card_id, "invocation_cost": self.invocation_cost}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InvocationInstance:
        return cls(card_id=data["card_id"], invocation_cost=data["invocation_cost"])


@dataclass
class PlayerState:
    player_id: str
    display_name: str
    blood: int = INITIAL_BLOOD
    grimoire_id: str = ""
    army: list[MonsterInstance] = field(default_factory=list)
    graveyard: list[str] = field(default_factory=list)  # card_ids
    invocations: list[InvocationInstance] = field(default_factory=list)
    completed_invocation_ids: list[str] = field(default_factory=list)
    turn_dice_sum: int | None = None
    turn_dice_roll: tuple[int, int] | None = None
    sacrificed_this_turn: list[str] = field(default_factory=list)
    flags: dict[str, Any] = field(default_factory=dict)

    @property
    def invocation_points(self) -> int:
        return sum(i.invocation_cost for i in self.invocations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "player_id": self.player_id,
            "display_name": self.display_name,
            "blood": self.blood,
            "grimoire_id": self.grimoire_id,
            "army": [m.to_dict() for m in self.army],
            "graveyard": self.graveyard,
            "invocations": [i.to_dict() for i in self.invocations],
            "completed_invocation_ids": self.completed_invocation_ids,
            "invocation_points": self.invocation_points,
            "turn_dice_sum": self.turn_dice_sum,
            "turn_dice_roll": self.turn_dice_roll,
            "sacrificed_this_turn": self.sacrificed_this_turn,
            "flags": self.flags,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PlayerState:
        return cls(
            player_id=data["player_id"],
            display_name=data["display_name"],
            blood=data.get("blood", INITIAL_BLOOD),
            grimoire_id=data.get("grimoire_id", ""),
            army=[MonsterInstance.from_dict(m) for m in data.get("army", [])],
            graveyard=data.get("graveyard", []),
            invocations=[
                InvocationInstance.from_dict(i) for i in data.get("invocations", [])
            ],
            completed_invocation_ids=data.get("completed_invocation_ids", []),
            turn_dice_sum=data.get("turn_dice_sum"),
            turn_dice_roll=tuple(data["turn_dice_roll"])
            if data.get("turn_dice_roll")
            else None,
            sacrificed_this_turn=data.get("sacrificed_this_turn", []),
            flags=data.get("flags", {}),
        )


@dataclass
class LogEntry:
    message: str
    player_id: str | None = None
    kind: str = "info"

    def to_dict(self) -> dict[str, Any]:
        return {"message": self.message, "player_id": self.player_id, "kind": self.kind}


@dataclass
class GameState:
    game_id: str
    players: list[PlayerState]
    turn_order: list[int]  # indices into players
    current_player_index: int = 0
    phase: Phase = Phase.ROLL_DICE
    round_number: int = 1
    pit: list[str] = field(default_factory=list)  # card_ids
    deck: list[str] = field(default_factory=list)
    log: list[LogEntry] = field(default_factory=list)
    winner_id: str | None = None
    finished: bool = False
    seed: int | None = None
    discount_recruit: dict[str, int] = field(default_factory=dict)  # player_id -> discount
    free_recruit_pending: dict[str, bool] = field(default_factory=dict)
    block_instant_win_rounds: dict[str, int] = field(default_factory=dict)

    @property
    def current_player(self) -> PlayerState:
        idx = self.turn_order[self.current_player_index]
        return self.players[idx]

    def player_by_id(self, player_id: str) -> PlayerState | None:
        for p in self.players:
            if p.player_id == player_id:
                return p
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_id": self.game_id,
            "players": [p.to_dict() for p in self.players],
            "turn_order": self.turn_order,
            "current_player_index": self.current_player_index,
            "current_player_id": self.current_player.player_id,
            "phase": self.phase.value,
            "round_number": self.round_number,
            "pit": self.pit,
            "deck_count": len(self.deck),
            "log": [e.to_dict() for e in self.log[-50:]],
            "winner_id": self.winner_id,
            "finished": self.finished,
            "seed": self.seed,
            "discount_recruit": self.discount_recruit,
            "free_recruit_pending": self.free_recruit_pending,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GameState:
        return cls(
            game_id=data["game_id"],
            players=[PlayerState.from_dict(p) for p in data["players"]],
            turn_order=data["turn_order"],
            current_player_index=data.get("current_player_index", 0),
            phase=Phase(data.get("phase", Phase.ROLL_DICE.value)),
            round_number=data.get("round_number", 1),
            pit=data.get("pit", []),
            deck=data.get("deck", []),
            log=[LogEntry(**e) for e in data.get("log", [])],
            winner_id=data.get("winner_id"),
            finished=data.get("finished", False),
            seed=data.get("seed"),
            discount_recruit=data.get("discount_recruit", {}),
            free_recruit_pending=data.get("free_recruit_pending", {}),
            block_instant_win_rounds=data.get("block_instant_win_rounds", {}),
        )


@dataclass
class GameAction:
    type: str
    pit_index: int | None = None
    monster_instance_ids: list[str] = field(default_factory=list)
    invocation_id: str | None = None
    target_player_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"type": self.type}
        if self.pit_index is not None:
            d["pit_index"] = self.pit_index
        if self.monster_instance_ids:
            d["monster_instance_ids"] = self.monster_instance_ids
        if self.invocation_id:
            d["invocation_id"] = self.invocation_id
        if self.target_player_id:
            d["target_player_id"] = self.target_player_id
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GameAction:
        return cls(
            type=data["type"],
            pit_index=data.get("pit_index"),
            monster_instance_ids=data.get("monster_instance_ids", []),
            invocation_id=data.get("invocation_id"),
            target_player_id=data.get("target_player_id"),
        )


@dataclass
class LegalActions:
    can_roll_dice: bool = False
    can_recruit: list[int] = field(default_factory=list)
    can_skip_recruit: bool = False
    can_ritual: list[str] = field(default_factory=list)
    ritual_options: list[dict[str, Any]] = field(default_factory=list)
    can_skip_ritual: bool = False
    can_end_turn: bool = False
    needs_target: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "can_roll_dice": self.can_roll_dice,
            "can_recruit": self.can_recruit,
            "can_skip_recruit": self.can_skip_recruit,
            "can_ritual": self.can_ritual,
            "ritual_options": self.ritual_options,
            "can_skip_ritual": self.can_skip_ritual,
            "can_end_turn": self.can_end_turn,
            "needs_target": self.needs_target,
        }

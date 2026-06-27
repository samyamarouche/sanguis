"""Moteur de jeu principal."""

from __future__ import annotations

import uuid
from copy import deepcopy

from rosa_engine.catalog import (
    GRIMOIRES,
    INVOCATION_BY_ID,
    MONSTER_BY_ID,
    MONSTERS,
)
from rosa_engine.dice import get_rng, init_rng, roll_2d6, roll_d6
from rosa_engine.effects import on_sacrifice, resolve_dice_phase, resolve_ritual_completion
from rosa_engine.fusion import get_available_rituals, get_ritual_options, validate_ritual_monsters
from rosa_engine.types import (
    DECK_COPIES,
    INITIAL_BLOOD,
    PIT_SIZE,
    RECRUIT_COST,
    GameAction,
    GameState,
    InvocationInstance,
    LegalActions,
    LogEntry,
    MonsterInstance,
    Phase,
    PlayerState,
)
from rosa_engine.victory import check_victory_after_dice


class GameEngine:
    def __init__(self, state: GameState | None = None):
        self.state = state

    @staticmethod
    def create_game(
        player_specs: list[tuple[str, str]],
        seed: int | None = None,
        game_id: str | None = None,
    ) -> GameEngine:
        init_rng(seed)
        rng = get_rng()
        gid = game_id or str(uuid.uuid4())[:8]

        players: list[PlayerState] = []
        grimoire_pool = [g.id for g in GRIMOIRES]
        rng.shuffle(grimoire_pool)

        for i, (pid, name) in enumerate(player_specs):
            grimoire_id = grimoire_pool[i % len(grimoire_pool)]
            players.append(
                PlayerState(
                    player_id=pid,
                    display_name=name,
                    blood=INITIAL_BLOOD,
                    grimoire_id=grimoire_id,
                )
            )

        deck: list[str] = []
        for m in MONSTERS:
            deck.extend([m.id] * DECK_COPIES)
        rng.shuffle(deck)

        turn_rolls = [(i, roll_d6()) for i in range(len(players))]
        turn_rolls.sort(key=lambda x: (x[1], x[0]))
        turn_order = [i for i, _ in turn_rolls]

        state = GameState(
            game_id=gid,
            players=players,
            turn_order=turn_order,
            current_player_index=0,
            phase=Phase.ROLL_DICE,
            round_number=1,
            deck=deck,
            seed=seed,
        )

        for idx, roll in turn_rolls:
            state.log.append(
                LogEntry(
                    message=f"{players[idx].display_name} tire {roll} pour l'ordre",
                    player_id=players[idx].player_id,
                )
            )

        engine = GameEngine(state)
        engine._fill_pit()
        state.log.append(
            LogEntry(
                message=f"La partie commence — {players[turn_order[0]].display_name} joue en premier"
            )
        )
        return engine

    def _fill_pit(self) -> None:
        while len(self.state.pit) < PIT_SIZE:
            if not self.state.deck:
                self._reshuffle_deck()
            if self.state.deck:
                self.state.pit.append(self.state.deck.pop())

    def _reshuffle_deck(self) -> None:
        rng = get_rng()
        deck: list[str] = []
        for m in MONSTERS:
            deck.extend([m.id] * DECK_COPIES)
        rng.shuffle(deck)
        self.state.deck = deck
        self.state.log.append(LogEntry(message="La pioche est reconstruite et mélangée"))

    def get_state(self) -> GameState:
        return self.state

    def get_legal_actions(self, player_id: str) -> LegalActions:
        legal = LegalActions()
        if self.state.finished:
            return legal

        current = self.state.current_player
        if current.player_id != player_id:
            return legal

        phase = self.state.phase
        if phase == Phase.ROLL_DICE:
            legal.can_roll_dice = True
        elif phase == Phase.RECRUIT:
            legal.can_skip_recruit = True
            cost_base = RECRUIT_COST
            discount = self.state.discount_recruit.get(player_id, 0)
            free = self.state.free_recruit_pending.get(player_id, False)
            for i in range(len(self.state.pit)):
                actual_cost = 0 if free else max(0, cost_base - discount)
                if current.blood >= actual_cost or free:
                    legal.can_recruit.append(i)
        elif phase == Phase.RITUAL:
            legal.can_skip_ritual = True
            legal.ritual_options = get_ritual_options(current)
            legal.can_ritual = [str(o["id"]) for o in legal.ritual_options]
        elif phase == Phase.END_TURN:
            legal.can_end_turn = True

        return legal

    def dispatch(self, player_id: str, action: GameAction) -> tuple[bool, str]:
        if self.state.finished:
            return False, "Partie terminée"

        current = self.state.current_player
        if current.player_id != player_id:
            return False, "NOT_YOUR_TURN"

        handlers = {
            "rollDice": self._roll_dice,
            "recruit": self._recruit,
            "recruitOrSkip": self._skip_recruit,
            "ritual": self._ritual,
            "ritualOrSkip": self._skip_ritual,
            "endTurn": self._end_turn,
        }
        handler = handlers.get(action.type)
        if not handler:
            return False, "INVALID_ACTION"
        return handler(action)

    def _roll_dice(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.ROLL_DICE:
            return False, "INVALID_ACTION"

        player = self.state.current_player
        d1, d2, total = roll_2d6()
        player.turn_dice_roll = (d1, d2)
        player.turn_dice_sum = total
        player.flags.pop("steal_cancelled", None)
        player.flags.pop("immune_sacrifice_ids", None)
        player.flags.pop("angel_bonus", None)

        self.state.log.append(
            LogEntry(
                message=f"{player.display_name} lance {d1}+{d2}={total}",
                player_id=player.player_id,
                kind="dice",
            )
        )

        resolve_dice_phase(self.state, player, total, action.target_player_id)

        if not self.state.finished:
            check_victory_after_dice(self.state, player)

        if self.state.finished:
            return True, ""

        self.state.phase = Phase.RECRUIT
        return True, ""

    def _recruit(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.RECRUIT:
            return False, "INVALID_ACTION"
        if action.pit_index is None:
            return False, "INVALID_ACTION"

        player = self.state.current_player
        if action.pit_index < 0 or action.pit_index >= len(self.state.pit):
            return False, "INVALID_ACTION"

        free = self.state.free_recruit_pending.pop(player.player_id, False)
        discount = self.state.discount_recruit.pop(player.player_id, 0)
        cost = 0 if free else max(0, RECRUIT_COST - discount)

        if player.blood < cost:
            return False, "Pas assez de Sang"

        card_id = self.state.pit.pop(action.pit_index)
        player.blood -= cost
        card = MONSTER_BY_ID[card_id]
        instance_id = f"{player.player_id}-m-{uuid.uuid4().hex[:6]}"
        player.army.append(
            MonsterInstance(instance_id, card_id, len(player.army))
        )
        self.state.log.append(
            LogEntry(
                message=f"{player.display_name} recrute {card.name} (−{cost} Sang)",
                player_id=player.player_id,
                kind="recruit",
            )
        )
        self._fill_pit()
        return True, ""

    def _skip_recruit(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.RECRUIT:
            return False, "INVALID_ACTION"
        self.state.phase = Phase.RITUAL
        return True, ""

    def _ritual(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.RITUAL:
            return False, "INVALID_ACTION"
        if not action.invocation_id or not action.monster_instance_ids:
            return False, "INVALID_ACTION"

        player = self.state.current_player
        invocation = INVOCATION_BY_ID.get(action.invocation_id)
        if not invocation:
            return False, "INVALID_ACTION"

        ok, msg = validate_ritual_monsters(
            player, action.monster_instance_ids, invocation
        )
        if not ok:
            return False, msg

        sacrificed_cards: list[str] = []
        for mid in action.monster_instance_ids:
            for m in player.army:
                if m.instance_id == mid:
                    player.army.remove(m)
                    player.graveyard.append(m.card_id)
                    player.sacrificed_this_turn.append(m.card_id)
                    sacrificed_cards.append(m.card_id)
                    break

        on_sacrifice(self.state, player, sacrificed_cards)

        inv_cost = invocation.invocation_cost
        if player.flags.pop("free_invocation", False):
            inv_cost = 0

        player.invocations.append(
            InvocationInstance(action.invocation_id, inv_cost)
        )
        player.completed_invocation_ids.append(action.invocation_id)

        resolve_ritual_completion(self.state, player, invocation)

        self.state.phase = Phase.END_TURN
        return True, ""

    def _skip_ritual(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.RITUAL:
            return False, "INVALID_ACTION"
        self.state.phase = Phase.END_TURN
        return True, ""

    def _end_turn(self, action: GameAction) -> tuple[bool, str]:
        if self.state.phase != Phase.END_TURN:
            return False, "INVALID_ACTION"

        player = self.state.current_player
        player.sacrificed_this_turn = []

        next_idx = (self.state.current_player_index + 1) % len(self.state.turn_order)
        if next_idx == 0:
            self._end_round()
        else:
            self.state.current_player_index = next_idx
            self.state.phase = Phase.ROLL_DICE

        return True, ""

    def _end_round(self) -> None:
        self.state.round_number += 1
        sums = []
        for idx in self.state.turn_order:
            p = self.state.players[idx]
            s = p.turn_dice_sum if p.turn_dice_sum is not None else 99
            sums.append((idx, s))
        for p in self.state.players:
            p.turn_dice_sum = None
            p.turn_dice_roll = None
        sums.sort(key=lambda x: (x[1], x[0]))
        self.state.turn_order = [i for i, _ in sums]
        self.state.current_player_index = 0
        self.state.phase = Phase.ROLL_DICE

        for pid, rounds in list(self.state.block_instant_win_rounds.items()):
            if rounds > 0:
                self.state.block_instant_win_rounds[pid] = rounds - 1

        for p in self.state.players:
            bonus = p.flags.get("passive_end_round")
            if bonus:
                p.blood += bonus
                self.state.log.append(
                    LogEntry(
                        message=f"{p.display_name} gagne +{bonus} Sang (fin de manche)",
                        player_id=p.player_id,
                        kind="effect",
                    )
                )

        first = self.state.players[self.state.turn_order[0]]
        self.state.log.append(
            LogEntry(
                message=f"Manche {self.state.round_number} — {first.display_name} commence"
            )
        )

    def clone(self) -> GameEngine:
        return GameEngine(deepcopy(self.state))

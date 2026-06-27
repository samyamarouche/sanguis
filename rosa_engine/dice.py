"""Tirage de dés avec graine optionnelle."""

from __future__ import annotations

import os
import random
from typing import Callable

_rng: random.Random | None = None
_roll_override: Callable[[], tuple[int, int]] | None = None


def init_rng(seed: int | None = None) -> None:
    global _rng
    env_seed = os.environ.get("ROSA_GAME_SEED", "").strip()
    if seed is not None:
        _rng = random.Random(seed)
    elif env_seed:
        _rng = random.Random(int(env_seed))
    else:
        _rng = random.Random()


def set_roll_override(fn: Callable[[], tuple[int, int]] | None) -> None:
    global _roll_override
    _roll_override = fn


def get_rng() -> random.Random:
    global _rng
    if _rng is None:
        init_rng()
    assert _rng is not None
    return _rng


def roll_d6() -> int:
    return get_rng().randint(1, 6)


def roll_2d6() -> tuple[int, int, int]:
    if _roll_override:
        d1, d2 = _roll_override()
    else:
        d1, d2 = roll_d6(), roll_d6()
    return d1, d2, d1 + d2

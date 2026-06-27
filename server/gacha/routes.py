import random
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from rosa_engine.catalog.collectibles import ALL_COLLECTIBLES, RARITY_WEIGHTS
from rosa_engine.types import Rarity
from server.auth.routes import get_current_user
from server.config import GACHA_DUPLICATE_REFUND_PERCENT, GACHA_PULL_COST
from server.db.database import get_db

router = APIRouter(prefix="/api", tags=["collection"])


@router.get("/collection")
async def get_collection(user: dict = Depends(get_current_user)):
    db = await get_db()
    try:
        async with db.execute(
            "SELECT card_id FROM collection WHERE user_id = ?",
            (user["id"],),
        ) as cursor:
            owned = {row["card_id"] async for row in cursor}

        async with db.execute(
            "SELECT gems FROM users WHERE id = ?", (user["id"],)
        ) as cursor:
            gems = (await cursor.fetchone())["gems"]

        cards = []
        for c in ALL_COLLECTIBLES:
            cards.append({**c, "owned": c["id"] in owned})

        return {"gems": gems, "cards": cards}
    finally:
        await db.close()


@router.post("/gacha/pull")
async def gacha_pull(user: dict = Depends(get_current_user)):
    db = await get_db()
    try:
        async with db.execute(
            "SELECT gems FROM users WHERE id = ?", (user["id"],)
        ) as cursor:
            gems = (await cursor.fetchone())["gems"]

        if gems < GACHA_PULL_COST:
            raise HTTPException(status_code=400, detail="Gemmes insuffisantes")

        card = _pull_random_card()
        async with db.execute(
            "SELECT 1 FROM collection WHERE user_id = ? AND card_id = ?",
            (user["id"], card["id"]),
        ) as cursor:
            duplicate = await cursor.fetchone() is not None

        new_gems = gems - GACHA_PULL_COST
        if duplicate:
            refund = int(GACHA_PULL_COST * GACHA_DUPLICATE_REFUND_PERCENT / 100)
            new_gems += refund
        else:
            await db.execute(
                "INSERT INTO collection (user_id, card_id) VALUES (?, ?)",
                (user["id"], card["id"]),
            )

        await db.execute(
            "UPDATE users SET gems = ? WHERE id = ?", (new_gems, user["id"])
        )
        await db.commit()

        return {
            "card": card,
            "duplicate": duplicate,
            "gems": new_gems,
        }
    finally:
        await db.close()


def _pull_random_card() -> dict:
    rarities = list(RARITY_WEIGHTS.keys())
    weights = [RARITY_WEIGHTS[r] for r in rarities]
    chosen_rarity = random.choices(rarities, weights=weights, k=1)[0]
    pool = [c for c in ALL_COLLECTIBLES if c["rarity"] == chosen_rarity.value]
    if not pool:
        pool = ALL_COLLECTIBLES
    return random.choice(pool)


async def award_gems(user_id: int, amount: int) -> None:
    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET gems = gems + ? WHERE id = ?", (amount, user_id)
        )
        await db.commit()
    finally:
        await db.close()

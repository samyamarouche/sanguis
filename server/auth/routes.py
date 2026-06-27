import re
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException

from server.auth.jwt_utils import create_token, decode_token, hash_password, verify_password
from server.db.database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,24}$")
DISPLAY_RE = re.compile(r"^.{2,20}$")


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    token = authorization[7:]
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="UNAUTHORIZED")
    db = await get_db()
    try:
        async with db.execute(
            "SELECT id, username, display_name, gems FROM users WHERE id = ?",
            (int(payload["sub"]),),
        ) as cursor:
            row = await cursor.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="UNAUTHORIZED")
        return dict(row)
    finally:
        await db.close()


@router.post("/register")
async def register(body: dict):
    username = body.get("username", "").strip()
    password = body.get("password", "")
    display_name = body.get("display_name", "").strip()

    if not USERNAME_RE.match(username):
        raise HTTPException(status_code=400, detail="Identifiant invalide (3-24 alphanum + _)")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Mot de passe trop court (min 8)")
    if not DISPLAY_RE.match(display_name):
        raise HTTPException(status_code=400, detail="Pseudo invalide (2-20 caractères)")

    db = await get_db()
    try:
        try:
            await db.execute(
                "INSERT INTO users (username, password_hash, display_name, gems) VALUES (?, ?, ?, 0)",
                (username, hash_password(password), display_name),
            )
            await db.commit()
        except Exception:
            raise HTTPException(status_code=400, detail="Identifiant déjà utilisé")

        async with db.execute(
            "SELECT id, username, display_name, gems FROM users WHERE username = ?",
            (username,),
        ) as cursor:
            user = dict(await cursor.fetchone())

        token = create_token(user["id"], user["username"])
        return {"token": token, "user": _user_response(user)}
    finally:
        await db.close()


@router.post("/login")
async def login(body: dict):
    username = body.get("username", "").strip()
    password = body.get("password", "")

    db = await get_db()
    try:
        async with db.execute(
            "SELECT id, username, display_name, gems, password_hash FROM users WHERE username = ?",
            (username,),
        ) as cursor:
            row = await cursor.fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Identifiants incorrects")

        user = dict(row)
        del user["password_hash"]
        token = create_token(user["id"], user["username"])
        return {"token": token, "user": _user_response(user)}
    finally:
        await db.close()


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"user": _user_response(user)}


@router.patch("/profile")
async def update_profile(body: dict, user: dict = Depends(get_current_user)):
    display_name = body.get("display_name", "").strip()
    if not DISPLAY_RE.match(display_name):
        raise HTTPException(status_code=400, detail="Pseudo invalide")

    db = await get_db()
    try:
        await db.execute(
            "UPDATE users SET display_name = ? WHERE id = ?",
            (display_name, user["id"]),
        )
        await db.commit()
        user["display_name"] = display_name
        return {"user": _user_response(user)}
    finally:
        await db.close()


def _user_response(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "gems": user["gems"],
    }

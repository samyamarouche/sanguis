from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles

from server.auth.routes import router as auth_router
from server.db.database import init_db
from server.gacha.routes import router as gacha_router
from server.ws_handler import handle_websocket

CLIENT_DIR = Path(__file__).resolve().parent.parent / "client"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Sanguis API", version="0.1.0", lifespan=lifespan)

app.include_router(auth_router)
app.include_router(gacha_router)


@app.get("/health")
async def health():
    return {"status": "ok", "game": "sanguis"}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str = ""):
    await handle_websocket(ws, token)


if CLIENT_DIR.exists():
    app.mount("/", StaticFiles(directory=str(CLIENT_DIR), html=True), name="static")

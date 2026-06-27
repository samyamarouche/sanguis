import os

DATABASE_PATH = os.environ.get("DATABASE_PATH", "/app/data/rosa.db")
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 72
WIN_REWARD_GEMS = int(os.environ.get("WIN_REWARD_GEMS", "150"))
GACHA_PULL_COST = int(os.environ.get("GACHA_PULL_COST", "60"))
GACHA_DUPLICATE_REFUND_PERCENT = int(
    os.environ.get("GACHA_DUPLICATE_REFUND_PERCENT", "20")
)

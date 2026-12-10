"""Entry point FastAPI: health check + webhook Telegram."""

import logging

from fastapi import FastAPI

from app.config import get_settings
from app.telegram.webhook import router as telegram_router

settings = get_settings()
logging.basicConfig(level=settings.log_level)
# httpx mencatat URL request di level INFO; URL Bot API memuat token -> jangan sampai masuk log
logging.getLogger("httpx").setLevel(logging.WARNING)

app = FastAPI(title="Kopi Rindang Business & Data Assistant", version="0.1.0")
app.include_router(telegram_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

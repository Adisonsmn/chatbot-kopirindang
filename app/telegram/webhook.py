"""Endpoint webhook Telegram."""

import logging

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.agent.graph import ask
from app.config import get_settings
from app.telegram.client import send_message

log = logging.getLogger(__name__)
router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    secret = get_settings().telegram_webhook_secret
    if secret and x_telegram_bot_api_secret_token != secret:
        raise HTTPException(status_code=403, detail="invalid secret token")

    update = await request.json()
    message = update.get("message") or update.get("edited_message")
    if not message or "text" not in message:
        return {"ok": True}  # abaikan update non-teks

    chat_id = message["chat"]["id"]
    text = message["text"]

    if text.startswith("/start"):
        reply = "Halo! Saya asisten Kopi Rindang. Tanyakan SOP, promo, member, atau rekap penjualan."
    else:
        reply = await run_in_threadpool(ask, text, str(chat_id))

    if get_settings().telegram_bot_token:
        await send_message(chat_id, reply)
    else:
        log.warning("TELEGRAM_BOT_TOKEN kosong, balasan tidak dikirim: %s", reply)
    return {"ok": True}

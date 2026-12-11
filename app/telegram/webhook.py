"""Endpoint webhook Telegram."""

import logging

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.agent.graph import ask, reset_thread
from app.config import get_settings
from app.telegram import commands as cmd
from app.telegram.client import send_message

log = logging.getLogger(__name__)
router = APIRouter(prefix="/telegram", tags=["telegram"])

MAX_LEN = 4000  # batas pesan Telegram 4096 karakter
ERROR_REPLY = "Maaf, terjadi gangguan saat memproses pertanyaan. Silakan coba lagi sebentar lagi."
UNKNOWN_COMMAND = "Perintah tidak dikenal. Ketik /bantuan untuk daftar perintah."


async def _reply_for(text: str, chat_id: int) -> str:
    command = cmd.parse_command(text)
    if command == "start":
        return cmd.START
    if command == "bantuan":
        return cmd.BANTUAN
    if command == "contoh":
        return cmd.CONTOH
    if command == "reset":
        await run_in_threadpool(reset_thread, str(chat_id))
        return cmd.RESET_DONE
    if command is not None:
        return UNKNOWN_COMMAND
    return await run_in_threadpool(ask, text, str(chat_id))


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
    try:
        reply = await _reply_for(message["text"].strip(), chat_id)
    except Exception:
        # tetap balas 200 ke Telegram supaya update tidak dikirim ulang terus-menerus
        log.exception("Gagal memproses pesan dari chat %s", chat_id)
        reply = ERROR_REPLY
    if not (reply or "").strip():  # Telegram menolak pesan kosong, pengguna tidak dapat balasan
        log.error("Balasan kosong untuk chat %s", chat_id)
        reply = ERROR_REPLY
    if len(reply) > MAX_LEN:
        reply = reply[:MAX_LEN] + "…"

    if get_settings().telegram_bot_token:
        try:
            await send_message(chat_id, reply)
        except Exception:
            log.exception("Gagal mengirim balasan ke chat %s", chat_id)
    else:
        log.warning("TELEGRAM_BOT_TOKEN kosong, balasan tidak dikirim: %s", reply)
    return {"ok": True}

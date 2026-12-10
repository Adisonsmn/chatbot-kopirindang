"""Klien minimal Telegram Bot API (httpx)."""

import httpx

from app.config import get_settings

API = "https://api.telegram.org/bot{token}/{method}"


async def call(method: str, payload: dict) -> dict:
    token = get_settings().telegram_bot_token
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(API.format(token=token, method=method), json=payload)
    if resp.is_error:
        # Jangan pakai raise_for_status(): pesannya memuat URL lengkap beserta token
        raise RuntimeError(f"Telegram {method} gagal: HTTP {resp.status_code} {resp.text[:200]}")
    return resp.json()


async def send_message(chat_id: int, text: str) -> dict:
    return await call("sendMessage", {"chat_id": chat_id, "text": text})

"""Klien minimal Telegram Bot API (httpx)."""

import httpx

from app.config import get_settings

API = "https://api.telegram.org/bot{token}/{method}"


async def call(method: str, payload: dict) -> dict:
    token = get_settings().telegram_bot_token
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(API.format(token=token, method=method), json=payload)
        resp.raise_for_status()
        return resp.json()


async def send_message(chat_id: int, text: str) -> dict:
    return await call("sendMessage", {"chat_id": chat_id, "text": text})

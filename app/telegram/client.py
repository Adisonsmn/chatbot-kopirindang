"""Klien minimal Telegram Bot API (httpx)."""

import asyncio
import logging

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)
API = "https://api.telegram.org/bot{token}/{method}"


RETRIES = 3  # gangguan jaringan sesaat ke api.telegram.org (httpx.ConnectError) jangan sampai balasan hilang


async def call(method: str, payload: dict) -> dict:
    token = get_settings().telegram_bot_token
    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(1, RETRIES + 1):
            try:
                resp = await client.post(API.format(token=token, method=method), json=payload)
                break
            except httpx.TransportError as exc:
                if attempt == RETRIES:
                    raise RuntimeError(f"Telegram {method} gagal setelah {RETRIES} percobaan: "
                                       f"{type(exc).__name__}") from None
                log.warning("Telegram %s gagal (%s), coba lagi (%d/%d)",
                            method, type(exc).__name__, attempt, RETRIES)
                await asyncio.sleep(attempt)
    if resp.is_error:
        # Jangan pakai raise_for_status(): pesannya memuat URL lengkap beserta token
        raise RuntimeError(f"Telegram {method} gagal: HTTP {resp.status_code} {resp.text[:200]}")
    return resp.json()


async def send_message(chat_id: int, text: str) -> dict:
    return await call("sendMessage", {"chat_id": chat_id, "text": text})

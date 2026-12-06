"""Daftarkan webhook ke Telegram.

Pakai: python -m scripts.set_webhook
Butuh TELEGRAM_BOT_TOKEN, PUBLIC_BASE_URL, TELEGRAM_WEBHOOK_SECRET di .env.
"""

import asyncio

from app.config import get_settings
from app.telegram.client import call


async def main() -> None:
    s = get_settings()
    url = f"{s.public_base_url.rstrip('/')}/telegram/webhook"
    res = await call("setWebhook", {"url": url, "secret_token": s.telegram_webhook_secret})
    print(res)


if __name__ == "__main__":
    asyncio.run(main())

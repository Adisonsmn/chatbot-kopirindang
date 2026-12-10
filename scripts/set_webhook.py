"""Daftarkan webhook, menu command, dan deskripsi bot ke Telegram.

Pakai: python -m scripts.set_webhook
Butuh TELEGRAM_BOT_TOKEN, PUBLIC_BASE_URL, TELEGRAM_WEBHOOK_SECRET di .env.
Menu command dan deskripsi diambil dari app/telegram/commands.py.
"""

import asyncio

from app.config import get_settings
from app.telegram import commands as cmd
from app.telegram.client import call


async def main() -> None:
    s = get_settings()
    url = f"{s.public_base_url.rstrip('/')}/telegram/webhook"
    steps = [
        ("setWebhook", {"url": url, "secret_token": s.telegram_webhook_secret,
                        "allowed_updates": ["message", "edited_message"]}),
        ("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in cmd.COMMANDS]}),
        ("setMyDescription", {"description": cmd.DESCRIPTION}),
        ("setMyShortDescription", {"short_description": cmd.SHORT_DESCRIPTION}),
    ]
    for method, payload in steps:
        res = await call(method, payload)
        print(f"{method}: {res.get('description') or res.get('result')}")


if __name__ == "__main__":
    asyncio.run(main())

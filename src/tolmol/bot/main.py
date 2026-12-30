#!/usr/bin/env python3
"""Tolmol Telegram Bot entry point."""

import os
import logging
from src.tolmol.bot import create_bot

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

def main() -> None:
    # Load config from environment
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable not set")

    allowed_ids_str = os.getenv("TELEGRAM_ALLOWED_USER_IDS", "")
    if not allowed_ids_str:
        raise ValueError("TELEGRAM_ALLOWED_USER_IDS environment variable not set")

    allowed_user_ids = {int(x.strip()) for x in allowed_ids_str.split(",") if x.strip()}

    # Create and run bot
    bot = create_bot(token=token, allowed_user_ids=allowed_user_ids)
    bot.run()


if __name__ == "__main__":
    main()
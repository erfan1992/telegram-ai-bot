
import asyncio
import logging

from telegram.ext import Application

from app.config import TELEGRAM_TOKEN
from app.handlers import register_handlers
from app.backup import restore_db, backup_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def backup_job(context):
    try:
        await asyncio.to_thread(backup_db)
    except Exception:
        logger.exception("Database backup failed")


def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN تنظیم نشده است.")

    # Restore database BEFORE initializing handlers and SQLite tables
    restore_db()

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    register_handlers(app)

    # Save encrypted database every 5 minutes
    app.job_queue.run_repeating(
        backup_job,
        interval=300,
        first=60
    )

    print("Chartino Market bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()

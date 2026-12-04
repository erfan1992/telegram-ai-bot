from telegram.ext import Application
from app.config import TELEGRAM_TOKEN
from app.handlers import register_handlers

def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("TELEGRAM_TOKEN در Secrets تنظیم نشده است.")
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    register_handlers(app)
    print("Chartino Market bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()

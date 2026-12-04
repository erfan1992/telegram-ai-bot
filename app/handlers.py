import io
import httpx
from telegram import Update
from telegram.ext import CommandHandler, MessageHandler, ContextTypes, filters
from app.storage import init_db, add_message, get_history, clear_history, add_alert, get_active_alerts, deactivate_alert
from app.services import ask_ai, web_search, get_price, get_fx, extract_pdf, analyze_image, transcribe_audio
from app.news import make_news_report
from app.config import ADMIN_IDS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! به دستیار Chartino Market خوش آمدی.\n"
        "دستورها:\n/search موضوع - جست‌وجو\n/news - اخبار و تحلیل بازار\n"
        "/price BTC - قیمت بایننس\n/fx EUR USD - نرخ مرجع ارز\n"
        "/alert BTC 90000 above - ثبت هشدار (نیازمند اجرای دائمی ربات)\n"
        "/clear - پاک کردن حافظه گفتگو\n/admin - وضعیت دسترسی مدیر"
    )

async def clear_cmd(update, context):
    clear_history(update.effective_user.id)
    await update.message.reply_text("حافظه گفت‌وگوی ذخیره‌شده پاک شد.")

async def search_cmd(update, context):
    q = " ".join(context.args)
    if not q:
        await update.message.reply_text("مثال: /search نرخ بهره فدرال رزرو")
        return
    try:
        result = await __import__("asyncio").to_thread(web_search, q)
        await update.message.reply_text(result[:4000], disable_web_page_preview=True)
    except Exception as e:
        await update.message.reply_text(f"خطا در جست‌وجو: {e}")

async def news_cmd(update, context):
    await update.message.reply_text("در حال دریافت خبرها و آماده‌سازی تحلیل...")
    try:
        result = await __import__("asyncio").to_thread(make_news_report)
        await update.message.reply_text(result[:4000], disable_web_page_preview=True)
    except Exception as e:
        await update.message.reply_text(f"خطا در دریافت اخبار: {e}")

async def price_cmd(update, context):
    symbol = context.args[0] if context.args else "BTC"
    try:
        pair, price = await __import__("asyncio").to_thread(get_price, symbol)
        await update.message.reply_text(f"{pair}\nقیمت: {price:,.8f} USDT")
    except Exception as e:
        await update.message.reply_text(f"خطا: نماد را بررسی کن. {e}")

async def fx_cmd(update, context):
    base = context.args[0] if len(context.args) > 0 else "EUR"
    quote = context.args[1] if len(context.args) > 1 else "USD"
    try:
        date, rate = await __import__("asyncio").to_thread(get_fx, base, quote)
        await update.message.reply_text(f"{date}\n1 {base.upper()} = {rate} {quote.upper()}\n(نرخ مرجع روزانه)")
    except Exception as e:
        await update.message.reply_text(f"خطا در دریافت نرخ: {e}")

async def alert_cmd(update, context):
    if len(context.args) != 3:
        await update.message.reply_text("مثال: /alert BTC 90000 above")
        return
    try:
        symbol, target, direction = context.args
        direction = direction.lower()
        if direction not in ("above", "below"):
            raise ValueError("جهت باید above یا below باشد.")
        add_alert(update.effective_user.id, symbol, float(target), direction)
        await update.message.reply_text("هشدار ثبت شد. فقط تا زمانی که ربات روشن باشد بررسی می‌شود.")
    except Exception as e:
        await update.message.reply_text(f"فرمت نامعتبر: {e}")

async def alert_job(context: ContextTypes.DEFAULT_TYPE):
    for alert_id, user_id, symbol, target, direction in get_active_alerts():
        try:
            _, price = await __import__("asyncio").to_thread(get_price, symbol)
            hit = price >= target if direction == "above" else price <= target
            if hit:
                await context.bot.send_message(user_id, f"هشدار قیمت {symbol}: قیمت فعلی {price} USDT و شرط {direction} {target} برقرار شد.")
                deactivate_alert(alert_id)
        except Exception:
            continue

async def admin_cmd(update, context):
    if update.effective_user.id not in ADMIN_IDS:
        await update.message.reply_text("این دستور مخصوص مدیر ربات است.")
        return
    await update.message.reply_text("دسترسی مدیر تأیید شد.")

async def photo_handler(update, context):
    try:
        photo = update.message.photo[-1]
        f = await context.bot.get_file(photo.file_id)
        data = bytes(await f.download_as_bytearray())
        result = await __import__("asyncio").to_thread(analyze_image, data)
        await update.message.reply_text(result[:4000])
    except Exception as e:
        await update.message.reply_text(f"خطا در تحلیل تصویر: {e}")

async def document_handler(update, context):
    doc = update.message.document
    if not doc.file_name.lower().endswith(".pdf"):
        await update.message.reply_text("فعلاً فقط فایل PDF پشتیبانی می‌شود.")
        return
    try:
        f = await context.bot.get_file(doc.file_id)
        data = bytes(await f.download_as_bytearray())
        extracted = await __import__("asyncio").to_thread(extract_pdf, data)
        if extracted.startswith("متنی از PDF"):
            await update.message.reply_text(extracted)
            return
        answer = await __import__("asyncio").to_thread(ask_ai, "این متن PDF را خلاصه و نکات مهمش را استخراج کن:\n" + extracted)
        await update.message.reply_text(answer[:4000])
    except Exception as e:
        await update.message.reply_text(f"خطا در پردازش PDF: {e}")

async def voice_handler(update, context):
    try:
        f = await context.bot.get_file(update.message.voice.file_id)
        data = bytes(await f.download_as_bytearray())
        transcript = await __import__("asyncio").to_thread(transcribe_audio, data)
        answer = await __import__("asyncio").to_thread(ask_ai, transcript)
        await update.message.reply_text("متن ویس:\n" + transcript[:1500] + "\n\nپاسخ:\n" + answer[:2500])
    except Exception as e:
        await update.message.reply_text(f"خطا در پردازش ویس: {e}")

async def chat_handler(update, context):
    user_id = update.effective_user.id
    text = update.message.text
    try:
        history = get_history(user_id)
        answer = await __import__("asyncio").to_thread(ask_ai, text, history)
        add_message(user_id, "user", text)
        add_message(user_id, "assistant", answer)
        await update.message.reply_text(answer[:4000])
    except Exception as e:
        await update.message.reply_text(f"خطا: {e}")

def register_handlers(app):
    init_db()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear_cmd))
    app.add_handler(CommandHandler("search", search_cmd))
    app.add_handler(CommandHandler("news", news_cmd))
    app.add_handler(CommandHandler("price", price_cmd))
    app.add_handler(CommandHandler("fx", fx_cmd))
    app.add_handler(CommandHandler("alert", alert_cmd))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    app.add_handler(MessageHandler(filters.Document.ALL, document_handler))
    app.add_handler(MessageHandler(filters.VOICE, voice_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat_handler))
    app.job_queue.run_repeating(alert_job, interval=60, first=20)

import io
import httpx
from groq import Groq
from ddgs import DDGS
from pypdf import PdfReader
from app.config import GROQ_API_KEY, CHAT_MODEL, VISION_MODEL

def _client():
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY تنظیم نشده است.")
    return Groq(api_key=GROQ_API_KEY)

def ask_ai(prompt, history=None, system=None):
    client = _client()
    messages = [{"role":"system","content": system or
        "تو دستیار فارسی Chartino Market هستی. دقیق، شفاف و محتاط پاسخ بده. "
        "واقعیت تأییدشده را از تحلیل و احتمال جدا کن؛ توصیه قطعی سرمایه‌گذاری نده."}]
    if history:
        messages.extend(history[-20:])
    messages.append({"role":"user","content":prompt})
    result = client.chat.completions.create(model=CHAT_MODEL, messages=messages, temperature=0.4)
    return result.choices[0].message.content or "پاسخی دریافت نشد."

def web_search(query, max_results=5):
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results))
    if not results:
        return "نتیجه‌ای پیدا نشد."
    return "\n\n".join(
        f"عنوان: {x.get('title','')}\nلینک: {x.get('href','')}\nخلاصه: {x.get('body','')}"
        for x in results
    )

def get_price(symbol):
    symbol = symbol.upper().replace("/", "")
    if not symbol.endswith("USDT"):
        symbol += "USDT"
    url = "https://api.binance.com/api/v3/ticker/price"
    r = httpx.get(url, params={"symbol": symbol}, timeout=15)
    r.raise_for_status()
    data = r.json()
    return data["symbol"], float(data["price"])

def get_fx(base="EUR", quote="USD"):
    url = f"https://api.frankfurter.app/latest?from={base.upper()}&to={quote.upper()}"
    r = httpx.get(url, timeout=15)
    r.raise_for_status()
    data = r.json()
    return data["date"], data["rates"][quote.upper()]

def extract_pdf(data: bytes):
    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in reader.pages]
    text = "\n".join(pages).strip()
    return text[:18000] if text else "متنی از PDF استخراج نشد؛ ممکن است فایل اسکن‌شده باشد."

def analyze_image(data: bytes, mime_type="image/jpeg"):
    import base64
    encoded = base64.b64encode(data).decode()
    client = _client()
    response = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[{"role":"user","content":[
            {"type":"text","text":"این تصویر را به فارسی توصیف و تحلیل کن. اگر نمودار است، فقط موارد قابل مشاهده را بیان کن و از حدس قطعی خودداری کن."},
            {"type":"image_url","image_url":{"url":f"data:{mime_type};base64,{encoded}"}}
        ]}],
        temperature=0.2
    )
    return response.choices[0].message.content or "تحلیلی دریافت نشد."

def transcribe_audio(data: bytes):
    client = _client()
    result = client.audio.transcriptions.create(
        file=("voice.ogg", data), model="whisper-large-v3", language="fa"
    )
    return result.text

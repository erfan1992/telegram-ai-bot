
import httpx

API_URL = "https://backend.gheymat.online/api/prices"


async def get_all_prices():
    """دریافت قیمت‌های به‌روز از API قیمت."""
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            API_URL,
            headers={"accept": "application/json"}
        )
        response.raise_for_status()
        payload = response.json()

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("ساختار پاسخ API قیمت معتبر نیست.")

    return payload["data"]


def get_category(item):
    return (
        item.get("name", {})
        .get("category", {})
        .get("symbol", "")
        .upper()
    )


def format_price(value):
    if value is None:
        return "ثبت نشده"

    try:
        number = float(value)
        return f"{number:,.0f}"
    except (TypeError, ValueError):
        return str(value)


def format_item(item):
    name = item.get("name", {}).get("fa", "نامشخص")
    symbol = item.get("symbol", "نامشخص")
    unit = item.get("quote_currency", {}).get("fa", "")
    sell = format_price(item.get("sell_price"))
    buy = format_price(item.get("buy_price"))
    change = item.get("change")

    text = (
        f"📌 {name}\n"
        f"نماد: {symbol}\n"
        f"فروش: {sell} {unit}\n"
        f"خرید: {buy} {unit}"
    )

    if change is not None:
        try:
            change_value = float(change)
            emoji = "🟢" if change_value > 0 else "🔴" if change_value < 0 else "⚪"
            text += f"\nتغییر: {emoji} {change_value:g}%"
        except (TypeError, ValueError):
            pass

    return text


def find_price(items, query):
    query = query.strip().lower()

    for item in items:
        symbol = str(item.get("symbol", "")).lower()
        name = str(item.get("name", {}).get("fa", "")).lower()
        english_name = str(item.get("name", {}).get("en", "")).lower()

        if query in (symbol, name, english_name):
            return item

    for item in items:
        name = str(item.get("name", {}).get("fa", "")).lower()
        english_name = str(item.get("name", {}).get("en", "")).lower()

        if query and (query in name or query in english_name):
            return item

    return None


def filter_category(items, category):
    return [item for item in items if get_category(item) == category]

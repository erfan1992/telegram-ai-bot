
import os
import base64
import httpx

from cryptography.fernet import Fernet, InvalidToken
from app.config import DB_PATH

GITHUB_TOKEN = os.getenv("CHARTINO_BACKUP_TOKEN", "").strip()
ENCRYPTION_KEY = os.getenv("CHARTINO_ENCRYPTION_KEY", "").strip()

REPOSITORY = "erfan1992/chartino-private-data"
BACKUP_FILE = "chartino.db.enc"

API_URL = f"https://api.github.com/repos/{REPOSITORY}/contents/{BACKUP_FILE}"


def _headers():
    if not GITHUB_TOKEN:
        raise RuntimeError("CHARTINO_BACKUP_TOKEN تنظیم نشده است.")

    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _fernet():
    if not ENCRYPTION_KEY:
        raise RuntimeError("CHARTINO_ENCRYPTION_KEY تنظیم نشده است.")

    try:
        return Fernet(ENCRYPTION_KEY.encode())
    except Exception as exc:
        raise RuntimeError("کلید رمزگذاری معتبر نیست.") from exc


def restore_db():
    """بازیابی دیتابیس از مخزن خصوصی."""
    response = httpx.get(
        API_URL,
        headers=_headers(),
        timeout=30,
    )

    if response.status_code == 404:
        print("No previous database backup found.")
        return False

    response.raise_for_status()

    data = response.json()
    encrypted = base64.b64decode(data["content"])
    
    try:
        decrypted = _fernet().decrypt(encrypted)
    except InvalidToken:
        raise RuntimeError(
            "رمزگشایی ناموفق بود؛ کلید یا فایل پشتیبان اشتباه است."
        )

    db_path = os.path.abspath(DB_PATH)
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    temp_path = db_path + ".restore"
    with open(temp_path, "wb") as file:
        file.write(decrypted)

    os.replace(temp_path, db_path)

    print("Database restored successfully.")
    return True


def backup_db():
    """رمزگذاری و ذخیره دیتابیس در مخزن خصوصی."""
    db_path = os.path.abspath(DB_PATH)

    if not os.path.exists(db_path):
        print("Database file does not exist; backup skipped.")
        return False

    with open(db_path, "rb") as file:
        database = file.read()

    encrypted = _fernet().encrypt(database)
    encoded = base64.b64encode(encrypted).decode("ascii")

    headers = _headers()
    check = httpx.get(API_URL, headers=headers, timeout=30)

    payload = {
        "message": "Update encrypted Chartino database backup",
        "content": encoded,
    }

    if check.status_code == 200:
        payload["sha"] = check.json()["sha"]
    elif check.status_code != 404:
        check.raise_for_status()

    response = httpx.put(
        API_URL,
        headers=headers,
        json=payload,
        timeout=60,
    )
    response.raise_for_status()

    print("Encrypted database backup saved.")
    return True

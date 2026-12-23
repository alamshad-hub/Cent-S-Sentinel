import os
import json
import urllib.request
import urllib.error
from dotenv import load_dotenv

load_dotenv(".env")


def send_telegram(message, chat_id=None):
    dry_run = os.getenv(
        "TELEGRAM_DRY_RUN", "true"
    ).lower() == "true"

    enabled = os.getenv(
        "TELEGRAM_SEND_ENABLED", "false"
    ).lower() == "true"

    if dry_run:
        return {
            "sent": False,
            "mode": "DRY_RUN",
            "message": "Telegram preview only. Nothing was sent."
        }

    if not enabled:
        raise RuntimeError("Telegram sending is disabled.")

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    recipient_chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    if not token or not recipient_chat_id:
        raise RuntimeError("Telegram configuration is incomplete.")

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    payload = {
        "chat_id": recipient_chat_id,
        "text": message,
        "disable_web_page_preview": True
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("ok"):
            raise RuntimeError("Telegram API rejected the message.")

        return {
            "sent": True,
            "mode": "LIVE",
            "message": "Telegram message accepted."
        }

    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"Telegram HTTP error: {error.code}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Telegram connection failed."
        ) from error

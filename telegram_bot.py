import os
import json
import time
import urllib.request
import urllib.error
import urllib.parse

from dotenv import load_dotenv
from database import get_connection, initialize_database

load_dotenv(".env")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else None

POLL_TIMEOUT = 25


def telegram_api(method, payload=None):
    if not BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing from .env")

    url = f"{API_BASE}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("ok"):
            raise RuntimeError(
                result.get("description", "Telegram API request failed")
            )

        return result.get("result")

    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"Telegram HTTP error: {error.code}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError("Telegram network connection failed") from error


def send_message(chat_id, message):
    return telegram_api(
        "sendMessage",
        {
            "chat_id": str(chat_id),
            "text": message,
            "disable_web_page_preview": True
        }
    )


def register_subscriber(chat_id):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO telegram_subscribers
                (chat_id, active, consent_at, updated_at)
            VALUES (?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(chat_id) DO UPDATE SET
                active = 1,
                consent_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
        """, (str(chat_id),))


def deactivate_subscriber(chat_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE telegram_subscribers
            SET active = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE chat_id = ?
        """, (str(chat_id),))


def is_subscribed(chat_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT active
            FROM telegram_subscribers
            WHERE chat_id = ?
        """, (str(chat_id),)).fetchone()

    return bool(row and row[0] == 1)


def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    chat_type = chat.get("type")

    if not chat_id:
        return

    # Only private chats are accepted.
    if chat_type != "private":
        return

    text = (message.get("text") or "").strip()

    if not text:
        return

    command = text.split()[0].split("@")[0].lower()

    if command == "/start":
        send_message(
            chat_id,
            "Welcome to CEnT-S Sentinel!\n\n"
            "This bot can send notifications about CEnT-S "
            "university booking and calendar updates.\n\n"
            "To receive notifications, reply:\n"
            "/subscribe\n\n"
            "You will not be subscribed until you explicitly "
            "send that command.\n\n"
            "To unsubscribe later, send /stop."
        )

    elif command == "/subscribe":
        register_subscriber(chat_id)

        send_message(
            chat_id,
            "You are now subscribed to CEnT-S Sentinel "
            "Telegram notifications.\n\n"
            "You can unsubscribe at any time by sending /stop."
        )

        print("A Telegram subscriber opted in.")

    elif command == "/stop":
        deactivate_subscriber(chat_id)

        send_message(
            chat_id,
            "You have been unsubscribed from CEnT-S Sentinel "
            "Telegram notifications."
        )

        print("A Telegram subscriber opted out.")

    elif command == "/status":
        if is_subscribed(chat_id):
            reply = "Your subscription is ACTIVE."
        else:
            reply = "You are NOT subscribed. Send /subscribe to join."

        send_message(chat_id, reply)

    elif command == "/help":
        send_message(
            chat_id,
            "CEnT-S Sentinel commands:\n\n"
            "/start - View welcome message\n"
            "/subscribe - Join notifications\n"
            "/stop - Unsubscribe\n"
            "/status - Check subscription"
        )


def main():
    if not BOT_TOKEN:
        raise RuntimeError(
            "Add TELEGRAM_BOT_TOKEN to your .env file first."
        )

    initialize_database()

    # Check the bot token without displaying it.
    bot = telegram_api("getMe")

    print("CEnT-S Sentinel Telegram bot is running.")
    print("Bot username:", bot.get("username", "unknown"))
    print("Waiting for private messages...")
    print("Press CTRL+C to stop.")

    offset = None

    while True:
        try:
            payload = {"timeout": POLL_TIMEOUT}

            if offset is not None:
                payload["offset"] = offset

            updates = telegram_api("getUpdates", payload)

            for update in updates:
                offset = update["update_id"] + 1

                message = update.get("message")

                if message:
                    try:
                        handle_message(message)
                    except Exception as error:
                        print(
                            "Message processing failed:",
                            type(error).__name__
                        )

        except KeyboardInterrupt:
            print("\nTelegram bot stopped.")
            break

        except Exception as error:
            print("Polling error:", type(error).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()

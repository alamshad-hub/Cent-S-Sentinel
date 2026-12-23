import os
from dotenv import load_dotenv

load_dotenv(".env")

from database import get_connection
from notification_builder import build_notification
from email_sender import send_email
from unsubscribe_tokens import make_token
from telegram_sender import send_telegram
from delivery_status import (
    claim_delivery,
    mark_sent,
    mark_failed,
    mark_cancelled,
    recover_stale_deliveries
)

MAX_ATTEMPTS = 3


class InactiveSubscriberError(Exception):
    """Recipient is no longer eligible for email."""


def build_unsubscribe_url(recipient):
    from urllib.parse import quote, urlsplit

    secret_key = os.getenv("SECRET_KEY")
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip()

    if not secret_key:
        raise RuntimeError("SECRET_KEY is missing.")

    try:
        parsed = urlsplit(base_url)
        valid_url = (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
            and not parsed.query
            and not parsed.fragment
        )
        if parsed.port is not None:
            valid_url = valid_url and 1 <= parsed.port <= 65535
    except ValueError:
        valid_url = False

    if not valid_url:
        raise RuntimeError(
            "PUBLIC_BASE_URL must be a valid HTTPS base URL."
        )

    with get_connection() as conn:
        subscriber = conn.execute(
            """
            SELECT id, unsubscribe_version
            FROM subscribers
            WHERE lower(email) = lower(?)
              AND verified = 1
              AND active = 1
            """,
            (recipient,)
        ).fetchone()

    if subscriber is None:
        raise InactiveSubscriberError(
            "Recipient is not a verified active subscriber."
        )

    subscriber_id, version = subscriber
    token = make_token(subscriber_id, version, secret_key)

    return (
        base_url.rstrip("/")
        + "/unsubscribe/"
        + quote(token, safe="")
    )


def mask_recipient(recipient, channel):
    if channel == "TELEGRAM":
        return "***telegram***"
    if "@" not in recipient:
        return "***"
    name, domain = recipient.split("@", 1)
    return (name[:1] + "***@" + domain) if name else "***@" + domain


def process_pending(dry_run=True, limit=20):
    if dry_run:
        os.environ["EMAIL_DRY_RUN"] = "true"
        os.environ["TELEGRAM_DRY_RUN"] = "true"
    else:
        recovered = recover_stale_deliveries(15)
        print("Recovered stale deliveries:", recovered)

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, event_id, channel, recipient, attempts
            FROM notification_deliveries
            WHERE status = 'PENDING' AND attempts < ?
            ORDER BY id ASC
            LIMIT ?
            """,
            (MAX_ATTEMPTS, limit)
        ).fetchall()

    print("CEnT-S SENTINEL — DELIVERY WORKER")
    print("Pending deliveries:", len(rows))

    for delivery_id, event_id, channel, recipient, attempts in rows:
        print("\nDelivery ID:", delivery_id)
        print("Channel:", channel)
        print("Recipient:", mask_recipient(recipient, channel))

        claimed = False
        try:
            if channel == "EMAIL":
                if not dry_run:
                    if os.getenv("EMAIL_DRY_RUN", "true").lower() != "false":
                        raise RuntimeError("Live email sending is disabled.")
                    if os.getenv("EMAIL_SEND_ENABLED", "false").lower() != "true":
                        raise RuntimeError("Email sending is not enabled.")

            elif channel == "TELEGRAM":
                if not dry_run:
                    if os.getenv("TELEGRAM_DRY_RUN", "true").lower() != "false":
                        raise RuntimeError("Live Telegram sending is disabled.")
                    if os.getenv("TELEGRAM_SEND_ENABLED", "false").lower() != "true":
                        raise RuntimeError("Telegram sending is not enabled.")

            else:
                raise ValueError("Unsupported delivery channel: " + channel)

            if not dry_run:
                if not claim_delivery(delivery_id):
                    print("Skipped: delivery was already claimed or changed.")
                    continue
                claimed = True

            if channel == "TELEGRAM" and not dry_run:
                with get_connection() as conn:
                    telegram_subscriber = conn.execute(
                        """
                        SELECT active
                        FROM telegram_subscribers
                        WHERE chat_id = ?
                        """,
                        (recipient,)
                    ).fetchone()

                is_active_subscriber = (
                    telegram_subscriber is not None
                    and telegram_subscriber[0] == 1
                )

                telegram_admin_id = os.getenv("TELEGRAM_CHAT_ID")
                admin_alerts_enabled = (
                    os.getenv(
                        "TELEGRAM_ADMIN_ALERTS_ENABLED", "false"
                    ).lower() == "true"
                )

                is_authorized_admin = (
                    admin_alerts_enabled
                    and telegram_admin_id
                    and recipient == telegram_admin_id
                )

                if not (is_active_subscriber or is_authorized_admin):
                    raise InactiveSubscriberError(
                        "Telegram subscriber is inactive or not registered."
                    )

            notification = build_notification(event_id)

            if channel == "EMAIL":

                if not dry_run:
                    unsubscribe_url = build_unsubscribe_url(
                        recipient
                    )

                    notification["body"] += (
                        "\n\n"
                        "To stop receiving CEnT-S Sentinel "
                        "email notifications, use this link:\n"
                        + unsubscribe_url
                    )

                else:
                    notification["body"] += (
                        "\n\n"
                        "[Unsubscribe URL generated during "
                        "live delivery.]"
                    )

                result = send_email(
                    recipient,
                    notification["subject"],
                    notification["body"]
                )
            else:
                message = notification["subject"] + "\n\n" + notification["body"]
                result = send_telegram(message, chat_id=recipient)

            if dry_run:
                print("DRY RUN:", result.get("message", "Preview generated."))
                continue

            if result.get("sent"):
                if mark_sent(delivery_id):
                    print("Delivery marked SENT.")
                else:
                    print("WARNING: Sent, but status update failed.")
            else:
                raise RuntimeError("Sender did not confirm delivery.")

        except InactiveSubscriberError as error:
            if claimed:
                if mark_cancelled(delivery_id, error):
                    print("Delivery marked CANCELLED: subscriber is not eligible.")
                else:
                    print("WARNING: Could not mark delivery CANCELLED.")
            else:
                print("Ineligible recipient; delivery was not claimed.")

        except Exception as error:
            if dry_run:
                print("Preview error:", str(error))
            elif claimed:
                if mark_failed(delivery_id, error):
                    print("Delivery marked FAILED.")
                else:
                    print("WARNING: Could not mark delivery FAILED.")
            else:
                print("Delivery not marked FAILED: it was not claimed.")

    print("\nDELIVERY WORKER FINISHED.")


if __name__ == "__main__":
    process_pending(dry_run=True)

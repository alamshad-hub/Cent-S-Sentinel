import os
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def send_email(recipient, subject, body):
    dry_run = os.getenv("EMAIL_DRY_RUN", "true").lower() == "true"
    send_enabled = os.getenv(
        "EMAIL_SEND_ENABLED", "false"
    ).lower() == "true"

    if dry_run:
        return {
            "sent": False,
            "mode": "DRY_RUN",
            "message": "Email preview only. Nothing was sent."
        }

    if not send_enabled:
        raise RuntimeError("Live email sending is disabled.")

    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("EMAIL_FROM")
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))

    if not all([username, password, sender]):
        raise RuntimeError("SMTP credentials or sender address missing.")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = recipient
    message.set_content(body)

    context = ssl.create_default_context()

    with smtplib.SMTP(host, port, timeout=15) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(username, password)
        server.send_message(message)

    return {
        "sent": True,
        "mode": "LIVE"
    }

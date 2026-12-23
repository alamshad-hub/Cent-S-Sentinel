import os
import re
import secrets
import hashlib
from datetime import datetime, timedelta, timezone

from urllib.parse import urlsplit
from flask import Flask, render_template, request, url_for, render_template_string
from dotenv import load_dotenv
from admin_routes import admin_bp
from unsubscribe_routes import unsubscribe_bp
from flask_wtf.csrf import CSRFProtect
from database import initialize_database, get_connection
from email_sender import send_email

# Load private configuration
load_dotenv(".env")

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY missing from .env")

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
)
csrf = CSRFProtect(app)
app.register_blueprint(admin_bp)
app.register_blueprint(unsubscribe_bp)
initialize_database()


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def get_public_base_url():
    raw_url = os.getenv("PUBLIC_BASE_URL", "").strip()

    if not raw_url:
        raise RuntimeError("PUBLIC_BASE_URL is not configured.")

    parsed = urlsplit(raw_url)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise RuntimeError("PUBLIC_BASE_URL must be a valid HTTPS origin.")

    try:
        parsed.port
    except ValueError as error:
        raise RuntimeError("PUBLIC_BASE_URL has an invalid port.") from error

    return f"https://{parsed.netloc}"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/subscribe", methods=["POST"])
def subscribe():
    email = request.form.get("email", "").strip().lower()
    consent = request.form.get("consent")

    if not consent:
        return "Please provide consent before subscribing.", 400

    if len(email) > 254 or not re.fullmatch(
        r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",
        email
    ):
        return "Please enter a valid email address.", 400

    token = secrets.token_urlsafe(32)
    token_hash = hash_token(token)

    expiry = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat()

    try:
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id, verified, active FROM subscribers WHERE email = ?",
                (email,)
            ).fetchone()

            if existing and existing[1] == 1 and existing[2] == 1:
                return "This email is already subscribed."

            if existing:
                conn.execute(
                    """
                    UPDATE subscribers
                    SET verified = 0,
                        active = 1,
                        verification_token = ?,
                        verification_expires = ?
                    WHERE id = ?
                    """,
                    (token_hash, expiry, existing[0])
                )
            else:
                conn.execute(
                    """
                    INSERT INTO subscribers
                    (email, verified, active, verification_token,
                     verification_expires)
                    VALUES (?, 0, 1, ?, ?)
                    """,
                    (email, token_hash, expiry)
                )

        dry_run = os.getenv("EMAIL_DRY_RUN", "true").lower() == "true"
        send_enabled = os.getenv(
            "EMAIL_SEND_ENABLED", "false"
        ).lower() == "true"

        if dry_run:
            verification_link = "[verification link withheld in dry-run]"
        else:
            if not send_enabled:
                raise RuntimeError("Live email sending is disabled.")

            verification_link = (
                get_public_base_url()
                + url_for("verify_email", token=token)
            )

        result = send_email(
            email,
            "Verify your CEnT-S Sentinel subscription",
            (
                "You requested a CEnT-S Sentinel subscription.\n\n"
                "Open this link to verify your email address:\n"
                f"{verification_link}\n\n"
                "This link expires in 24 hours. "
                "If you did not request this, ignore this email."
            )
        )

        if result.get("sent"):
            message = "A verification email has been sent. Please check your inbox."
        else:
            message = (
                "Registration saved. Email sending is currently in dry-run mode; "
                "no verification email was sent."
            )

        return render_template_string(
            """
            <h2>Registration received!</h2>
            <p>{{ message }}</p>
            <p>Your verification link expires in 24 hours.</p>
            """,
            message=message
        )

    except Exception:
        app.logger.exception("Subscription processing failed")
        return "Unable to process registration. Please try again.", 500


@app.route("/verify/<token>", methods=["GET", "POST"])
def verify_email(token):
    token_hash = hash_token(token)

    with get_connection() as conn:
        subscriber = conn.execute(
            """
            SELECT id, verification_expires
            FROM subscribers
            WHERE verification_token = ?
              AND verified = 0
              AND active = 1
            """,
            (token_hash,)
        ).fetchone()

        if not subscriber:
            return "Invalid or already-used verification link.", 400

        try:
            expiry = datetime.fromisoformat(subscriber[1])
        except (ValueError, TypeError):
            return "Invalid verification expiry. Please subscribe again.", 400

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if datetime.now(timezone.utc) > expiry:
            if request.method == "POST":
                conn.execute(
                    """
                    UPDATE subscribers
                    SET verification_token = NULL,
                        verification_expires = NULL
                    WHERE id = ? AND verification_token = ?
                    """,
                    (subscriber[0], token_hash)
                )
            return "Verification link expired. Please subscribe again.", 400

        # GET only displays a confirmation page.
        # The database is changed only after a CSRF-protected POST.
        if request.method == "GET":
            return render_template("verify_confirm.html")

        result = conn.execute(
            """
            UPDATE subscribers
            SET verified = 1,
                verification_token = NULL,
                verification_expires = NULL
            WHERE id = ?
              AND verification_token = ?
              AND verified = 0
              AND active = 1
            """,
            (subscriber[0], token_hash)
        )

        if result.rowcount != 1:
            return "Invalid or already-used verification link.", 400

    return """
        <h2>Email verified successfully!</h2>
        <p>Your CEnT-S Sentinel subscription is now active.</p>
    """


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


@app.route("/health")
def health():
    return {"status": "ok", "service": "CEnT-S Sentinel"}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

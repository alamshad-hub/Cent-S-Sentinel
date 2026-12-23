import os
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (
    Blueprint, current_app, flash, redirect,
    render_template, request, session, url_for
)
from werkzeug.security import check_password_hash

from database import get_connection

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_authenticated"):
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapped_view



LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_MINUTES = 15
LOGIN_LOCKOUT_MINUTES = 15


def _login_lockout_status(ip_address):
    now = datetime.now(timezone.utc)

    with get_connection() as conn:
        row = conn.execute(
            """SELECT failed_attempts, window_started_at, locked_until
               FROM admin_login_attempts WHERE ip_address = ?""",
            (ip_address,)
        ).fetchone()

        if row is None:
            return False, 0

        attempts, window_started, locked_until = row

        if locked_until:
            lock_time = datetime.fromisoformat(locked_until)
            if lock_time > now:
                remaining = int((lock_time - now).total_seconds())
                minutes = max(1, (remaining + 59) // 60)
                return True, minutes

        window_start = datetime.fromisoformat(window_started)

        if now >= window_start + timedelta(minutes=LOGIN_WINDOW_MINUTES):
            conn.execute(
                "DELETE FROM admin_login_attempts WHERE ip_address = ?",
                (ip_address,)
            )

        return False, 0


def _record_login_failure(ip_address):
    now = datetime.now(timezone.utc)
    now_text = now.isoformat(timespec="seconds")

    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """SELECT failed_attempts, window_started_at
               FROM admin_login_attempts WHERE ip_address = ?""",
            (ip_address,)
        ).fetchone()

        if row is None:
            attempts = 1
            window_started = now_text
        else:
            previous_attempts, previous_start = row
            window_time = datetime.fromisoformat(previous_start)

            if now >= window_time + timedelta(minutes=LOGIN_WINDOW_MINUTES):
                attempts = 1
                window_started = now_text
            else:
                attempts = previous_attempts + 1
                window_started = previous_start

        locked_until = None
        if attempts >= LOGIN_MAX_FAILURES:
            locked_until = (
                now + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
            ).isoformat(timespec="seconds")

        conn.execute(
            """INSERT INTO admin_login_attempts
                   (ip_address, failed_attempts, window_started_at, locked_until)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(ip_address) DO UPDATE SET
                   failed_attempts = excluded.failed_attempts,
                   window_started_at = excluded.window_started_at,
                   locked_until = excluded.locked_until""",
            (ip_address, attempts, window_started, locked_until)
        )


def _clear_login_failures(ip_address):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM admin_login_attempts WHERE ip_address = ?",
            (ip_address,)
        )


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_authenticated"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        ip_address = request.remote_addr or "unknown"

        locked, remaining_minutes = _login_lockout_status(ip_address)
        if locked:
            flash(
                f"Too many failed attempts. Try again in approximately "
                f"{remaining_minutes} minute(s).",
                "error"
            )
            return render_template("admin_login.html"), 429

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        expected_username = os.getenv("ADMIN_USERNAME", "")
        password_hash = os.getenv("ADMIN_PASSWORD_HASH", "")

        username_ok = (
            bool(expected_username)
            and username == expected_username
        )
        password_ok = (
            bool(password_hash)
            and check_password_hash(password_hash, password)
        )

        if username_ok and password_ok:
            _clear_login_failures(ip_address)
            session.clear()
            session["admin_authenticated"] = True
            session["admin_username"] = expected_username
            session.permanent = True
            return redirect(url_for("admin.dashboard"))

        _record_login_failure(ip_address)
        flash("Invalid username or password.", "error")

    return render_template("admin_login.html")


@admin_bp.route("/")
@admin_required
def dashboard():
    with get_connection() as conn:
        metrics = {
            "subscribers": conn.execute(
                "SELECT COUNT(*) FROM subscribers"
            ).fetchone()[0],
            "verified_active": conn.execute(
                "SELECT COUNT(*) FROM subscribers "
                "WHERE verified = 1 AND active = 1"
            ).fetchone()[0],
            "calendar_entries": conn.execute(
                "SELECT COUNT(*) FROM calendar_entries"
            ).fetchone()[0],
            "events": conn.execute(
                "SELECT COUNT(*) FROM event_history"
            ).fetchone()[0],
            "deliveries": conn.execute(
                "SELECT COUNT(*) FROM notification_deliveries"
            ).fetchone()[0],
        }

        delivery_counts = dict(conn.execute(
            """
            SELECT status, COUNT(*)
            FROM notification_deliveries
            GROUP BY status
            """
        ).fetchall())

        recent = conn.execute(
            """
            SELECT d.id, d.channel, d.status, d.attempts,
                   d.created_at, e.event_type,
                   e.university, e.exam_date
            FROM notification_deliveries AS d
            LEFT JOIN event_history AS e ON e.id = d.event_id
            ORDER BY d.id DESC
            LIMIT 20
            """
        ).fetchall()

    return render_template(
        "admin_dashboard.html",
        metrics=metrics,
        delivery_counts=delivery_counts,
        recent=recent,
    )




@admin_bp.route("/subscribers")
@admin_required
def subscribers():
    search = request.args.get("q", "").strip()[:254]

    with get_connection() as conn:
        if search:
            records = conn.execute(
                """
                SELECT id, email, verified, active, created_at
                FROM subscribers
                WHERE email LIKE ?
                ORDER BY id DESC
                LIMIT 200
                """,
                (f"%{search}%",)
            ).fetchall()
        else:
            records = conn.execute(
                """
                SELECT id, email, verified, active, created_at
                FROM subscribers
                ORDER BY id DESC
                LIMIT 200
                """
            ).fetchall()

    return render_template(
        "admin_subscribers.html",
        subscribers=records,
        search=search,
    )


@admin_bp.route("/subscribers/<int:subscriber_id>/status",
                methods=["POST"])
@admin_required
def subscriber_status(subscriber_id):
    action = request.form.get("action", "")

    if action not in ("activate", "deactivate"):
        flash("Invalid subscriber action.", "error")
        return redirect(url_for("admin.subscribers"))

    active = 1 if action == "activate" else 0

    with get_connection() as conn:
        record = conn.execute(
            "SELECT email, active FROM subscribers WHERE id = ?",
            (subscriber_id,)
        ).fetchone()

        if not record:
            flash("Subscriber not found.", "error")
            return redirect(url_for("admin.subscribers"))

        if record[1] == active:
            flash("Subscriber already has that status.", "success")
            return redirect(url_for("admin.subscribers"))

        conn.execute(
            """UPDATE subscribers
               SET active = ?,
                   unsubscribe_version = unsubscribe_version + 1
               WHERE id = ?""",
            (active, subscriber_id)
        )

        conn.execute(
            """
            INSERT INTO admin_activity
                (admin_username, action, subscriber_id, subscriber_email)
            VALUES (?, ?, ?, ?)
            """,
            (
                session.get("admin_username", "unknown"),
                action.upper(),
                subscriber_id,
                record[0],
            )
        )

    flash("Subscriber status updated.", "success")
    return redirect(url_for("admin.subscribers"))


@admin_bp.route("/subscribers/<int:subscriber_id>/delete",
                methods=["POST"])
@admin_required
def delete_subscriber(subscriber_id):
    confirmation = request.form.get("confirm_email", "").strip()

    with get_connection() as conn:
        record = conn.execute(
            "SELECT email FROM subscribers WHERE id = ?",
            (subscriber_id,)
        ).fetchone()

        if not record:
            flash("Subscriber not found.", "error")
            return redirect(url_for("admin.subscribers"))

        if confirmation != record[0]:
            flash("Email confirmation did not match. Nothing deleted.", "error")
            return redirect(url_for("admin.subscribers"))

        conn.execute(
            """
            INSERT INTO admin_activity
                (admin_username, action, subscriber_id, subscriber_email)
            VALUES (?, ?, ?, ?)
            """,
            (
                session.get("admin_username", "unknown"),
                "DELETE",
                subscriber_id,
                record[0],
            )
        )

        conn.execute(
            "DELETE FROM subscribers WHERE id = ?",
            (subscriber_id,)
        )

    flash("Subscriber permanently deleted.", "success")
    return redirect(url_for("admin.subscribers"))

@admin_bp.route("/activity")
@admin_required
def activity():
    with get_connection() as conn:
        records = conn.execute(
            """
            SELECT id, admin_username, action,
                   subscriber_id, subscriber_email, created_at
            FROM admin_activity
            ORDER BY id DESC
            LIMIT 200
            """
        ).fetchall()

    return render_template(
        "admin_activity.html",
        records=records,
    )


@admin_bp.route("/logout", methods=["POST"])
@admin_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("admin.login"))

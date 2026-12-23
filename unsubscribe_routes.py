from flask import Blueprint, render_template, request, current_app
from database import get_connection
from unsubscribe_tokens import read_token

unsubscribe_bp = Blueprint("unsubscribe", __name__)


@unsubscribe_bp.route("/unsubscribe/<token>", methods=["GET", "POST"])
def unsubscribe(token):
    result = read_token(token, current_app.config["SECRET_KEY"])

    if result is None:
        return "Invalid unsubscribe link.", 400

    subscriber_id, token_version = result

    with get_connection() as conn:
        subscriber = conn.execute(
            """
            SELECT active, unsubscribe_version
            FROM subscribers
            WHERE id = ?
            """,
            (subscriber_id,)
        ).fetchone()

        if subscriber is None:
            return "Invalid unsubscribe link.", 400

        active, current_version = subscriber

        if not active or current_version != token_version:
            return "This unsubscribe link is no longer valid.", 400

        if request.method == "GET":
            return render_template(
                "unsubscribe_confirm.html",
                token=token
            )

        cursor = conn.execute(
            """
            UPDATE subscribers
            SET active = 0,
                unsubscribe_version = unsubscribe_version + 1,
                verification_token = NULL,
                verification_expires = NULL,
                unsubscribe_token = NULL
            WHERE id = ?
              AND active = 1
              AND unsubscribe_version = ?
            """,
            (subscriber_id, token_version)
        )

        if cursor.rowcount != 1:
            return "This unsubscribe link is no longer valid.", 400

    return render_template("unsubscribe_success.html")

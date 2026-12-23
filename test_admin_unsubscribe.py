import os

import database

TEST_DB = "data/admin_unsubscribe_test.db"
os.makedirs("data", exist_ok=True)

if os.path.exists(TEST_DB):
    os.remove(TEST_DB)

database.DATABASE = TEST_DB

from main import app
from database import get_connection
from unsubscribe_tokens import make_token

app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

with get_connection() as conn:
    cursor = conn.execute(
        """
        INSERT INTO subscribers
            (email, verified, active, unsubscribe_version)
        VALUES (?, 1, 1, 0)
        """,
        ("admin-test@example.com",)
    )
    subscriber_id = cursor.lastrowid

old_token = make_token(subscriber_id, 0, app.config["SECRET_KEY"])
client = app.test_client()

with client.session_transaction() as session:
    session["admin_authenticated"] = True
    session["admin_username"] = "test-admin"

print("TEST 1: Admin deactivation increments token version")
response = client.post(
    f"/admin/subscribers/{subscriber_id}/status",
    data={"action": "deactivate"},
)
assert response.status_code == 302

with get_connection() as conn:
    row = conn.execute(
        "SELECT active, unsubscribe_version FROM subscribers WHERE id = ?",
        (subscriber_id,)
    ).fetchone()

assert row == (0, 1), row
print("PASSED:", row)

print("TEST 2: Old unsubscribe token rejected after deactivation")
response = client.get(f"/unsubscribe/{old_token}")
assert response.status_code == 400, response.status_code
print("PASSED")

print("TEST 3: Admin reactivation increments token version again")
response = client.post(
    f"/admin/subscribers/{subscriber_id}/status",
    data={"action": "activate"},
)
assert response.status_code == 302

with get_connection() as conn:
    row = conn.execute(
        "SELECT active, unsubscribe_version FROM subscribers WHERE id = ?",
        (subscriber_id,)
    ).fetchone()

assert row == (1, 2), row
print("PASSED:", row)

print("TEST 4: Old token remains rejected after reactivation")
response = client.get(f"/unsubscribe/{old_token}")
assert response.status_code == 400, response.status_code
print("PASSED")

print("========================================")
print("ALL ADMIN UNSUBSCRIBE TESTS PASSED")
print("Isolated database:", TEST_DB)

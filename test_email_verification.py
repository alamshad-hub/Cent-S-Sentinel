import os
import re
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import database

TEST_DB = "data/email_verification_test.db"
Path("data").mkdir(exist_ok=True)

if os.path.exists(TEST_DB):
    os.remove(TEST_DB)

database.DATABASE = TEST_DB

from main import app

app.config["TESTING"] = True
client = app.test_client()

def token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def add_subscriber(email, token, expiry):
    with database.get_connection() as conn:
        conn.execute(
            """
            INSERT INTO subscribers
            (email, verified, active, verification_token,
             verification_expires)
            VALUES (?, 0, 1, ?, ?)
            """,
            (email, token_hash(token), expiry)
        )

def get_subscriber(email):
    with database.get_connection() as conn:
        return conn.execute(
            """
            SELECT verified, active, verification_token,
                   verification_expires
            FROM subscribers
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

print("\nTEST 1: GET DOES NOT VERIFY")
valid_token = "valid-test-token"
future_expiry = (
    datetime.now(timezone.utc) + timedelta(hours=12)
).isoformat()

add_subscriber(
    "verify-test@example.invalid",
    valid_token,
    future_expiry
)

response = client.get("/verify/" + valid_token)
assert response.status_code == 200
assert b"Confirm email verification" in response.data

row = get_subscriber("verify-test@example.invalid")
assert row[0] == 0
assert row[2] == token_hash(valid_token)
print("PASSED: GET displays confirmation without changing subscriber status.")

print("\nTEST 2: CSRF PROTECTION")
response = client.post("/verify/" + valid_token)
assert response.status_code == 400

row = get_subscriber("verify-test@example.invalid")
assert row[0] == 0
print("PASSED: POST without CSRF token is rejected.")

print("\nTEST 3: CONFIRM VERIFICATION")
match = re.search(
    rb'name="csrf_token"\s+value="([^"]+)"',
    client.get("/verify/" + valid_token).data
)
assert match, "CSRF token not found."

csrf_token = match.group(1).decode()

response = client.post(
    "/verify/" + valid_token,
    data={"csrf_token": csrf_token}
)
assert response.status_code == 200
assert b"Email verified successfully" in response.data

row = get_subscriber("verify-test@example.invalid")
assert row[0] == 1
assert row[1] == 1
assert row[2] is None
assert row[3] is None
print("PASSED: Valid CSRF-protected POST verifies subscriber and clears token.")

print("\nTEST 4: REUSED TOKEN")
response = client.get("/verify/" + valid_token)
assert response.status_code == 400
print("PASSED: Reused verification token is rejected.")

print("\nTEST 5: INVALID TOKEN")
response = client.get("/verify/not-a-valid-token")
assert response.status_code == 400
print("PASSED: Invalid verification token is rejected.")

print("\nTEST 6: EXPIRED TOKEN")
expired_token = "expired-test-token"
past_expiry = (
    datetime.now(timezone.utc) - timedelta(hours=1)
).isoformat()

add_subscriber(
    "expired-test@example.invalid",
    expired_token,
    past_expiry
)

response = client.get("/verify/" + expired_token)
assert response.status_code == 400

row = get_subscriber("expired-test@example.invalid")
assert row[0] == 0
assert row[2] == token_hash(expired_token)
print("PASSED: Expired link is rejected and GET does not mutate the database.")

print("\nALL EMAIL VERIFICATION TESTS PASSED.")

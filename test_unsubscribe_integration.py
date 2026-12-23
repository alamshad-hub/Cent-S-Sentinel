import os
import re

import database

# Use a dedicated test database.
database.DATABASE = "data/unsubscribe_integration_test.db"

if os.path.exists(database.DATABASE):
    os.remove(database.DATABASE)

# Import only after selecting the isolated database.
from main import app
from database import get_connection
from unsubscribe_tokens import make_token

app.config["TESTING"] = True

with get_connection() as conn:
    cursor = conn.execute(
        """
        INSERT INTO subscribers (
            email, verified, active, unsubscribe_version
        )
        VALUES (?, 1, 1, 0)
        """,
        ("unsubscribe-test@example.com",)
    )
    subscriber_id = cursor.lastrowid

secret = app.config["SECRET_KEY"]

token = make_token(
    subscriber_id,
    0,
    secret
)

path = "/unsubscribe/" + token

print("TEST 1: Confirmation page loads")

client = app.test_client()
response = client.get(path)

assert response.status_code == 200
assert b"Confirm unsubscribe" in response.data

with get_connection() as conn:
    row = conn.execute(
        """
        SELECT active, unsubscribe_version
        FROM subscribers WHERE id = ?
        """,
        (subscriber_id,)
    ).fetchone()

assert row == (1, 0), row
print("PASSED: GET does not unsubscribe")


print("\nTEST 2: CSRF protection")

csrf_client = app.test_client()
csrf_response = csrf_client.get(path)

assert csrf_response.status_code == 200

blocked = csrf_client.post(path)

assert blocked.status_code == 400
print("PASSED: POST without CSRF token rejected")


print("\nTEST 3: Valid unsubscribe")

match = re.search(
    rb'name="csrf_token"\s+value="([^"]+)"',
    response.data
)

assert match is not None, "CSRF token not found"

csrf_token = match.group(1).decode()

response = client.post(
    path,
    data={"csrf_token": csrf_token}
)

assert response.status_code == 200
assert b"unsubscribed" in response.data.lower()

with get_connection() as conn:
    row = conn.execute(
        """
        SELECT active, unsubscribe_version,
               verification_token, verification_expires
        FROM subscribers WHERE id = ?
        """,
        (subscriber_id,)
    ).fetchone()

assert row == (0, 1, None, None), row
print("PASSED: Subscriber deactivated and token version increased")


print("\nTEST 4: Reusing old unsubscribe token")

response = client.get(path)

assert response.status_code == 400
print("PASSED: Old token rejected")


print("\nTEST 5: Invalid token")

response = client.get(
    "/unsubscribe/invalid-token"
)

assert response.status_code == 400
print("PASSED: Invalid token rejected")


print("\n================================")
print("ALL UNSUBSCRIBE TESTS PASSED")
print("================================")

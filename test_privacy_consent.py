import os
import re
from pathlib import Path
from unittest.mock import patch

import database

# Use a dedicated test database, never the live database.
database.DATABASE = "data/privacy_consent_test.db"

from main import app

app.config["TESTING"] = True
client = app.test_client()

print("\nTEST 1: HOMEPAGE")
response = client.get("/")
assert response.status_code == 200
assert b"Privacy Notice" in response.data
assert b"Development prototype" in response.data
print("PASSED: Homepage loads with development warning and privacy link.")

print("\nTEST 2: PRIVACY PAGE")
response = client.get("/privacy")
assert response.status_code == 200
assert b"Information the prototype stores" in response.data
assert b"Storage and retention" in response.data
assert b"Contact and public launch status" in response.data
print("PASSED: Privacy page loads with expected sections.")

print("\nTEST 3: CSRF PROTECTION")
response = client.post(
    "/subscribe",
    data={"email": "csrf-test@example.invalid", "consent": "yes"}
)
assert response.status_code == 400
print("PASSED: Subscription without CSRF token is rejected.")

print("\nTEST 4: CONSENT REQUIREMENT")
home = client.get("/")
match = re.search(
    rb'name="csrf_token"\s+value="([^"]+)"',
    home.data
)
assert match, "Could not find CSRF token on homepage."

csrf_token = match.group(1).decode()

response = client.post(
    "/subscribe",
    data={
        "csrf_token": csrf_token,
        "email": "no-consent@example.invalid"
    }
)
assert response.status_code == 400
assert b"Please provide consent" in response.data
print("PASSED: Subscription without consent is rejected.")

print("\nTEST 5: CONSENTED TEST SUBSCRIPTION")
with patch(
    "main.send_email",
    return_value={
        "sent": False,
        "mode": "DRY_RUN",
        "message": "Email preview only. Nothing was sent."
    }
) as mocked_sender:
    response = client.post(
        "/subscribe",
        data={
            "csrf_token": csrf_token,
            "email": "privacy-test@example.invalid",
            "consent": "yes"
        }
    )

assert response.status_code == 200
assert b"no verification email was sent" in response.data.lower()
mocked_sender.assert_called_once()
assert mocked_sender.call_args.args[0] == "privacy-test@example.invalid"
assert "[verification link withheld in dry-run]" in mocked_sender.call_args.args[2]
assert b"verify/" not in response.data

with database.get_connection() as conn:
    row = conn.execute(
        """SELECT email, verified, active, verification_token
           FROM subscribers WHERE email = ?""",
        ("privacy-test@example.invalid",)
    ).fetchone()

assert row is not None
assert row[1] == 0
assert row[2] == 1
assert row[3] is not None
print("PASSED: Consented test subscription stored only in test database.")
print("PASSED: No real verification email was sent.")

print("\nALL PRIVACY AND CONSENT TESTS PASSED.")

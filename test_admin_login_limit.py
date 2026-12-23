import os
from unittest.mock import patch
from werkzeug.security import generate_password_hash

import database

# Never use the live database.
database.DATABASE = "data/admin_login_limit_test.db"

# Import app only after selecting the isolated database.
from main import app

app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

client = app.test_client()

test_ip = "192.0.2.10"
other_ip = "192.0.2.11"

# Reset only the two dummy IPs in the isolated test database.
with database.get_connection() as conn:
    conn.execute(
        "DELETE FROM admin_login_attempts WHERE ip_address IN (?, ?)",
        (test_ip, other_ip),
    )

test_username = "rate-limit-test-admin"
test_password_hash = generate_password_hash("dummy-test-password")

dummy_environment = {
    "ADMIN_USERNAME": test_username,
    "ADMIN_PASSWORD_HASH": test_password_hash,
}

print("\nTEST 1: FIVE FAILED LOGIN ATTEMPTS")

with patch.dict(os.environ, dummy_environment):
    for attempt in range(1, 6):
        response = client.post(
            "/admin/login",
            data={
                "username": test_username,
                "password": "wrong-dummy-password",
            },
            environ_base={"REMOTE_ADDR": test_ip},
        )
        assert response.status_code == 200, (
            attempt, response.status_code
        )

print("PASSED: Five incorrect attempts were recorded.")

print("\nTEST 2: SIXTH ATTEMPT IS BLOCKED")

with patch.dict(os.environ, dummy_environment):
    response = client.post(
        "/admin/login",
        data={
            "username": test_username,
            "password": "wrong-dummy-password",
        },
        environ_base={"REMOTE_ADDR": test_ip},
    )

assert response.status_code == 429, response.status_code
print("PASSED: Login temporarily blocked with HTTP 429.")

print("\nTEST 3: LOCKOUT STORED IN TEST DATABASE")

with database.get_connection() as conn:
    row = conn.execute(
        """SELECT failed_attempts, locked_until
           FROM admin_login_attempts WHERE ip_address = ?""",
        (test_ip,),
    ).fetchone()

assert row is not None
assert row[0] == 5, row
assert row[1] is not None, row

print("PASSED:", row)

print("\nTEST 4: LOCKED IP CANNOT LOG IN WITH CORRECT PASSWORD")

with patch.dict(os.environ, dummy_environment):
    response = client.post(
        "/admin/login",
        data={
            "username": test_username,
            "password": "dummy-test-password",
        },
        environ_base={"REMOTE_ADDR": test_ip},
    )

assert response.status_code == 429, response.status_code
print("PASSED: Correct password is still blocked during lockout.")

print("\nTEST 5: DIFFERENT IP CAN LOG IN")

other_ip = "192.0.2.11"

with patch.dict(os.environ, dummy_environment):
    response = client.post(
        "/admin/login",
        data={
            "username": test_username,
            "password": "dummy-test-password",
        },
        environ_base={"REMOTE_ADDR": other_ip},
    )

assert response.status_code == 302, response.status_code
print("PASSED: Successful login from a separate test IP.")

with database.get_connection() as conn:
    cleared = conn.execute(
        "SELECT 1 FROM admin_login_attempts WHERE ip_address = ?",
        (other_ip,),
    ).fetchone()

assert cleared is None
print("PASSED: Successful login leaves no failed-attempt record.")

print("\nALL ADMIN LOGIN RATE-LIMIT TESTS PASSED.")
print("Only the dedicated test database was used.")

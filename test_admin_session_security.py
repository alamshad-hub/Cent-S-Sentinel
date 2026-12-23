import os
from unittest.mock import patch
from werkzeug.security import generate_password_hash

import database

# Isolated database only.
database.DATABASE = "data/admin_session_test.db"

from main import app

app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

client = app.test_client()

username = "session-test-admin"
password = "dummy-session-password"

environment = {
    "ADMIN_USERNAME": username,
    "ADMIN_PASSWORD_HASH": generate_password_hash(password),
}

print("\nTEST 1: SESSION CONFIGURATION")

assert app.config["SESSION_COOKIE_HTTPONLY"] is True
assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
assert app.permanent_session_lifetime.total_seconds() == 1800
print("PASSED: HttpOnly, SameSite and 30-minute lifetime.")

print("\nTEST 2: UNAUTHENTICATED DASHBOARD")

response = client.get("/admin/")
assert response.status_code == 302
print("PASSED: Dashboard requires authentication.")

print("\nTEST 3: LOGIN WITH DUMMY CREDENTIALS")

with patch.dict(os.environ, environment):
    response = client.post(
        "/admin/login",
        data={"username": username, "password": password},
        environ_base={"REMOTE_ADDR": "192.0.2.20"},
    )

assert response.status_code == 302
cookie = response.headers.get("Set-Cookie", "")
assert "HttpOnly" in cookie
assert "SameSite=Lax" in cookie
print("PASSED: Login succeeds and session cookie flags are present.")

print("\nTEST 4: AUTHENTICATED DASHBOARD")

response = client.get("/admin/")
assert response.status_code == 200
print("PASSED: Authenticated session accesses dashboard.")

print("\nTEST 5: LOGOUT")

response = client.post("/admin/logout")
assert response.status_code == 302
print("PASSED: Logout completes.")

print("\nTEST 6: DASHBOARD AFTER LOGOUT")

response = client.get("/admin/")
assert response.status_code == 302
print("PASSED: Dashboard access is denied after logout.")

print("\nALL ADMIN SESSION SECURITY TESTS PASSED.")
print("Only the isolated test database and dummy credentials were used.")

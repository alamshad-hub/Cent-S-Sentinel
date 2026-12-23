from getpass import getpass
from dotenv import set_key
from werkzeug.security import generate_password_hash

username = input("Choose admin username: ").strip()

if not username or len(username) > 50:
    raise SystemExit("Invalid username.")

password = getpass("Choose admin password (minimum 14 characters): ")
confirm = getpass("Confirm admin password: ")

if len(password) < 14:
    raise SystemExit("Password must be at least 14 characters.")

if password != confirm:
    raise SystemExit("Passwords do not match.")

password_hash = generate_password_hash(password)

set_key(".env", "ADMIN_USERNAME", username)
set_key(".env", "ADMIN_PASSWORD_HASH", password_hash)

print("Admin credentials saved securely in .env.")
print("The password itself was not stored.")

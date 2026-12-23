import os
import database

TEST_DB = "data/unsubscribe_delivery_failure_test.db"
os.makedirs("data", exist_ok=True)

if os.path.exists(TEST_DB):
    os.remove(TEST_DB)

database.DATABASE = TEST_DB
database.initialize_database()

# Simulate live-processing checks, but deliberately omit public URL.
os.environ["EMAIL_DRY_RUN"] = "false"
os.environ["EMAIL_SEND_ENABLED"] = "true"
os.environ.pop("PUBLIC_BASE_URL", None)

with database.get_connection() as conn:
    cursor = conn.execute("""
        INSERT INTO calendar_entries (
            entry_key, format, university, region, city,
            booking_deadline, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "failure-test-001", "CENT@HOME",
        "Failure Test University", "TEST REGION",
        "TEST CITY", "30/11/2026", "5",
        "AVAILABLE SEATS", "05/12/2026"
    ))

    event_cursor = conn.execute("""
        INSERT INTO event_history (
            entry_key, event_type, university, format,
            city, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "failure-test-001", "NEW_ENTRY",
        "Failure Test University", "CENT@HOME",
        "TEST CITY", "5", "AVAILABLE SEATS", "05/12/2026"
    ))

    event_id = event_cursor.lastrowid

    conn.execute("""
        INSERT INTO notification_deliveries (
            event_id, channel, recipient, status, attempts
        ) VALUES (?, 'EMAIL', ?, 'PENDING', 0)
    """, (event_id, "failure-test@example.com"))

import delivery_worker

def forbidden_email_sender(*args, **kwargs):
    raise AssertionError("Email sender must NOT be called.")

delivery_worker.send_email = forbidden_email_sender

print("TEST: Missing public URL fails safely")
delivery_worker.process_pending(dry_run=False, limit=10)

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, last_error, sent_at
        FROM notification_deliveries
        WHERE event_id = ?
    """, (event_id,)).fetchone()

assert row[0] == "FAILED", row
assert row[1] == 1, row
assert "PUBLIC_BASE_URL" in row[2], row
assert row[3] is None, row

print("PASSED: Delivery marked FAILED")
print("PASSED: Attempt count increased to 1")
print("PASSED: Email sender was never called")
print("PASSED: No email was sent")
print("FINAL RESULT:", row)
print("ALL UNSUBSCRIBE DELIVERY FAILURE TESTS PASSED")
print("Isolated database:", TEST_DB)

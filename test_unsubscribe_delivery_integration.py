import os
from unittest.mock import patch

import database

# Dedicated test database only.
database.DATABASE = "data/unsubscribe_delivery_integration_test.db"
database.initialize_database()

with database.get_connection() as conn:
    conn.execute("DELETE FROM notification_deliveries")
    conn.execute("DELETE FROM event_history")
    conn.execute("DELETE FROM calendar_entries")
    conn.execute("DELETE FROM subscribers")

    # The notification builder requires a matching calendar entry.
    conn.execute("""
        INSERT INTO calendar_entries (
            entry_key, format, university, region, city,
            booking_deadline, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "unsubscribe-integration-001",
        "CENT@HOME",
        "Integration Test University",
        "TEST REGION",
        "TEST CITY",
        "30/11/2026",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    cursor = conn.execute("""
        INSERT INTO event_history (
            entry_key, event_type, university, format,
            city, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "unsubscribe-integration-001",
        "NEW_ENTRY",
        "Integration Test University",
        "CENT@HOME",
        "TEST CITY",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))
    event_id = cursor.lastrowid

    conn.execute("""
        INSERT INTO subscribers (email, verified, active)
        VALUES (?, 1, 0)
    """, ("inactive-test@example.invalid",))

    conn.execute("""
        INSERT INTO subscribers (email, verified, active)
        VALUES (?, 1, 1)
    """, ("active-test@example.invalid",))

    conn.execute("""
        INSERT INTO notification_deliveries
        (event_id, channel, recipient, status, attempts)
        VALUES (?, 'EMAIL', ?, 'PENDING', 0)
    """, (event_id, "inactive-test@example.invalid"))

    conn.execute("""
        INSERT INTO notification_deliveries
        (event_id, channel, recipient, status, attempts)
        VALUES (?, 'EMAIL', ?, 'PENDING', 0)
    """, (event_id, "active-test@example.invalid"))

    conn.execute("""
        INSERT INTO notification_deliveries
        (event_id, channel, recipient, status, attempts)
        VALUES (?, 'TELEGRAM', ?, 'PENDING', 0)
    """, (event_id, "test-admin-chat"))

    conn.execute("""
        INSERT INTO notification_deliveries
        (event_id, channel, recipient, status, attempts)
        VALUES (?, 'EMAIL', ?, 'PENDING', 0)
    """, (event_id, "dry-run-test@example.invalid"))

import delivery_worker

dummy_environment = {
    "SECRET_KEY": "isolated-integration-test-secret",
    "PUBLIC_BASE_URL": "https://sentinel.example.invalid",
    "EMAIL_DRY_RUN": "false",
    "EMAIL_SEND_ENABLED": "true",
    "TELEGRAM_DRY_RUN": "false",
    "TELEGRAM_SEND_ENABLED": "true",
    "TELEGRAM_CHAT_ID": "test-admin-chat",
    "TELEGRAM_ADMIN_ALERTS_ENABLED": "true",
}

print("\nTEST 1: LIVE-PATH MOCKED DELIVERY")

with patch.dict(os.environ, dummy_environment):
    with patch.object(
        delivery_worker,
        "send_email",
        return_value={"sent": True, "message": "MOCK EMAIL SENT"}
    ) as mocked_email:
        with patch.object(
            delivery_worker,
            "send_telegram",
            return_value={"sent": True, "message": "MOCK TELEGRAM SENT"}
        ) as mocked_telegram:

            # Process only the first three deliveries.
            delivery_worker.process_pending(dry_run=False, limit=3)

            assert mocked_email.call_count == 1, mocked_email.call_count
            assert mocked_telegram.call_count == 1, mocked_telegram.call_count
            assert mocked_telegram.call_args.kwargs["chat_id"] == "test-admin-chat"
            print("PASSED: Correct Telegram recipient chat ID passed.")
            email_body = mocked_email.call_args.args[2]
            telegram_message = mocked_telegram.call_args.args[0]

            assert "/unsubscribe/" in email_body
            assert "unsubscribe" not in telegram_message.lower()

            print("PASSED: Only eligible subscriber reached email sender.")
            print("PASSED: Email contains unsubscribe URL.")
            print("PASSED: Telegram contains no unsubscribe URL.")

with database.get_connection() as conn:
    rows = conn.execute("""
        SELECT channel, recipient, status, attempts
        FROM notification_deliveries
        ORDER BY id
    """).fetchall()

inactive_row, active_row, telegram_row, dry_run_row = rows

assert inactive_row[2:] == ("CANCELLED", 0), inactive_row
assert active_row[2:] == ("SENT", 1), active_row
assert telegram_row[2:] == ("SENT", 1), telegram_row
assert dry_run_row[2:] == ("PENDING", 0), dry_run_row

print("\nTEST 2: INACTIVE SUBSCRIBER")
print("PASSED:", inactive_row[2:])

print("\nTEST 3: ACTIVE VERIFIED SUBSCRIBER")
print("PASSED:", active_row[2:])

print("\nTEST 4: TELEGRAM")
print("PASSED:", telegram_row[2:])

print("\nTEST 5: DRY-RUN DELIVERY")

with patch.object(
    delivery_worker,
    "send_email",
    return_value={"sent": False, "message": "DRY RUN MOCK"}
):
    delivery_worker.process_pending(dry_run=True, limit=10)

with database.get_connection() as conn:
    final_dry_run = conn.execute("""
        SELECT status, attempts, sent_at
        FROM notification_deliveries
        WHERE recipient = ?
    """, ("dry-run-test@example.invalid",)).fetchone()

assert final_dry_run == ("PENDING", 0, None), final_dry_run

print("PASSED:", final_dry_run)
print("\nALL UNSUBSCRIBE DELIVERY INTEGRATION TESTS PASSED.")

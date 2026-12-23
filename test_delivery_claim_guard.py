import os
from unittest.mock import patch

import database

database.DATABASE = "data/delivery_claim_guard_test.db"
database.initialize_database()

with database.get_connection() as conn:
    conn.execute("DELETE FROM notification_deliveries")
    conn.execute("DELETE FROM event_history")
    conn.execute("DELETE FROM calendar_entries")

    conn.execute("""
        INSERT INTO calendar_entries (
            entry_key, format, university, region, city,
            booking_deadline, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "claim-guard-test",
        "CENT@HOME",
        "Claim Guard University",
        "TEST REGION",
        "TEST CITY",
        "30/11/2026",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    event = conn.execute("""
        INSERT INTO event_history (
            entry_key, event_type, university, format,
            city, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "claim-guard-test",
        "NEW_ENTRY",
        "Claim Guard University",
        "CENT@HOME",
        "TEST CITY",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    event_id = event.lastrowid

    delivery = conn.execute("""
        INSERT INTO notification_deliveries (
            event_id, channel, recipient, status, attempts
        ) VALUES (?, 'EMAIL', ?, 'PENDING', 0)
    """, (event_id, "claim-guard@example.com"))

    delivery_id = delivery.lastrowid

import delivery_worker

print("TEST: Rejected claim must not mark delivery FAILED")

with patch.dict(os.environ, {
    "EMAIL_DRY_RUN": "false",
    "EMAIL_SEND_ENABLED": "true"
}):
    with patch.object(
        delivery_worker, "claim_delivery", return_value=False
    ) as claim, patch.object(
        delivery_worker, "mark_failed"
    ) as mark_failed, patch.object(
        delivery_worker, "build_notification"
    ) as build_notification, patch.object(
        delivery_worker, "send_email"
    ) as send_email:

        delivery_worker.process_pending(dry_run=False, limit=10)

        claim.assert_called_once_with(delivery_id)
        mark_failed.assert_not_called()
        build_notification.assert_not_called()
        send_email.assert_not_called()

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, sent_at
        FROM notification_deliveries
        WHERE id = ?
    """, (delivery_id,)).fetchone()

assert row == ("PENDING", 0, None), row

print("CLAIM REJECTION: PASSED")
print("FAILURE STATUS UNCHANGED: PASSED")
print("NO NOTIFICATION BUILT OR SENT: PASSED")
print("FINAL DATABASE STATE:", row)
print("ALL CLAIM GUARD TESTS PASSED")

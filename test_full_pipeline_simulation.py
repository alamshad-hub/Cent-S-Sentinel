import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import database

# Use a completely separate temporary database.
with tempfile.TemporaryDirectory() as temp_dir:
    database.DATABASE = str(Path(temp_dir) / "pipeline_test.db")
    database.initialize_database()

    import monitor
    import delivery_worker

    # Add one verified, active test subscriber.
    with database.get_connection() as conn:
        conn.execute("""
            INSERT INTO subscribers (email, verified, active)
            VALUES (?, 1, 1)
        """, ("pipeline-test@example.invalid",))

    entry = {
        "FORMAT": "CENT@HOME",
        "UNIVERSITY": "Pipeline Test University",
        "REGION / FOREIGN COUNTRY": "TEST REGION",
        "CITY": "TEST CITY",
        "BOOKINGS DEADLINE": "30/11/2026",
        "SEATS": "---",
        "STATE": "NOT AVAILABLE",
        "DATE": "05/12/2026"
    }

    versions = []

    for state, seats in [
        ("NOT AVAILABLE", "---"),
        ("AVAILABLE SEATS", "5"),
        ("AVAILABLE SEATS", "8")
    ]:
        current = entry.copy()
        current["STATE"] = state
        current["SEATS"] = seats
        versions.append([current])

    print("\nTEST 1: SIMULATED CALENDAR CHECKS")

    with patch.object(
        monitor,
        "fetch_calendar",
        side_effect=versions
    ):
        first = monitor.check_calendar()
        second = monitor.check_calendar()
        third = monitor.check_calendar()

    assert len(first["new_entries"]) == 1
    assert len(second["availability_changes"]) == 1
    assert len(third["seat_increases"]) == 1

    print("PASSED: New entry detected.")
    print("PASSED: Availability change detected.")
    print("PASSED: Seat increase detected.")

    print("\nTEST 2: EVENT HISTORY AND QUEUE")

    with database.get_connection() as conn:
        events = conn.execute("""
            SELECT event_type
            FROM event_history
            ORDER BY id
        """).fetchall()

        deliveries = conn.execute("""
            SELECT channel, recipient, status, attempts
            FROM notification_deliveries
            ORDER BY id
        """).fetchall()

    expected_events = [
        ("NEW_ENTRY",),
        ("BECAME_AVAILABLE",),
        ("SEATS_INCREASED",)
    ]

    assert events == expected_events, events
    assert len(deliveries) == 3, deliveries
    assert all(row[0] == "EMAIL" for row in deliveries)
    assert all(row[2] == "PENDING" for row in deliveries)

    print("PASSED: All three events recorded.")
    print("PASSED: Three email deliveries queued.")
    print("PASSED: All deliveries initially pending.")

    print("\nTEST 3: DRY-RUN DELIVERY")

    with patch.object(
        delivery_worker,
        "send_email",
        return_value={
            "sent": False,
            "message": "SIMULATED DRY RUN"
        }
    ) as mocked_email:

        with patch.dict(os.environ, {
            "EMAIL_DRY_RUN": "true",
            "EMAIL_SEND_ENABLED": "false",
            "TELEGRAM_DRY_RUN": "true",
            "TELEGRAM_SEND_ENABLED": "false"
        }):
            delivery_worker.process_pending(
                dry_run=True,
                limit=10
            )

    assert mocked_email.call_count == 3

    with database.get_connection() as conn:
        final_rows = conn.execute("""
            SELECT status, attempts, sent_at
            FROM notification_deliveries
            ORDER BY id
        """).fetchall()

    assert final_rows == [
        ("PENDING", 0, None),
        ("PENDING", 0, None),
        ("PENDING", 0, None)
    ], final_rows

    print("PASSED: Three dry-run previews processed.")
    print("PASSED: No delivery marked as sent.")
    print("PASSED: No attempts consumed.")

    print("\nALL FULL PIPELINE SIMULATION TESTS PASSED.")
    print("Temporary test database will now be discarded.")

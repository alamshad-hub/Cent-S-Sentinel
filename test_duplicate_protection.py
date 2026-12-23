import tempfile
from pathlib import Path
from unittest.mock import patch

import database

with tempfile.TemporaryDirectory() as temp_dir:
    database.DATABASE = str(Path(temp_dir) / "duplicate_test.db")
    database.initialize_database()

    import monitor

    entry = {
        "FORMAT": "CENT@HOME",
        "UNIVERSITY": "Duplicate Test University",
        "REGION / FOREIGN COUNTRY": "TEST REGION",
        "CITY": "TEST CITY",
        "BOOKINGS DEADLINE": "30/11/2026",
        "SEATS": "5",
        "STATE": "AVAILABLE SEATS",
        "DATE": "05/12/2026"
    }

    with database.get_connection() as conn:
        conn.execute("""
            INSERT INTO subscribers (email, verified, active)
            VALUES (?, 1, 1)
        """, ("duplicate-test@example.invalid",))

    print("\nTEST 1: FIRST CALENDAR CHECK")

    with patch.object(monitor, "fetch_calendar", return_value=[entry]):
        first = monitor.check_calendar()

    assert len(first["new_entries"]) == 1
    print("PASSED: First entry detected.")

    print("\nTEST 2: REPEATED CALENDAR CHECK")

    with patch.object(monitor, "fetch_calendar", return_value=[entry]):
        second = monitor.check_calendar()
        third = monitor.check_calendar()

    assert len(second["new_entries"]) == 0
    assert len(second["availability_changes"]) == 0
    assert len(second["seat_increases"]) == 0
    assert len(third["new_entries"]) == 0
    print("PASSED: Repeated checks created no new events.")

    print("\nTEST 3: DUPLICATE ROW IN ONE CALENDAR RESPONSE")

    with patch.object(
        monitor,
        "fetch_calendar",
        return_value=[entry, entry.copy()]
    ):
        fourth = monitor.check_calendar()

    assert all(not fourth[key] for key in (
        "new_entries",
        "availability_changes",
        "seat_increases"
    ))
    print("PASSED: Duplicate row created no additional event.")

    print("\nTEST 4: DATABASE COUNTS")

    with database.get_connection() as conn:
        event_count = conn.execute(
            "SELECT COUNT(*) FROM event_history"
        ).fetchone()[0]

        delivery_count = conn.execute(
            "SELECT COUNT(*) FROM notification_deliveries"
        ).fetchone()[0]

        calendar_count = conn.execute(
            "SELECT COUNT(*) FROM calendar_entries"
        ).fetchone()[0]

    print("Calendar entries:", calendar_count)
    print("Event history:", event_count)
    print("Notification deliveries:", delivery_count)

    assert calendar_count == 1, calendar_count
    assert event_count == 1, event_count
    assert delivery_count == 1, delivery_count

    print("\nALL DUPLICATE-PROTECTION TESTS PASSED.")
    print("Temporary database will now be discarded.")

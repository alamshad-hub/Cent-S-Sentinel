import tempfile
from pathlib import Path
from unittest.mock import patch

import database


original_database = database.DATABASE

try:
    with tempfile.TemporaryDirectory() as temp_dir:
        database.DATABASE = str(Path(temp_dir) / "scope_test.db")
        database.initialize_database()

        import monitor

        home_entry = {
            "FORMAT": "CENT@HOME",
            "UNIVERSITY": "Home Test University",
            "REGION / FOREIGN COUNTRY": "TEST REGION",
            "CITY": "TEST CITY",
            "BOOKINGS DEADLINE": "30/11/2026",
            "SEATS": "5",
            "STATE": "AVAILABLE SEATS",
            "DATE": "05/12/2026"
        }

        uni_entry = {
            **home_entry,
            "FORMAT": "CENT@UNI",
            "UNIVERSITY": "University Test Entry"
        }

        with patch.object(
            monitor,
            "fetch_calendar",
            return_value=[home_entry, uni_entry]
        ):
            result = monitor.check_calendar()

        assert len(result["new_entries"]) == 1
        assert result["new_entries"][0]["FORMAT"] == "CENT@HOME"

        with database.get_connection() as conn:
            rows = conn.execute(
                "SELECT format, university FROM calendar_entries"
            ).fetchall()

        assert len(rows) == 1, rows
        assert rows[0][0] == "CENT@HOME", rows

        print("PASSED: CENT@HOME entry retained.")
        print("PASSED: CENT@UNI entry excluded.")
        print("PASSED: Only CENT@HOME stored in database.")
        print("\nALL FORMAT-SCOPE TESTS PASSED.")

finally:
    database.DATABASE = original_database

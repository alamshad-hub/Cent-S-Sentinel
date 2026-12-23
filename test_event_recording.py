import tempfile
import unittest
import sqlite3
from pathlib import Path
from unittest.mock import patch

import database
import monitor


class TestEventRecording(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_database = database.DATABASE
        database.DATABASE = str(
            Path(self.temp_dir.name) / "event_recording_test.db"
        )

    def tearDown(self):
        database.DATABASE = self.old_database
        self.temp_dir.cleanup()

    def test_new_entry_records_event_and_delivery(self):
        entry = {
            "FORMAT": "CENT@HOME",
            "UNIVERSITY": "Recording Test University",
            "REGION / FOREIGN COUNTRY": "TEST REGION",
            "CITY": "TEST CITY",
            "BOOKINGS DEADLINE": "30/11/2026",
            "SEATS": "5",
            "STATE": "AVAILABLE SEATS",
            "DATE": "05/12/2026"
        }

        with patch.object(monitor, "fetch_calendar", return_value=[entry]):
            result = monitor.check_calendar()

        self.assertEqual(len(result["new_entries"]), 1)

        with sqlite3.connect(database.DATABASE) as conn:
            events = conn.execute(
                "SELECT event_type, university, notification_status "
                "FROM event_history"
            ).fetchall()

            entries = conn.execute(
                "SELECT university FROM calendar_entries"
            ).fetchall()

            deliveries = conn.execute(
                "SELECT event_id, channel, status "
                "FROM notification_deliveries"
            ).fetchall()

        self.assertEqual(
            events,
            [("NEW_ENTRY", "Recording Test University", "PENDING")]
        )
        self.assertEqual(
            entries,
            [("Recording Test University",)]
        )
        self.assertEqual(len(deliveries), 0)

        print("PASSED: Event recorded correctly.")
        print("PASSED: Calendar entry stored.")
        print("PASSED: No delivery created without subscribers.")


if __name__ == "__main__":
    unittest.main(verbosity=2)

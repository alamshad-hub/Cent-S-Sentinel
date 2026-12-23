import tempfile
import unittest
import sqlite3
from pathlib import Path
from unittest.mock import patch

import database
import monitor


class TestEventChanges(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_database = database.DATABASE
        database.DATABASE = str(
            Path(self.temp_dir.name) / "event_test.db"
        )

    def tearDown(self):
        database.DATABASE = self.old_database
        self.temp_dir.cleanup()

    def entry(self, seats="---", state="NOT LONGER AVAILABLE"):
        return {
            "FORMAT": "CENT@HOME",
            "UNIVERSITY": "Test University",
            "REGION / FOREIGN COUNTRY": "TEST REGION",
            "CITY": "TEST CITY",
            "BOOKINGS DEADLINE": "30/11/2026",
            "SEATS": seats,
            "STATE": state,
            "DATE": "05/12/2026"
        }

    def run_monitor(self, entry):
        with patch.object(monitor, "fetch_calendar", return_value=[entry]):
            return monitor.check_calendar()

    def get_events(self):
        with sqlite3.connect(database.DATABASE) as conn:
            return [
                row[0] for row in conn.execute(
                    "SELECT event_type FROM event_history ORDER BY id"
                ).fetchall()
            ]

    def test_availability_change(self):
        self.run_monitor(self.entry())

        result = self.run_monitor(
            self.entry("5", "AVAILABLE SEATS")
        )

        self.assertEqual(len(result["availability_changes"]), 1)
        self.assertEqual(
            self.get_events(),
            ["NEW_ENTRY", "BECAME_AVAILABLE"]
        )

    def test_seat_increase(self):
        self.run_monitor(
            self.entry("3", "AVAILABLE SEATS")
        )

        result = self.run_monitor(
            self.entry("5", "AVAILABLE SEATS")
        )

        self.assertEqual(len(result["seat_increases"]), 1)
        self.assertEqual(
            self.get_events(),
            ["NEW_ENTRY", "SEATS_INCREASED"]
        )

    def test_unchanged_entry_creates_no_new_event(self):
        entry = self.entry("5", "AVAILABLE SEATS")

        self.run_monitor(entry)
        self.run_monitor(entry)

        self.assertEqual(
            self.get_events(),
            ["NEW_ENTRY"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

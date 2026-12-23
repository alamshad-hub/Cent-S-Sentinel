import tempfile
import unittest
import sqlite3
from pathlib import Path
from unittest.mock import patch

import database
import monitor


class TestTelegramSubscriberQueue(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_database = database.DATABASE

        database.DATABASE = str(
            Path(self.temp_dir.name) / "telegram_queue_test.db"
        )

        database.initialize_database()

        with database.get_connection() as conn:
            conn.execute("""
                INSERT INTO telegram_subscribers
                (chat_id, active)
                VALUES ('FRIEND_ACTIVE', 1)
            """)

            conn.execute("""
                INSERT INTO telegram_subscribers
                (chat_id, active)
                VALUES ('FRIEND_STOPPED', 0)
            """)

            conn.execute("""
                INSERT INTO subscribers
                (email, verified, active)
                VALUES ('friend@example.test', 1, 1)
            """)

    def tearDown(self):
        database.DATABASE = self.old_database
        self.temp_dir.cleanup()

    def entry(self):
        return {
            "FORMAT": "CENT@HOME",
            "UNIVERSITY": "Test University",
            "REGION / FOREIGN COUNTRY": "TEST REGION",
            "CITY": "TEST CITY",
            "BOOKINGS DEADLINE": "30/11/2026",
            "SEATS": "---",
            "STATE": "NOT LONGER AVAILABLE",
            "DATE": "05/12/2026"
        }

    def run_monitor(self):
        with patch.object(
            monitor,
            "fetch_calendar",
            return_value=[self.entry()]
        ):
            with patch.dict(
                "os.environ",
                {
                    "TELEGRAM_ADMIN_ALERTS_ENABLED": "true",
                    "TELEGRAM_CHAT_ID": "ADMIN_CHAT"
                }
            ):
                monitor.check_calendar()

    def deliveries(self):
        with sqlite3.connect(database.DATABASE) as conn:
            return conn.execute("""
                SELECT channel, recipient
                FROM notification_deliveries
                ORDER BY channel, recipient
            """).fetchall()

    def test_active_telegram_subscriber_is_queued(self):
        self.run_monitor()

        rows = self.deliveries()

        self.assertIn(
            ("TELEGRAM", "FRIEND_ACTIVE"),
            rows
        )

        print("PASSED: Active Telegram subscriber queued.")

    def test_stopped_subscriber_is_not_queued(self):
        self.run_monitor()

        rows = self.deliveries()

        self.assertNotIn(
            ("TELEGRAM", "FRIEND_STOPPED"),
            rows
        )

        print("PASSED: Unsubscribed Telegram user excluded.")

    def test_admin_alert_is_preserved(self):
        self.run_monitor()

        rows = self.deliveries()

        self.assertIn(
            ("TELEGRAM", "ADMIN_CHAT"),
            rows
        )

        print("PASSED: Admin Telegram alert preserved.")

    def test_email_delivery_is_preserved(self):
        self.run_monitor()

        rows = self.deliveries()

        self.assertIn(
            ("EMAIL", "friend@example.test"),
            rows
        )

        print("PASSED: Verified email subscriber queued.")

    def test_no_duplicate_telegram_delivery(self):
        self.run_monitor()

        first = self.deliveries()

        # The same calendar entry is unchanged on the second check.
        self.run_monitor()

        second = self.deliveries()

        self.assertEqual(first, second)

        print("PASSED: No duplicate delivery created.")


if __name__ == "__main__":
    unittest.main(verbosity=2)

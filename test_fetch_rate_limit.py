import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from fetch_rate_limit import reserve_fetch_slot


class TestFetchRateLimit(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_database = database.DATABASE
        database.DATABASE = str(Path(self.temp_dir.name) / "rate_test.db")
        self.clock = patch("fetch_rate_limit.time.time", return_value=1000)
        self.mock_clock = self.clock.start()
        self.addCleanup(self.clock.stop)
        self.addCleanup(self.restore_database)

    def restore_database(self):
        database.DATABASE = self.old_database
        self.temp_dir.cleanup()

    def test_first_fetch_is_allowed(self):
        reserve_fetch_slot()

    def test_second_fetch_is_blocked(self):
        reserve_fetch_slot()
        self.mock_clock.return_value = 1100

        with self.assertRaisesRegex(RuntimeError, "rate limit"):
            reserve_fetch_slot()

    def test_fetch_allowed_after_300_seconds(self):
        reserve_fetch_slot()
        self.mock_clock.return_value = 1300
        reserve_fetch_slot()

    def test_failed_attempt_still_reserves_slot(self):
        reserve_fetch_slot()
        self.mock_clock.return_value = 1001

        with self.assertRaises(RuntimeError):
            reserve_fetch_slot()


if __name__ == "__main__":
    unittest.main(verbosity=2)

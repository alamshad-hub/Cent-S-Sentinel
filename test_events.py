import unittest
from detector import detect_event


class TestEvents(unittest.TestCase):

    def setUp(self):
        self.previous = {
            "STATE": "NOT LONGER AVAILABLE",
            "SEATS": "---"
        }

        self.available = {
            "STATE": "AVAILABLE SEATS",
            "SEATS": "5"
        }

    def test_new_publication(self):
        self.assertEqual(
            detect_event(None, self.available),
            "NEW_ENTRY"
        )

    def test_availability_change(self):
        self.assertEqual(
            detect_event(self.previous, self.available),
            "BECAME_AVAILABLE"
        )

    def test_seat_increase(self):
        old = {"STATE": "AVAILABLE SEATS", "SEATS": "5"}
        new = {"STATE": "AVAILABLE SEATS", "SEATS": "8"}

        self.assertEqual(
            detect_event(old, new),
            "SEATS_INCREASED"
        )

    def test_no_change(self):
        self.assertIsNone(
            detect_event(self.available, self.available)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

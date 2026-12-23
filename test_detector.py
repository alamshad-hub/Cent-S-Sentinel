import unittest
from detector import detect_event


class TestDetector(unittest.TestCase):

    def test_new_entry(self):
        current = {"STATE": "NOT AVAILABLE", "SEATS": "---"}
        self.assertEqual(detect_event(None, current), "NEW_ENTRY")

    def test_becomes_available(self):
        previous = {"STATE": "NOT AVAILABLE", "SEATS": "---"}
        current = {"STATE": "AVAILABLE SEATS", "SEATS": "5"}
        self.assertEqual(
            detect_event(previous, current),
            "BECAME_AVAILABLE"
        )

    def test_seat_increase(self):
        previous = {"STATE": "AVAILABLE SEATS", "SEATS": "5"}
        current = {"STATE": "AVAILABLE SEATS", "SEATS": "8"}
        self.assertEqual(
            detect_event(previous, current),
            "SEATS_INCREASED"
        )

    def test_no_change(self):
        previous = {"STATE": "AVAILABLE SEATS", "SEATS": "5"}
        current = {"STATE": "AVAILABLE SEATS", "SEATS": "5"}
        self.assertIsNone(detect_event(previous, current))


if __name__ == "__main__":
    unittest.main()

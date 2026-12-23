import unittest
from unittest.mock import patch

import calendar_fetcher


HTML = """
<html>
<body>
<table>
<tr>
<th>FORMAT</th>
<th>UNIVERSITY</th>
<th>REGION / FOREIGN COUNTRY</th>
<th>CITY</th>
<th>BOOKINGS DEADLINE</th>
<th>SEATS</th>
<th>STATE</th>
<th>DATE</th>
</tr>
<tr>
<td>CENT@HOME</td>
<td>Test University</td>
<td>TEST REGION</td>
<td>TEST CITY</td>
<td>30/11/2026</td>
<td>5</td>
<td>AVAILABLE SEATS</td>
<td>05/12/2026</td>
</tr>
</table>
</body>
</html>
"""


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return HTML.encode("utf-8")


class TestCalendarParser(unittest.TestCase):

    def setUp(self):
        self.rate_limit_patch = patch.object(
            calendar_fetcher, "reserve_fetch_slot"
        )
        self.rate_limit_patch.start()
        self.addCleanup(self.rate_limit_patch.stop)


    def test_parses_expected_fields(self):
        with patch.object(
            calendar_fetcher,
            "urlopen",
            return_value=FakeResponse()
        ):
            entries = calendar_fetcher.fetch_calendar()

        self.assertEqual(len(entries), 1)

        entry = entries[0]

        expected_fields = [
            "FORMAT",
            "UNIVERSITY",
            "REGION / FOREIGN COUNTRY",
            "CITY",
            "BOOKINGS DEADLINE",
            "SEATS",
            "STATE",
            "DATE"
        ]

        for field in expected_fields:
            self.assertIn(field, entry)

        self.assertEqual(entry["UNIVERSITY"], "Test University")
        self.assertEqual(entry["SEATS"], "5")
        self.assertEqual(entry["STATE"], "AVAILABLE SEATS")

    def test_empty_calendar_raises_error(self):
        empty_html = "<html><body></body></html>"

        class EmptyResponse(FakeResponse):
            def read(self):
                return empty_html.encode("utf-8")

        with patch.object(
            calendar_fetcher,
            "urlopen",
            return_value=EmptyResponse()
        ):
            with self.assertRaises(RuntimeError):
                calendar_fetcher.fetch_calendar()


if __name__ == "__main__":
    unittest.main(verbosity=2)

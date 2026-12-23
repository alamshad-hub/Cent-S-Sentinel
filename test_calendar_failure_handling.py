import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

import database
import calendar_fetcher

class FakeResponse:
    def __init__(self, status=200, body=b""):
        self.status = status
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return self.body


def run_fetcher_failure(mocked_urlopen, expected_exception):
    with patch.object(calendar_fetcher, "urlopen", mocked_urlopen), \
         patch.object(calendar_fetcher, "reserve_fetch_slot"):
        try:
            calendar_fetcher.fetch_calendar()
        except expected_exception:
            return
        raise AssertionError(
            f"Expected {expected_exception.__name__}"
        )


with tempfile.TemporaryDirectory() as temp_dir:
    database.DATABASE = str(Path(temp_dir) / "failure_test.db")
    database.initialize_database()

    import monitor

    entry = {
        "FORMAT": "CENT@HOME",
        "UNIVERSITY": "Failure Test University",
        "REGION / FOREIGN COUNTRY": "TEST REGION",
        "CITY": "TEST CITY",
        "BOOKINGS DEADLINE": "30/11/2026",
        "SEATS": "5",
        "STATE": "AVAILABLE SEATS",
        "DATE": "05/12/2026"
    }

    print("\nTEST 1: NETWORK TIMEOUT")

    run_fetcher_failure(
        lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError()),
        TimeoutError
    )
    print("PASSED: Timeout propagated safely.")

    print("\nTEST 2: NETWORK CONNECTION ERROR")

    run_fetcher_failure(
        lambda *args, **kwargs: (_ for _ in ()).throw(
            URLError("Simulated connection failure")
        ),
        URLError
    )
    print("PASSED: Connection error propagated safely.")

    print("\nTEST 3: HTTP ERROR RESPONSE")

    run_fetcher_failure(
        lambda *args, **kwargs: FakeResponse(
            status=503,
            body=b"Service unavailable"
        ),
        RuntimeError
    )
    print("PASSED: HTTP 503 rejected.")

    print("\nTEST 4: EMPTY CALENDAR HTML")

    run_fetcher_failure(
        lambda *args, **kwargs: FakeResponse(
            body=b"<html><body></body></html>"
        ),
        RuntimeError
    )
    print("PASSED: Empty calendar rejected.")

    print("\nTEST 5: DATABASE SAFETY AFTER FAILED CHECK")

    with patch.object(monitor, "fetch_calendar", return_value=[entry]):
        monitor.check_calendar()

    with database.get_connection() as conn:
        before = (
            conn.execute("SELECT COUNT(*) FROM calendar_entries").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM event_history").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM notification_deliveries").fetchone()[0]
        )

    with patch.object(
        monitor,
        "fetch_calendar",
        side_effect=TimeoutError("Simulated timeout")
    ):
        try:
            monitor.check_calendar()
        except TimeoutError:
            pass
        else:
            raise AssertionError("Expected calendar timeout")

    with database.get_connection() as conn:
        after = (
            conn.execute("SELECT COUNT(*) FROM calendar_entries").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM event_history").fetchone()[0],
            conn.execute("SELECT COUNT(*) FROM notification_deliveries").fetchone()[0]
        )

    assert before == after, (before, after)

    print("PASSED: Failed check did not change database records.")
    print("Before:", before)
    print("After: ", after)

    print("\nALL CALENDAR FAILURE-HANDLING TESTS PASSED.")
    print("Temporary database will now be discarded.")

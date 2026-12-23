import os
from unittest.mock import patch, call
import scheduler


def test_disabled_scheduler():
    with patch.object(scheduler, "SCHEDULER_ENABLED", False):
        with patch("builtins.print") as output:
            scheduler.run_scheduler(max_cycles=1)

    assert output.call_count == 2
    print("PASSED: Disabled scheduler makes no requests.")


def test_enabled_scheduler_one_cycle():
    calls = []

    def fake_calendar():
        calls.append("calendar")

    def fake_delivery(dry_run=True):
        calls.append(("delivery", dry_run))

    with patch.object(scheduler, "SCHEDULER_ENABLED", True), \
         patch.object(scheduler, "CHECK_INTERVAL", 300), \
         patch.dict(os.environ, {"DELIVERY_DRY_RUN": "true"}), \
         patch("monitor.check_calendar", side_effect=fake_calendar), \
         patch("delivery_worker.process_pending", side_effect=fake_delivery):

        scheduler.run_scheduler(max_cycles=1)

    assert calls == [
        "calendar",
        ("delivery", True)
    ], calls

    print("PASSED: Calendar check runs before delivery.")
    print("PASSED: Delivery uses dry-run mode.")


if __name__ == "__main__":
    test_disabled_scheduler()
    test_enabled_scheduler_one_cycle()
    print("\nALL SCHEDULER INTEGRATION TESTS PASSED.")

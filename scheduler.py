import os
import time
from dotenv import load_dotenv

load_dotenv(".env")

SCHEDULER_ENABLED = (
    os.getenv("SCHEDULER_ENABLED", "false").lower() == "true"
)

CHECK_INTERVAL = int(
    os.getenv("CHECK_INTERVAL_SECONDS", "3600")
)


def run_scheduler(max_cycles=None):
    if not SCHEDULER_ENABLED:
        print("CEnT-S Sentinel Scheduler is DISABLED.")
        print("No automatic calendar requests will be made.")
        return

    if CHECK_INTERVAL < 300:
        raise ValueError("Minimum interval is 300 seconds.")

    from monitor import check_calendar
    from delivery_worker import process_pending

    delivery_dry_run = (
        os.getenv("DELIVERY_DRY_RUN", "true").lower() != "false"
    )

    print("CEnT-S Sentinel Scheduler started.")
    print("Check interval:", CHECK_INTERVAL, "seconds")
    print("Delivery dry-run:", delivery_dry_run)

    cycles = 0

    while max_cycles is None or cycles < max_cycles:
        try:
            check_calendar()
        except Exception as error:
            print("Monitoring error:", error)

        try:
            process_pending(dry_run=delivery_dry_run)
        except Exception as error:
            print("Delivery processing error:", error)

        cycles += 1

        if max_cycles is None or cycles < max_cycles:
            time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    run_scheduler()

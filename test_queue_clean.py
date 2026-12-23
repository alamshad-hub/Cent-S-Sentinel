import database

database.DATABASE = "data/queue_pipeline_clean_test.db"

import monitor

database.initialize_database()

with database.get_connection() as conn:
    conn.execute(
        """
        INSERT OR IGNORE INTO subscribers (email, verified, active)
        VALUES (?, 1, 1)
        """,
        ("queue-test@example.com",)
    )

simulated_entry = {
    "FORMAT": "CENT@HOME",
    "UNIVERSITY": "Queue Test University",
    "REGION / FOREIGN COUNTRY": "TEST REGION",
    "CITY": "TEST CITY",
    "BOOKINGS DEADLINE": "30/11/2026",
    "SEATS": "5",
    "STATE": "AVAILABLE SEATS",
    "DATE": "05/12/2026"
}

monitor.fetch_calendar = lambda: [simulated_entry]

print("Running isolated notification queue test...")
monitor.check_calendar()

with database.get_connection() as conn:
    rows = conn.execute(
        """
        SELECT event_id, channel, recipient, status
        FROM notification_deliveries
        """
    ).fetchall()

    print("Delivery records:", rows)
    print("Total delivery records:", len(rows))

print("\nRunning the same simulated entry a second time...")
monitor.check_calendar()

with database.get_connection() as conn:
    event_count = conn.execute(
        "SELECT COUNT(*) FROM event_history"
    ).fetchone()[0]

    delivery_count = conn.execute(
        "SELECT COUNT(*) FROM notification_deliveries"
    ).fetchone()[0]

print("Total event history records:", event_count)
print("Total delivery records:", delivery_count)

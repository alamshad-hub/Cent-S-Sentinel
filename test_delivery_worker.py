import database

# Isolate every database operation from the live database.
database.DATABASE = "data/delivery_worker_test.db"

database.initialize_database()

with database.get_connection() as conn:
    conn.execute("DELETE FROM notification_deliveries")
    conn.execute("DELETE FROM event_history")
    conn.execute("DELETE FROM calendar_entries")

    conn.execute("""
        INSERT INTO calendar_entries (
            entry_key, format, university, region, city,
            booking_deadline, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "delivery-test-001",
        "CENT@HOME",
        "Delivery Test University",
        "TEST REGION",
        "TEST CITY",
        "30/11/2026",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    cursor = conn.execute("""
        INSERT INTO event_history (
            entry_key, event_type, university, format,
            city, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "delivery-test-001",
        "NEW_ENTRY",
        "Delivery Test University",
        "CENT@HOME",
        "TEST CITY",
        "5",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    event_id = cursor.lastrowid

    conn.execute("""
        INSERT INTO notification_deliveries (
            event_id, channel, recipient, status, attempts
        ) VALUES (?, ?, ?, 'PENDING', 0)
    """, (
        event_id,
        "EMAIL",
        "delivery-test@example.com"
    ))

# Import only after selecting the isolated database.
from delivery_worker import process_pending

print("RUNNING ISOLATED DRY-RUN TEST...")
process_pending(dry_run=True, limit=10)

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, sent_at
        FROM notification_deliveries
        WHERE event_id = ?
    """, (event_id,)).fetchone()

assert row == ("PENDING", 0, None), row

print("\nFINAL DELIVERY STATUS:", row[0])
print("FINAL ATTEMPTS:", row[1])
print("SENT AT:", row[2])
print("DELIVERY WORKER DRY-RUN TEST: PASSED")

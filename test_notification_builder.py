import database

# Use an isolated test database.
database.DATABASE = "data/notification_builder_test.db"

from notification_builder import build_notification

database.initialize_database()

with database.get_connection() as conn:
    conn.execute("DELETE FROM event_history")
    conn.execute("DELETE FROM calendar_entries")

    conn.execute("""
        INSERT INTO calendar_entries (
            entry_key, format, university, region, city,
            booking_deadline, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "builder-test-001",
        "CENT@HOME",
        "Builder Test University",
        "TEST REGION",
        "TEST CITY",
        "30/11/2026",
        "---",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    cursor = conn.execute("""
        INSERT INTO event_history (
            entry_key, event_type, university, format,
            city, seats, state, exam_date
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        "builder-test-001",
        "NEW_ENTRY",
        "Builder Test University",
        "CENT@HOME",
        "TEST CITY",
        "---",
        "AVAILABLE SEATS",
        "05/12/2026"
    ))

    event_id = cursor.lastrowid

notification = build_notification(event_id)

assert notification["event_type"] == "NEW_ENTRY"
assert "New CEnT-S Calendar Entry" in notification["subject"]
assert "Builder Test University" in notification["body"]
assert "05/12/2026" in notification["body"]
assert "30/11/2026" in notification["body"]
assert "Available seats:  Unknown" in notification["body"]

print("NOTIFICATION SUBJECT:")
print(notification["subject"])

print("\nNOTIFICATION BODY:")
print(notification["body"])

print("\nNOTIFICATION BUILDER TEST: ALL CHECKS PASSED")
print("Isolated database used: data/notification_builder_test.db")

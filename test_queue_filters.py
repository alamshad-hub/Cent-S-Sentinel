import database

database.DATABASE = "data/queue_filter_test.db"

import monitor

database.initialize_database()
with database.get_connection() as conn:
    conn.execute("DELETE FROM notification_deliveries")
    conn.execute("DELETE FROM event_history")
    conn.execute("DELETE FROM calendar_entries")
    conn.execute("DELETE FROM subscribers")
with database.get_connection() as conn:
    conn.executemany(
        """
        INSERT INTO subscribers (email, verified, active)
        VALUES (?, ?, ?)
        """,
        [
            ("verified-active@example.com", 1, 1),
            ("unverified-active@example.com", 0, 1),
            ("verified-inactive@example.com", 1, 0)
        ]
    )

simulated_entry = {
    "FORMAT": "CENT@HOME",
    "UNIVERSITY": "Filter Test University",
    "REGION / FOREIGN COUNTRY": "TEST",
    "CITY": "TEST CITY",
    "BOOKINGS DEADLINE": "30/11/2026",
    "SEATS": "5",
    "STATE": "AVAILABLE SEATS",
    "DATE": "06/12/2026"
}

monitor.fetch_calendar = lambda: [simulated_entry]

monitor.check_calendar()

with database.get_connection() as conn:
    rows = conn.execute(
        "SELECT recipient FROM notification_deliveries"
    ).fetchall()

    print("Eligible recipients:", rows)
    print("Total queued:", len(rows))

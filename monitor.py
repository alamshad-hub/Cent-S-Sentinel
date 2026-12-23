from dotenv import load_dotenv
load_dotenv(".env")
from calendar_fetcher import fetch_calendar
from database import initialize_database, get_connection
from detector import detect_event
import hashlib
import json
import os


def make_entry_key(entry):
    identity = [
        entry.get("FORMAT", ""),
        entry.get("UNIVERSITY", ""),
        entry.get("CITY", ""),
        entry.get("DATE", "")
    ]
    raw = json.dumps(identity, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def check_calendar():
    initialize_database()
    entries = [
        entry for entry in fetch_calendar()
        if entry.get("FORMAT", "").strip().upper() == "CENT@HOME"
    ]

    new_entries = []
    availability_changes = []
    seat_increases = []

    telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")
    telegram_enabled = (
        os.getenv("TELEGRAM_ADMIN_ALERTS_ENABLED", "false").lower() == "true"
    )

    with get_connection() as conn:
        for entry in entries:
            key = make_entry_key(entry)

            previous = conn.execute(
                """
                SELECT state, seats
                FROM calendar_entries
                WHERE entry_key = ?
                """,
                (key,)
            ).fetchone()

            state = entry.get("STATE", "")
            seats = entry.get("SEATS", "---")

            if previous is None:
                event = detect_event(None, entry)
                if event == "NEW_ENTRY":
                    new_entries.append(entry)
            else:
                old_state, old_seats = previous
                previous_entry = {
                    "STATE": old_state or "",
                    "SEATS": old_seats or "---"
                }
                event = detect_event(previous_entry, entry)

                if event == "BECAME_AVAILABLE":
                    availability_changes.append(entry)
                elif event == "SEATS_INCREASED":
                    seat_increases.append(entry)

            if event is not None:
                cursor = conn.execute(
                    """
                    INSERT INTO event_history
                    (entry_key, event_type, university, format,
                     city, seats, state, exam_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        key,
                        event,
                        entry.get("UNIVERSITY"),
                        entry.get("FORMAT"),
                        entry.get("CITY"),
                        seats,
                        state,
                        entry.get("DATE")
                    )
                )
                event_id = cursor.lastrowid

                subscribers = conn.execute(
                    """
                    SELECT email FROM subscribers
                    WHERE verified = 1 AND active = 1
                    """
                ).fetchall()

                for (email,) in subscribers:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO notification_deliveries
                        (event_id, channel, recipient)
                        VALUES (?, 'EMAIL', ?)
                        """,
                        (event_id, email)
                    )


                # Queue notifications for all active Telegram subscribers.
                telegram_subscribers = conn.execute(
                    """
                    SELECT chat_id
                    FROM telegram_subscribers
                    WHERE active = 1
                    """
                ).fetchall()

                for (subscriber_chat_id,) in telegram_subscribers:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO notification_deliveries
                        (event_id, channel, recipient)
                        VALUES (?, 'TELEGRAM', ?)
                        """,
                        (event_id, subscriber_chat_id)
                    )

                # Preserve separate admin Telegram alerts.
                if telegram_enabled and telegram_chat_id:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO notification_deliveries
                        (event_id, channel, recipient)
                        VALUES (?, 'TELEGRAM', ?)
                        """,
                        (event_id, telegram_chat_id)
                    )


            if previous is None:
                conn.execute(
                    """
                    INSERT INTO calendar_entries
                    (entry_key, format, university, region, city,
                     booking_deadline, seats, state, exam_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        key,
                        entry.get("FORMAT"),
                        entry.get("UNIVERSITY"),
                        entry.get("REGION / FOREIGN COUNTRY"),
                        entry.get("CITY"),
                        entry.get("BOOKINGS DEADLINE"),
                        seats,
                        state,
                        entry.get("DATE")
                    )
                )
            else:
                conn.execute(
                    """
                    UPDATE calendar_entries
                    SET format=?, university=?, region=?, city=?,
                        booking_deadline=?, seats=?, state=?,
                        exam_date=?, last_seen=CURRENT_TIMESTAMP,
                        updated_at=CURRENT_TIMESTAMP
                    WHERE entry_key=?
                    """,
                    (
                        entry.get("FORMAT"),
                        entry.get("UNIVERSITY"),
                        entry.get("REGION / FOREIGN COUNTRY"),
                        entry.get("CITY"),
                        entry.get("BOOKINGS DEADLINE"),
                        seats,
                        state,
                        entry.get("DATE"),
                        key
                    )
                )

        conn.commit()

    print("Calendar monitoring completed.")
    print("Entries fetched:", len(entries))
    print("New entries:", len(new_entries))
    print("Newly available:", len(availability_changes))
    print("Seat increases:", len(seat_increases))

    return {
        "new_entries": new_entries,
        "availability_changes": availability_changes,
        "seat_increases": seat_increases
    }


if __name__ == "__main__":
    print("Direct monitoring is disabled.")
    print("Use scheduler.py to control calendar monitoring.")

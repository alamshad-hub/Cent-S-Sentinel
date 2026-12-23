from database import get_connection


EVENT_MESSAGES = {
    "NEW_ENTRY": "A new CEnT-S calendar entry has been published.",
    "BECAME_AVAILABLE": "A previously unavailable CEnT-S slot is now available.",
    "SEATS_INCREASED": "The available seats for a CEnT-S slot have increased."
}


def build_notification(event_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                e.event_type,
                e.format,
                e.university,
                c.region,
                e.city,
                c.booking_deadline,
                e.seats,
                e.state,
                e.exam_date
            FROM event_history AS e
            JOIN calendar_entries AS c
                ON e.entry_key = c.entry_key
            WHERE e.id = ?
            """,
            (event_id,)
        ).fetchone()

    if row is None:
        raise ValueError(f"Event {event_id} was not found")

    (
        event_type,
        exam_format,
        university,
        region,
        city,
        booking_deadline,
        seats,
        state,
        exam_date
    ) = row

    if event_type not in EVENT_MESSAGES:
        raise ValueError(f"Unsupported event type: {event_type}")

    def display(value):
        if value is None or not str(value).strip():
            return "Not provided"
        return str(value).strip()

    if not seats or str(seats).strip() == "---":
        seat_display = "Unknown"
    else:
        seat_display = str(seats).strip()

    subject_labels = {
        "NEW_ENTRY": "New CEnT-S Calendar Entry",
        "BECAME_AVAILABLE": "CEnT-S Slot Now Available",
        "SEATS_INCREASED": "CEnT-S Seats Increased"
    }

    subject = f"[CEnT-S Sentinel] {subject_labels[event_type]}"

    body = f"""
CEnT-S SENTINEL
Availability Notification
========================================

{EVENT_MESSAGES[event_type]}

EXAM DETAILS
----------------------------------------
University:       {display(university)}
Exam format:      {display(exam_format)}
Region/Country:   {display(region)}
City:             {display(city)}
Exam date:        {display(exam_date)}
Booking deadline: {display(booking_deadline)}
Available seats:  {seat_display}
Current state:    {display(state)}

========================================
This is an automated calendar notification.
Please visit the official CISIA website to
check the latest details and complete booking.

CEnT-S Sentinel
Independent student alert project
"""

    return {
        "subject": subject,
        "body": body.strip(),
        "event_type": event_type
    }

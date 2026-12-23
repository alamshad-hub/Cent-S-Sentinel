def detect_event(previous, current):
    if previous is None:
        return "NEW_ENTRY"

    old_state = previous.get("STATE", "").strip().upper()
    new_state = current.get("STATE", "").strip().upper()

    old_seats = previous.get("SEATS", "---").strip()
    new_seats = current.get("SEATS", "---").strip()

    if new_state == "AVAILABLE SEATS" and old_state != "AVAILABLE SEATS":
        return "BECAME_AVAILABLE"

    if old_seats.isdigit() and new_seats.isdigit():
        if int(new_seats) > int(old_seats):
            return "SEATS_INCREASED"

    return None

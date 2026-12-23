import database

database.DATABASE = "data/delivery_status_test.db"
database.initialize_database()

from delivery_status import (
    claim_delivery,
    mark_sent,
    mark_failed,
    retry_failed,
    recover_stale_deliveries
)

with database.get_connection() as conn:
    conn.execute("DELETE FROM notification_deliveries")

    def add_delivery(event_id):
        cursor = conn.execute("""
            INSERT INTO notification_deliveries (
                event_id, channel, recipient, status, attempts
            ) VALUES (?, 'EMAIL', ?, 'PENDING', 0)
        """, (event_id, f"test{event_id}@example.com"))
        return cursor.lastrowid

    sent_id = add_delivery(101)
    failed_id = add_delivery(102)
    stale_id = add_delivery(103)
    exhausted_id = add_delivery(104)

print("TEST 1: Claim pending delivery")
assert claim_delivery(sent_id) is True
assert claim_delivery(sent_id) is False
print("PASSED")

print("\nTEST 2: Mark successful delivery")
assert mark_sent(sent_id) is True

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, sent_at
        FROM notification_deliveries WHERE id = ?
    """, (sent_id,)).fetchone()

assert row[0] == "SENT" and row[1] == 1 and row[2] is not None
print("PASSED:", row)

print("\nTEST 3: Failure and retry")
assert claim_delivery(failed_id) is True
assert mark_failed(failed_id, "Simulated test failure") is True
assert retry_failed(failed_id) is True

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, last_error
        FROM notification_deliveries WHERE id = ?
    """, (failed_id,)).fetchone()

assert row == ("PENDING", 1, None)
print("PASSED:", row)

print("\nTEST 4: Maximum attempts protection")
with database.get_connection() as conn:
    conn.execute("""
        UPDATE notification_deliveries
        SET status = 'FAILED', attempts = 3
        WHERE id = ?
    """, (exhausted_id,))

assert retry_failed(exhausted_id) is False
print("PASSED")

print("\nTEST 5: Stale recovery below retry limit")
with database.get_connection() as conn:
    conn.execute("""
        UPDATE notification_deliveries
        SET status = 'PROCESSING',
            attempts = 0,
            updated_at = datetime('now', '-30 minutes')
        WHERE id = ?
    """, (stale_id,))

recovered = recover_stale_deliveries(15)
assert recovered == 1

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, last_error
        FROM notification_deliveries WHERE id = ?
    """, (stale_id,)).fetchone()

assert row == (
    "PENDING",
    1,
    "Recovered stale PROCESSING delivery"
)
print("PASSED:", row)

print("\nTEST 6: Stale recovery at retry limit")
with database.get_connection() as conn:
    conn.execute("""
        UPDATE notification_deliveries
        SET status = 'PROCESSING',
            attempts = 2,
            updated_at = datetime('now', '-30 minutes')
        WHERE id = ?
    """, (exhausted_id,))

recovered = recover_stale_deliveries(15)
assert recovered == 1

with database.get_connection() as conn:
    row = conn.execute("""
        SELECT status, attempts, last_error
        FROM notification_deliveries WHERE id = ?
    """, (exhausted_id,)).fetchone()

assert row == (
    "FAILED",
    3,
    "Maximum attempts reached after stale recovery"
)
print("PASSED:", row)

print("\nALL SIX ISOLATED DELIVERY STATUS TESTS PASSED")

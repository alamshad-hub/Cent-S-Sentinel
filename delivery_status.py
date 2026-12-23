from database import get_connection

MAX_ATTEMPTS = 3


def claim_delivery(delivery_id):
    conn = get_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = 'PROCESSING',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status = 'PENDING'
              AND attempts < ?
            """,
            (delivery_id, MAX_ATTEMPTS)
        )

        claimed = cursor.rowcount == 1
        conn.commit()
        return claimed

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def mark_sent(delivery_id):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = 'SENT',
                attempts = attempts + 1,
                sent_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP,
                last_error = NULL
            WHERE id = ?
              AND status = 'PROCESSING'
            """,
            (delivery_id,)
        )
        return cursor.rowcount == 1


def mark_failed(delivery_id, error):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = 'FAILED',
                attempts = attempts + 1,
                last_error = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status = 'PROCESSING'
            """,
            (str(error)[:500], delivery_id)
        )
        return cursor.rowcount == 1



def mark_cancelled(delivery_id, reason):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = 'CANCELLED',
                last_error = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status = 'PROCESSING'
            """,
            (str(reason)[:500], delivery_id)
        )
        return cursor.rowcount == 1


def retry_failed(delivery_id):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = 'PENDING',
                last_error = NULL,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
              AND status = 'FAILED'
              AND attempts < ?
            """,
            (delivery_id, MAX_ATTEMPTS)
        )
        return cursor.rowcount == 1


def recover_stale_deliveries(timeout_minutes=15):
    if timeout_minutes < 1:
        raise ValueError("Timeout must be at least 1 minute.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE notification_deliveries
            SET status = CASE
                    WHEN attempts + 1 >= ? THEN 'FAILED'
                    ELSE 'PENDING'
                END,
                attempts = attempts + 1,
                last_error = CASE
                    WHEN attempts + 1 >= ?
                    THEN 'Maximum attempts reached after stale recovery'
                    ELSE 'Recovered stale PROCESSING delivery'
                END,
                updated_at = CURRENT_TIMESTAMP
            WHERE status = 'PROCESSING'
              AND updated_at <= datetime(
                  'now',
                  '-' || ? || ' minutes'
              )
            """,
            (MAX_ATTEMPTS, MAX_ATTEMPTS, timeout_minutes)
        )
        return cursor.rowcount

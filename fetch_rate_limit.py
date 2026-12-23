import time
import database


MIN_FETCH_INTERVAL = 300


def reserve_fetch_slot():
    now = time.time()
    conn = database.get_connection()

    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS calendar_fetch_control (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    last_attempt REAL NOT NULL
                )
            """)

            row = conn.execute(
                "SELECT last_attempt FROM calendar_fetch_control WHERE id = 1"
            ).fetchone()

            if row is not None:
                elapsed = now - row[0]

                if elapsed < MIN_FETCH_INTERVAL:
                    remaining = int(MIN_FETCH_INTERVAL - elapsed) + 1
                    raise RuntimeError(
                        f"Calendar fetch rate limit: try again in "
                        f"{remaining} seconds."
                    )

            conn.execute("""
                INSERT INTO calendar_fetch_control (id, last_attempt)
                VALUES (1, ?)
                ON CONFLICT(id) DO UPDATE SET last_attempt = excluded.last_attempt
            """, (now,))

    finally:
        conn.close()

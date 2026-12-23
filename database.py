import sqlite3

DATABASE = "data/sentinel.db"


def get_connection():
    return sqlite3.connect(DATABASE)


def initialize_database():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS subscribers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                verified INTEGER DEFAULT 0,
                active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Safely migrate existing and newly created databases.
        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(subscribers)"
            ).fetchall()
        }

        if "verification_token" not in columns:
            conn.execute(
                "ALTER TABLE subscribers ADD COLUMN verification_token TEXT"
            )

        if "verification_expires" not in columns:
            conn.execute(
                "ALTER TABLE subscribers ADD COLUMN verification_expires TEXT"
            )

        if "unsubscribe_token" not in columns:
            conn.execute(
                "ALTER TABLE subscribers ADD COLUMN unsubscribe_token TEXT"
            )

        if "unsubscribe_version" not in columns:
            conn.execute(
                "ALTER TABLE subscribers ADD COLUMN unsubscribe_version INTEGER NOT NULL DEFAULT 0"
            )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS calendar_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_key TEXT NOT NULL UNIQUE,
                format TEXT,
                university TEXT,
                region TEXT,
                city TEXT,
                booking_deadline TEXT,
                seats TEXT,
                state TEXT,
                exam_date TEXT,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS event_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_key TEXT NOT NULL,
                event_type TEXT NOT NULL,
                university TEXT,
                format TEXT,
                city TEXT,
                seats TEXT,
                state TEXT,
                exam_date TEXT,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notification_status TEXT DEFAULT 'PENDING'
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS notification_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id INTEGER NOT NULL,
                channel TEXT NOT NULL,
                recipient TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                sent_at TIMESTAMP,
                UNIQUE(event_id, channel, recipient)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_username TEXT NOT NULL,
                action TEXT NOT NULL,
                subscriber_id INTEGER,
                subscriber_email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_login_attempts (
                ip_address TEXT PRIMARY KEY,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                window_started_at TEXT NOT NULL,
                locked_until TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS telegram_subscribers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL UNIQUE,
                active INTEGER NOT NULL DEFAULT 1,
                consent_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


if __name__ == "__main__":
    initialize_database()
    print("All databases initialized successfully!")

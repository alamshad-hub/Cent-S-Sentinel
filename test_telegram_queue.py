import os
import tempfile

from database import get_connection
from delivery_worker import process_pending

test_db = "data/telegram_test.db"

os.environ["TELEGRAM_DRY_RUN"] = "true"
os.environ["TELEGRAM_SEND_ENABLED"] = "false"

import database
database.DATABASE = test_db

with database.get_connection() as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notification_deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER,
            channel TEXT,
            recipient TEXT,
            status TEXT DEFAULT 'PENDING',
            attempts INTEGER DEFAULT 0,
            last_error TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            sent_at TEXT,
            UNIQUE(event_id, channel, recipient)
        )
    """)
    conn.execute("""
        INSERT OR IGNORE INTO notification_deliveries
        (id, event_id, channel, recipient, status)
        VALUES (999, 1, 'TELEGRAM', 'TEST_CHAT', 'PENDING')
    """)
    conn.commit()

print("Isolated Telegram test database prepared.")

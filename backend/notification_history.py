import sqlite3
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DB_FOLDER = ROOT / "local_data"
DB_PATH = DB_FOLDER / "notification_history.db"


def get_connection():

    DB_FOLDER.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH, timeout=10)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS notification_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            park TEXT NOT NULL,
            attraction TEXT NOT NULL,
            notification_type TEXT NOT NULL,
            wait_time INTEGER,
            notified_at TEXT NOT NULL
        )
    """)
    
    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(notification_history)"
        )
    }

    if "read_at" not in columns:
        connection.execute("""
            ALTER TABLE notification_history
            ADD COLUMN read_at TEXT
        """)


    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_notification_lookup
        ON notification_history (
            user_id,
            park,
            attraction,
            notified_at
        )
    """)

    connection.commit()

    return connection


def save_notification(
    user_id,
    park,
    attraction,
    notification_type,
    wait_time,
    notified_at=None
):

    if notified_at is None:
        notified_at = datetime.now(
            timezone.utc
        )

    if isinstance(notified_at, datetime):
        notified_at = notified_at.astimezone(
            timezone.utc
        ).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO notification_history (
                user_id,
                park,
                attraction,
                notification_type,
                wait_time,
                notified_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            park,
            attraction,
            notification_type,
            wait_time,
            notified_at
        ))

        connection.commit()


def get_last_notification(
    user_id,
    park,
    attraction
):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                notification_type,
                wait_time,
                notified_at
            FROM notification_history
            WHERE user_id = ?
              AND park = ?
              AND attraction = ?
            ORDER BY notified_at DESC, id DESC
            LIMIT 1
        """, (
            user_id,
            park,
            attraction
        )).fetchone()

    if row is None:
        return None

    return {
        "notification_type": row[0],
        "wait_time": row[1],
        "notified_at": row[2]
    }

def get_notifications(user_id, unread_only=False, limit=50):
    limit = max(1, min(int(limit), 100))

    query = """
        SELECT
            id,
            park,
            attraction,
            notification_type,
            wait_time,
            notified_at,
            read_at
        FROM notification_history
        WHERE user_id = ?
    """

    parameters = [user_id]

    if unread_only:
        query += " AND read_at IS NULL"

    query += """
        ORDER BY notified_at DESC, id DESC
        LIMIT ?
    """

    parameters.append(limit)

    with get_connection() as connection:
        rows = connection.execute(
            query,
            parameters
        ).fetchall()

    return [
        {
            "id": row[0],
            "park": row[1],
            "name": row[2],
            "type": row[3],
            "wait_time": row[4],
            "created_at": row[5],
            "read_at": row[6],
            "is_read": row[6] is not None
        }
        for row in rows
    ]


def mark_notification_read(user_id, notification_id):
    read_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE notification_history
            SET read_at = ?
            WHERE id = ?
              AND user_id = ?
              AND read_at IS NULL
        """, (
            read_at,
            notification_id,
            user_id
        ))

        connection.commit()

        if cursor.rowcount == 0:
            row = connection.execute("""
                SELECT id
                FROM notification_history
                WHERE id = ?
                  AND user_id = ?
            """, (
                notification_id,
                user_id
            )).fetchone()

            return row is not None

    return True
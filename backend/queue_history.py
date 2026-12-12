import sqlite3
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DB_FOLDER = ROOT / "local_data"
DB_PATH = DB_FOLDER / "queue_history.db"


def get_connection():
    DB_FOLDER.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH, timeout=10)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS queue_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            park TEXT NOT NULL,
            attraction TEXT NOT NULL,
            wait_time INTEGER,
            is_open INTEGER NOT NULL,
            observed_at TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_queue_history_lookup
        ON queue_history (park, attraction, observed_at)
    """)

    connection.commit()

    return connection


def save_wait(
    park,
    attraction,
    wait_time,
    is_open,
    observed_at=None
):
    if observed_at is None:
        observed_at = datetime.now(
            timezone.utc
        ).isoformat()

    if wait_time is not None:
        wait_time = int(wait_time)

        if wait_time < 0:
            raise ValueError(
                "Wait time cannot be negative."
            )

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO queue_history
            (park, attraction, wait_time, is_open, observed_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                park,
                attraction,
                wait_time,
                int(is_open),
                observed_at
            )
        )

        connection.commit()


def get_previous_wait(
    park,
    attraction
):
    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT wait_time, observed_at
            FROM queue_history
            WHERE park = ?
              AND attraction = ?
              AND is_open = 1
              AND wait_time IS NOT NULL
            ORDER BY observed_at DESC, id DESC
            LIMIT 1
            """,
            (park, attraction)
        ).fetchone()

    if row is None:
        return None

    return {
        "wait_time": row[0],
        "observed_at": row[1]
    }


def get_recent_history(
    park,
    attraction,
    limit=10
):
    limit = max(1, min(int(limit), 100))

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT wait_time, is_open, observed_at
            FROM queue_history
            WHERE park = ?
              AND attraction = ?
            ORDER BY observed_at DESC, id DESC
            LIMIT ?
            """,
            (park, attraction, limit)
        ).fetchall()

    return [
        {
            "wait_time": row[0],
            "is_open": bool(row[1]),
            "observed_at": row[2]
        }
        for row in rows
    ]
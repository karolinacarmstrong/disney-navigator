import sqlite3
import math
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FOLDER = ROOT / "local_data"
DB_PATH = DB_FOLDER / "queue_history.db"


def normalize_timestamp(value):
    """Convert a timestamp to UTC ISO format."""

    if value is None:
        return None

    try:
        timestamp = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=timezone.utc
            )

        return timestamp.astimezone(
            timezone.utc
        ).isoformat()

    except (ValueError, TypeError):
        return None


def get_connection():

    DB_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS queue_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            park TEXT NOT NULL,
            attraction TEXT NOT NULL,
            wait_time INTEGER,
            is_open INTEGER NOT NULL,
            observed_at TEXT NOT NULL,
            source_updated_at TEXT
        )
    """)

    # Migration for databases created by the previous version.
    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(queue_history)"
        )
    }

    if "source_updated_at" not in columns:
        connection.execute("""
            ALTER TABLE queue_history
            ADD COLUMN source_updated_at TEXT
        """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_queue_history_lookup
        ON queue_history (
            park,
            attraction,
            observed_at
        )
    """)

    connection.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        idx_queue_source_update
        ON queue_history (
            park,
            attraction,
            source_updated_at
        )
        WHERE source_updated_at IS NOT NULL
    """)

    connection.commit()

    return connection


def get_previous_wait(park, attraction):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                wait_time,
                observed_at,
                source_updated_at
            FROM queue_history
            WHERE park = ?
              AND attraction = ?
              AND is_open = 1
              AND wait_time IS NOT NULL
              AND source_updated_at IS NOT NULL
            ORDER BY source_updated_at DESC, id DESC
            LIMIT 1
        """, (park, attraction)).fetchone()

    if row is None:
        return None

    return {
        "wait_time": row[0],
        "observed_at": row[1],
        "source_updated_at": row[2]
    }


def save_wait(
    park,
    attraction,
    wait_time,
    is_open,
    observed_at=None,
    source_updated_at=None
):
    """
    Save a Queue-Times observation.

    Returns True only when a new source update
    was inserted.
    """

    if observed_at is None:
        observed_at = datetime.now(
            timezone.utc
        ).isoformat()

    source_updated_at = normalize_timestamp(
        source_updated_at
    )

    if source_updated_at is None:
        return False

    if wait_time is not None:

        try:
            numeric_wait = float(wait_time)
        except (ValueError, TypeError):
            return False

        if (
            not math.isfinite(numeric_wait)
            or numeric_wait < 0
        ):
            return False

        wait_time = int(numeric_wait)

    with get_connection() as connection:

        # Reject stale or repeated source updates.
        latest = connection.execute("""
            SELECT MAX(source_updated_at)
            FROM queue_history
            WHERE park = ?
              AND attraction = ?
              AND source_updated_at IS NOT NULL
        """, (park, attraction)).fetchone()

        if (
            latest is not None
            and latest[0] is not None
            and source_updated_at <= latest[0]
        ):
            return False

        cursor = connection.execute("""
            INSERT OR IGNORE INTO queue_history
            (
                park,
                attraction,
                wait_time,
                is_open,
                observed_at,
                source_updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            park,
            attraction,
            wait_time,
            int(bool(is_open)),
            observed_at,
            source_updated_at
        ))

        connection.commit()

        return cursor.rowcount == 1


def get_recent_history(
    park,
    attraction,
    limit=10
):

    limit = max(
        1,
        min(int(limit), 100)
    )

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                wait_time,
                is_open,
                observed_at,
                source_updated_at
            FROM queue_history
            WHERE park = ?
              AND attraction = ?
            ORDER BY observed_at DESC, id DESC
            LIMIT ?
        """, (
            park,
            attraction,
            limit
        )).fetchall()

    return [
        {
            "wait_time": row[0],
            "is_open": bool(row[1]),
            "observed_at": row[2],
            "source_updated_at": row[3]
        }
        for row in rows
    ]
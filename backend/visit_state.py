import json
from activity_catalog import load_catalog, normalize, resolve_legacy_names
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_FOLDER = ROOT / "local_data"
DB_PATH = DB_FOLDER / "visit_state.db"

PARKS = {"AK", "EPCOT", "HS", "MK"}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def get_connection():
    DB_FOLDER.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH, timeout=10)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS visit_state (
            user_id TEXT PRIMARY KEY,
            park TEXT NOT NULL,
            area TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            location_updated_at TEXT,
            completed TEXT NOT NULL DEFAULT '[]',
            notifications_enabled INTEGER NOT NULL DEFAULT 1,
            active INTEGER NOT NULL DEFAULT 1,
            updated_at TEXT NOT NULL
        )
    """)

    connection.execute("""CREATE TABLE IF NOT EXISTS completed_activities (
        user_id TEXT NOT NULL, activity_id TEXT NOT NULL, park TEXT NOT NULL,
        name TEXT NOT NULL, completed_at TEXT,
        PRIMARY KEY (user_id, activity_id))""")
    connection.execute("""CREATE TABLE IF NOT EXISTS completed_migrations (
        user_id TEXT PRIMARY KEY)""")
    connection.execute("""CREATE TABLE IF NOT EXISTS unresolved_activities (
        user_id TEXT NOT NULL, name TEXT NOT NULL, PRIMARY KEY(user_id, name))""")
    connection.commit()
    return connection


def _insert_activity(connection, user_id, activity, completed_at=None):
    connection.execute("""INSERT OR IGNORE INTO completed_activities
        (user_id, activity_id, park, name, completed_at) VALUES (?, ?, ?, ?, ?)""",
        (user_id, activity["activity_id"], activity["park"], activity["name"], completed_at))


def _migrate(connection, user_id):
    row = connection.execute("SELECT completed FROM visit_state WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return False
    if connection.execute("SELECT 1 FROM completed_migrations WHERE user_id = ?", (user_id,)).fetchone():
        return True
    result = resolve_legacy_names(json.loads(row[0]))
    for activity_id in result["resolved"]:
        _insert_activity(connection, user_id, load_catalog()[activity_id])
    for item in result["unresolved"]:
        connection.execute("INSERT OR IGNORE INTO unresolved_activities VALUES (?, ?)", (user_id, item["name"]))
    connection.execute("INSERT INTO completed_migrations VALUES (?)", (user_id,))
    return True


def _progress(connection, user_id):
    rows = connection.execute("""SELECT activity_id, park, name, completed_at
        FROM completed_activities WHERE user_id = ? ORDER BY rowid""", (user_id,)).fetchall()
    items = [dict(zip(("activity_id", "park", "name", "completed_at"), row)) for row in rows]
    unresolved = [row[0] for row in connection.execute(
        "SELECT name FROM unresolved_activities WHERE user_id = ? ORDER BY rowid", (user_id,))]
    return items, unresolved


def unmark_completed(user_id, activity_id):
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if not _migrate(connection, user_id):
            raise ValueError("Visit not found")
        connection.execute("DELETE FROM completed_activities WHERE user_id = ? AND activity_id = ?",
                           (user_id, activity_id))
        connection.execute("UPDATE visit_state SET updated_at = ? WHERE user_id = ?", (utc_now(), user_id))
    return get_visit(user_id)


def reset_completed(user_id, park):
    if park not in PARKS:
        raise ValueError("Invalid park")
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if not _migrate(connection, user_id):
            raise ValueError("Visit not found")
        deleted = connection.execute(
            "DELETE FROM completed_activities WHERE user_id = ? AND park = ?",
            (user_id, park),
        )
        if deleted.rowcount:
            connection.execute("UPDATE visit_state SET updated_at = ? WHERE user_id = ?",
                               (utc_now(), user_id))
    return get_visit(user_id)


def get_visit(user_id):
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if not _migrate(connection, user_id):
            return None
        items, unresolved = _progress(connection, user_id)
        row = connection.execute("""
            SELECT
                user_id, park, area, latitude, longitude,
                location_updated_at, completed,
                notifications_enabled, active, updated_at
            FROM visit_state
            WHERE user_id = ?
        """, (user_id,)).fetchone()

    if row is None:
        return None

    return {
        "user_id": row[0],
        "park": row[1],
        "area": row[2],
        "latitude": row[3],
        "longitude": row[4],
        "location_updated_at": row[5],
        "completed": list(dict.fromkeys([item["name"] for item in items] + unresolved)),
        "completed_activities": items,
        "unresolved_activities": unresolved,
        "notifications_enabled": bool(row[7]),
        "active": bool(row[8]),
        "updated_at": row[9]
    }


def save_visit(
    user_id,
    park,
    area,
    latitude=None,
    longitude=None,
    completed=None,
    notifications_enabled=True,
    active=True
):
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id is required")

    park = park.strip().upper()

    if park not in PARKS:
        raise ValueError("Unsupported park")

    if not isinstance(area, str) or not area.strip():
        raise ValueError("area is required")

    # Validate location and canonicalize the area.
    from area_registry import normalize_area
    from gps_service import validate_coordinates

    area_id = normalize_area(park, area)

    if area_id is None:
        raise ValueError("Unknown park area")

    if (latitude is None) != (longitude is None):
        raise ValueError("Both GPS coordinates are required")

    if latitude is not None:
        validate_coordinates(latitude, longitude)

    if completed is None:
        completed = []

    if not isinstance(completed, list) or not all(
        isinstance(item, str) for item in completed
    ):
        raise ValueError("completed must be a list of names")

    now = utc_now()

    # Only a supplied GPS fix is considered a location update.
    location_updated_at = (
        now if latitude is not None else None
    )

    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        _migrate(connection, user_id.strip())
        connection.execute("""
            INSERT INTO visit_state (
                user_id, park, area, latitude, longitude,
                location_updated_at, completed,
                notifications_enabled, active, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                park = excluded.park,
                area = excluded.area,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                location_updated_at = excluded.location_updated_at,
                notifications_enabled = excluded.notifications_enabled,
                active = excluded.active,
                updated_at = excluded.updated_at
        """, (
            user_id.strip(),
            park,
            area_id,
            latitude,
            longitude,
            location_updated_at,
            json.dumps(completed),
            int(notifications_enabled),
            int(active),
            now
        ))
        _migrate(connection, user_id.strip())

    return get_visit(user_id.strip())


def mark_completed(user_id, attraction, park=None):
    if park is not None and park not in PARKS:
        raise ValueError("Invalid park")
    if not isinstance(attraction, str) or not attraction.strip():
        raise ValueError("Attraction name is required")
    with closing(get_connection()) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        if not _migrate(connection, user_id):
            raise ValueError("Visit not found")
        if park is None:
            park = connection.execute("SELECT park FROM visit_state WHERE user_id = ?", (user_id,)).fetchone()[0]
        matches = [item for item in load_catalog().values()
                   if item["park"] == park and normalize(item["name"]) == normalize(attraction)]
        if len(matches) == 1:
            _insert_activity(connection, user_id, matches[0], utc_now())
        else:
            connection.execute("INSERT OR IGNORE INTO unresolved_activities VALUES (?, ?)", (user_id, attraction))
        connection.execute("UPDATE visit_state SET updated_at = ? WHERE user_id = ?", (utc_now(), user_id))
    return get_visit(user_id)


def save_visit_location(
    user_id,
    park,
    area,
    latitude=None,
    longitude=None
):
    from area_registry import normalize_area, get_routable_areas
    from gps_service import validate_coordinates

    park = park.strip().upper()

    if park not in PARKS:
        raise ValueError("Unsupported park")

    area_id = normalize_area(park, area)

    if area_id not in get_routable_areas(park):
        raise ValueError("Unknown or non-routable park area")

    if (latitude is None) != (longitude is None):
        raise ValueError("Both GPS coordinates are required")

    if latitude is not None:
        validate_coordinates(latitude, longitude)

    now = utc_now()
    location_updated_at = (
        now if latitude is not None else None
    )

    with closing(get_connection()) as connection, connection:
        cursor = connection.execute(
            '''
            UPDATE visit_state
            SET park = ?,
                area = ?,
                latitude = ?,
                longitude = ?,
                location_updated_at = ?,
                updated_at = ?
            WHERE user_id = ?
            ''',
            (
                park,
                area_id,
                latitude,
                longitude,
                location_updated_at,
                now,
                user_id
            )
        )

        if cursor.rowcount == 0:
            raise ValueError("Visit not found")

        connection.commit()

    return get_visit(user_id)

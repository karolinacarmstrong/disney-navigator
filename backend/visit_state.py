import json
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

    connection.commit()
    return connection


def get_visit(user_id):
    with closing(get_connection()) as connection, connection:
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
        "completed": json.loads(row[6]),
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
                completed = excluded.completed,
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
        connection.commit()

    return get_visit(user_id.strip())


def mark_completed(user_id, attraction):
    visit = get_visit(user_id)

    if visit is None:
        raise ValueError("Visit not found")

    if not isinstance(attraction, str) or not attraction.strip():
        raise ValueError("Attraction name is required")

    completed = visit["completed"]

    if attraction not in completed:
        completed.append(attraction)

    # Update only progress, preserving the GPS timestamp.
    with closing(get_connection()) as connection, connection:
        connection.execute("""
            UPDATE visit_state
            SET completed = ?, updated_at = ?
            WHERE user_id = ?
        """, (
            json.dumps(completed),
            utc_now(),
            user_id
        ))
        connection.commit()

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

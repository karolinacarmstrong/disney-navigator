"""Walking estimates; OSM candidates are not verified public directions."""
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

from area_graph import get_walking_time
from area_registry import normalize_area, get_routable_areas
from pedestrian_graph import coordinate
from location_service import identify_area
from pedestrian_snapping import route_coordinates

DATA = Path(__file__).resolve().parents[1] / 'data'


@lru_cache(maxsize=4)
def load_v3_graph(park):
    if park not in {'AK', 'EPCOT', 'HS', 'MK'}:
        raise ValueError('Unknown park')
    raw = json.loads((DATA / 'pedestrian_v3' / f'{park}.json').read_text(encoding='utf-8'))
    if raw.get('schema_version') != 1 or raw.get('graph_revision') != 'v3_experimental' or raw.get('access_verified') is not False:
        raise ValueError('Unexpected graph metadata')
    return {'coordinates': {int(k): coordinate(*v) for k, v in raw['coordinates'].items()},
            'edges': {int(k): {int(n): w for n, w in v.items()} for k, v in raw['edges'].items()}}


@lru_cache(maxsize=1)
def load_entrances():
    with (DATA / 'preferred_entrances.csv').open(encoding='utf-8-sig', newline='') as f:
        return {(r['park'], r['name']): r for r in csv.DictReader(f)}



@lru_cache(maxsize=1)
def load_approximate_access():
    with (DATA / 'approximate_access.csv').open(encoding='utf-8-sig', newline='') as f:
        return {(r['park'], r['name']): r for r in csv.DictReader(f)}


# Explicit shared venues, not fuzzy matches between character names.
SHARED_DESTINATIONS = {
    ('EPCOT', 'Anna'): 'Meet Anna and Elsa at Royal Sommerhus',
    ('EPCOT', 'Elsa'): 'Meet Anna and Elsa at Royal Sommerhus',
    ('AK', 'Finding Nemo The Big Blue and Beyond'): 'Finding Nemo: The Big Blue... and Beyond!',
    ('HS', 'The Little Mermaid A Musical Adventure'): 'The Little Mermaid - A Musical Adventure',
    ('MK', 'Mickey Mouse'): 'Town Square Theater',
    ('MK', 'Ariel'): 'Meet Ariel at Her Grotto',
    ('MK', 'Mirabel'): 'Meet Mirabel at Fairytale Garden',
    ('AK', 'Mickey Mouse'): 'Adventurers Outpost',
    ('AK', 'Minnie Mouse'): 'Adventurers Outpost',
    ('EPCOT', 'Mickey Mouse'): 'Meet Mickey & Friends',
}


@lru_cache(maxsize=1)
def load_nearby_access():
    with (DATA / "nearby_access.csv").open(encoding="utf-8", newline="") as f:
        return {(r["park"], r["name"]): r for r in csv.DictReader(f)}


def resolve_destination(park, name, target_area=None):
    name = SHARED_DESTINATIONS.get((park, name), name)
    routable = get_routable_areas(park)
    candidate = load_entrances().get((park, name))
    if (candidate and candidate['area_check'] == 'inside'
            and candidate['routing_status'] == 'candidate'):
        area = normalize_area(park, candidate['area'])
        if area in routable and (target_area is None or area == target_area):
            return coordinate(float(candidate['latitude']), float(candidate['longitude'])), 'osm_candidate'
    candidate = load_approximate_access().get((park, name))
    if candidate:
        area = normalize_area(park, candidate['area'])
        point = coordinate(float(candidate['latitude']), float(candidate['longitude']))
        location = identify_area(park, *point)
        if (area in routable and (target_area is None or area == target_area)
                and location and location['area_id'] == area):
            return point, 'approximate_access'
    candidate = load_nearby_access().get((park, name))
    if candidate:
        area = normalize_area(park, candidate['area'])
        point = coordinate(float(candidate['latitude']), float(candidate['longitude']))
        location = identify_area(park, *point)
        # Explicit boundary access: the catalog area remains World Nature.
        boundary_access = (
            (park, name, area, target_area) ==
            ('EPCOT', 'Journey of Water, Inspired by Moana',
             'EPCOT_CELEBRATION', 'EPCOT_NATURE')
            or (park, name, area, target_area) ==
            ('HS', 'Vacation Fun', 'HS_COMMISSARY', 'HS_ANIMATION')
            or (park, name, area, target_area) ==
            ('MK', 'Walt Disney World Railroad', 'MK_FRONTIERLAND', 'MK_MAIN_STREET')
        )
        if area in routable and (target_area is None or area == target_area or boundary_access) and location and location['area_id'] == area:
            return point, 'nearby_access'
    return None


@lru_cache(maxsize=1)
def load_intra_area_estimates():
    estimates = {}
    try:
        with (DATA / 'intra_area_estimates.csv').open(
            encoding='utf-8-sig', newline=''
        ) as f:
            for row in csv.DictReader(f):
                try:
                    park = row['park']
                    area_id = row['area_id']
                    minutes = int(row['walking_minutes'])
                    coverage = float(row['coverage_pct'])

                    if (
                        park not in {'AK', 'EPCOT', 'HS', 'MK'}
                        or area_id not in get_routable_areas(park)
                        or minutes <= 0
                        or not math.isfinite(coverage)
                        or not 80 <= coverage <= 100
                    ):
                        continue

                    estimates[(park, area_id)] = minutes

                except (KeyError, ValueError, TypeError):
                    continue

    except OSError:
        return {}

    return estimates


def estimate_walk(park, current_area, target_area, target_name, origin=None):
    """Return minutes (rounded up), distance and provenance; no straight-line fallback."""
    start = normalize_area(park, current_area)
    end = normalize_area(park, target_area)
    routable = get_routable_areas(park)
    route_unavailable = False
    if start in routable and end in routable and origin is not None:
        try:
            resolved = resolve_destination(park, target_name, end)
            if resolved:
                destination, quality = resolved
                point = coordinate(*origin)
                result = route_coordinates(load_v3_graph(park), point, destination)
                route_unavailable = result is None
                if result is not None and math.isfinite(result['estimated_minutes']) and result['estimated_minutes'] >= 0:
                    return {'walking_minutes': max(1, math.ceil(result['estimated_minutes'])),
                            'distance_m': result['estimated_distance_m'], 'quality': quality, 'access_verified': False}
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if start == end and start in routable and not route_unavailable:
        minutes = load_intra_area_estimates().get((park, start))
        if minutes is not None:
            return {'walking_minutes': minutes,
                    'distance_m': None,
                    'quality': 'intra_area_estimate',
                    'access_verified': False}

    minutes = get_walking_time(park, current_area, target_area) if start != end and start in routable and end in routable else None
    return {'walking_minutes': minutes, 'distance_m': None,
            'quality': 'area_estimate' if minutes is not None else 'unknown', 'access_verified': False}

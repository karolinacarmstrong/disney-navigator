"""Walking estimates; OSM candidates are not verified public directions."""
import csv
import json
import math
from functools import lru_cache
from pathlib import Path

from area_graph import get_walking_time
from area_registry import normalize_area, get_routable_areas
from pedestrian_graph import coordinate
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
            candidate = load_entrances().get((park, target_name))
            if (candidate and candidate['area_check'] == 'inside'
                    and candidate['routing_status'] == 'candidate'
                    and normalize_area(park, candidate['area']) == end):
                point = coordinate(*origin)
                destination = coordinate(float(candidate['latitude']), float(candidate['longitude']))
                result = route_coordinates(load_v3_graph(park), point, destination)
                route_unavailable = result is None
                if result is not None and math.isfinite(result['estimated_minutes']) and result['estimated_minutes'] >= 0:
                    return {'walking_minutes': max(1, math.ceil(result['estimated_minutes'])),
                            'distance_m': result['estimated_distance_m'], 'quality': 'osm_candidate', 'access_verified': False}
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

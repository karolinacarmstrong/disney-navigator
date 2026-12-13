"""Experimental OSM pedestrian graph; not a verified public-access map."""
import math
from gps_service import calculate_distance_meters

ALLOWED = {'footway', 'pedestrian', 'path', 'steps'}
PERMITTED = {'yes', 'designated', 'permissive'}


def allowed(tags):
    if tags.get('highway') not in ALLOWED:
        return False
    if any(k.endswith(':conditional') for k in tags):
        return False
    if any(tags.get(k, 'no') != 'no' for k in ('area', 'indoor', 'construction')):
        return False
    if tags.get('footway') in {'queue', 'crossing_island'} or tags.get('access') == 'private':
        return False
    return (tags.get('access', 'yes') in PERMITTED
            and tags.get('foot', 'yes') in PERMITTED
            and tags.get('oneway:foot', 'no') in {'yes', 'no', '-1'}
            and tags.get('conveying', 'no') == 'no')


def coordinate(lat, lon):
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (lat, lon)):
        raise ValueError('Invalid coordinates')
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError('Invalid coordinates')
    return lat, lon


def build_graph(payload):
    if payload.get('remark') or not isinstance(payload.get('elements'), list):
        raise ValueError('Incomplete OSM response')
    coords, edges = {}, {}
    blocked = set()
    for item in payload['elements']:
        if item.get('type') == 'node':
            tags = item.get('tags', {})
            if tags.get('barrier', 'no') != 'no' or tags.get('access', 'yes') not in PERMITTED or tags.get('foot', 'yes') not in PERMITTED or any(k.endswith(':conditional') for k in tags):
                blocked.add(item['id'])
    for way in payload['elements']:
        if way.get('type') != 'way' or not allowed(way.get('tags', {})):
            continue
        ids, geometry = way.get('nodes', []), way.get('geometry', [])
        if len(ids) != len(geometry) or len(ids) < 2:
            raise ValueError('Incomplete way geometry')
        for node, point in zip(ids, geometry):
            xy = coordinate(point['lat'], point['lon'])
            if node in coords and coords[node] != xy:
                raise ValueError('Conflicting node coordinates')
            coords[node] = xy
        direction = way['tags'].get('oneway:foot', 'no')
        for a, b in zip(ids, ids[1:]):
            if a == b or a in blocked or b in blocked:
                continue
            distance = calculate_distance_meters(*coords[a], *coords[b])
            if distance <= 0:
                continue
            for u, v in ((a,b),(b,a)):
                if (direction == 'yes' and u == b) or (direction == '-1' and u == a):
                    continue
                edges.setdefault(u, {})[v] = distance
                edges.setdefault(v, {})
    return {'coordinates': {n: coords[n] for n in edges}, 'edges': edges}

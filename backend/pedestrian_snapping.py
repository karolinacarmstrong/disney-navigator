"""Experimental coordinate routing on candidate OSM segments, not verified guidance."""
import json
import math
from pathlib import Path
from functools import lru_cache
from pyproj import Transformer
from pedestrian_graph import coordinate
from pedestrian_routing import shortest_path

PROJECT = Transformer.from_crs(4326, 32617, always_xy=True)
UNPROJECT = Transformer.from_crs(32617, 4326, always_xy=True)
DATA = Path(__file__).resolve().parents[1] / 'data' / 'pedestrian'


@lru_cache(maxsize=4)
def load_graph(park):
    if park not in {'AK', 'EPCOT', 'HS', 'MK'}:
        raise ValueError('Unknown park')
    raw = json.loads((DATA / f'{park}.json').read_text(encoding='utf-8'))
    if raw.get('schema_version') != 1:
        raise ValueError('Unsupported graph schema')
    return {'coordinates': {int(k): coordinate(*v) for k, v in raw['coordinates'].items()},
            'edges': {int(k): {int(n): w for n, w in v.items()} for k, v in raw['edges'].items()}}


def snap(graph, point, max_distance_m=25):
    lat, lon = coordinate(*point)
    if not math.isfinite(max_distance_m) or max_distance_m < 0:
        raise ValueError('Invalid snap limit')
    x, y = PROJECT.transform(lon, lat)
    xy = {n: PROJECT.transform(p[1], p[0]) for n, p in graph['coordinates'].items()}
    best = None
    for a, neighbors in graph['edges'].items():
        for b in neighbors:
            if a > b and a in graph['edges'][b]:
                continue
            ax, ay = xy[a]; bx, by = xy[b]
            dx, dy = bx-ax, by-ay
            length2 = dx*dx + dy*dy
            if not length2:
                continue
            t = max(0., min(1., ((x-ax)*dx+(y-ay)*dy)/length2))
            d = math.hypot(x-ax-t*dx, y-ay-t*dy)
            if a > b:
                candidate = (d, b, a, 1-t)
            else:
                candidate = (d, a, b, t)
            if best is None or candidate < best:
                best = candidate
    return best if best is not None and best[0] <= max_distance_m else None


def route_coordinates(graph, origin, destination, max_distance_m=None, speed_m_s=1.2):
    if not math.isfinite(speed_m_s) or speed_m_s <= 0:
        raise ValueError('Invalid walking speed')
    # Default origin tolerance accommodates gaps in mapped pedestrian paths.
    # Explicit limits retain their original meaning; destination remains strict.
    start = snap(graph, origin, 50 if max_distance_m is None else max_distance_m)
    end = snap(graph, destination, 25 if max_distance_m is None else max_distance_m)
    if start is None or end is None:
        return None
    edges = {n: dict(v) for n, v in graph['edges'].items()}
    coordinates = dict(graph['coordinates'])
    virtual = min(edges, default=0)-1
    groups = {}
    ids = []
    for d, a, b, t in (start, end):
        if t == 0 or t == 1:
            ids.append(a if t == 0 else b)
        else:
            n = virtual; virtual -= 1
            edges[n] = {}
            alat, alon = coordinates[a]
            blat, blon = coordinates[b]
            ax, ay = PROJECT.transform(alon, alat)
            bx, by = PROJECT.transform(blon, blat)
            lon, lat = UNPROJECT.transform(ax + t*(bx-ax), ay + t*(by-ay))
            coordinates[n] = (lat, lon)
            groups.setdefault((a,b), []).append((t,n))
            ids.append(n)
    for (a,b), points in groups.items():
        chain = [(0.,a), *sorted(points), (1.,b)]
        for u,v,ordered in ((a,b,chain),(b,a,chain[::-1])):
            weight = edges[u].pop(v, None)
            if weight is not None:
                for (t,n),(s,m) in zip(ordered, ordered[1:]):
                    edges[n][m] = abs(s-t)*weight
    result = shortest_path({'edges': edges}, *ids)
    if result is None:
        return None
    distance = result['distance_m']
    total = distance + start[0] + end[0]
    # Only graph geometry: offsets are estimates, not verified walking links.
    path = []
    for node in result['nodes']:
        point = list(coordinates[node])
        if not path or point != path[-1]:
            path.append(point)
    return {'path_coordinates': path,
            'network_distance_m': distance, 'estimated_distance_m': total,
            'origin_offset_m': start[0], 'destination_offset_m': end[0],
            'estimated_minutes': total / speed_m_s / 60,
            'quality': 'osm_candidate', 'access_verified': False}

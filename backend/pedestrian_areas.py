"""Conservative experimental plaza links; never modifies the input graph."""
from copy import deepcopy
from itertools import combinations
from shapely.geometry import Polygon, LineString, Point
from pyproj import Transformer
from pedestrian_graph import allowed, PERMITTED
from gps_service import calculate_distance_meters

PROJECT = Transformer.from_crs(4326, 32617, always_xy=True)


def xy(p):
    return PROJECT.transform(p[1], p[0])


def add_plaza_links(graph, payload):
    result = deepcopy(graph)
    coords, edges = result['coordinates'], result['edges']
    elements = payload['elements']
    blocked = set()
    obstacles = []
    for e in elements:
        t = e.get('tags', {})
        restricted = (t.get('barrier', 'no') != 'no' or
                      t.get('access', 'yes') not in PERMITTED or
                      t.get('foot', 'yes') not in PERMITTED or
                      any(k.endswith(':conditional') for k in t))
        if e['type'] == 'node' and restricted:
            blocked.add(e['id'])
            obstacles.append(Point(xy((e['lat'], e['lon']))))
        elif e['type'] == 'way' and (restricted or 'building' in t or 'water' in t or t.get('natural') == 'water'):
            pts = [xy((p['lat'], p['lon'])) for p in e.get('geometry', [])]
            if len(pts) >= 2:
                obstacles.append(Polygon(pts) if len(pts) >= 4 and pts[0] == pts[-1] else LineString(pts))
    # Relations and unmapped obstacles are not available in this extract.
    from shapely.strtree import STRtree
    index = STRtree(obstacles)
    report = {'eligible': 0, 'linked_areas': 0, 'new_links': 0}
    for e in elements:
        t = e.get('tags', {})
        if e['type'] != 'way' or t.get('area') != 'yes' or t.get('highway') not in {'pedestrian', 'footway'}:
            continue
        if not allowed({**t, 'area': 'no'}) or t.get('oneway:foot', 'no') != 'no':
            continue
        ids, geom = e.get('nodes', []), e.get('geometry', [])
        if not e.get('geometry_complete', False) or len(ids) != len(geom) or len(ids) < 4 or ids[0] != ids[-1]:
            continue
        poly = Polygon([xy((p['lat'], p['lon'])) for p in geom])
        if not poly.is_valid or poly.area <= 0:
            continue
        report['eligible'] += 1
        portals = sorted(set(ids) & coords.keys() - blocked)
        added = 0
        for a, b in combinations(portals, 2):
            if b in edges[a] or a in edges[b]:
                continue
            line = LineString([xy(coords[a]), xy(coords[b])])
            if line.length <= 0 or not poly.covers(line):
                continue
            if len(index.query(line.buffer(0.5), predicate='intersects')):
                continue
            distance = calculate_distance_meters(*coords[a], *coords[b])
            edges[a][b] = edges[b][a] = distance
            added += 1
        report['new_links'] += added
        report['linked_areas'] += bool(added)
    return result, report

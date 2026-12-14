"""Offline diagnostic only: report missing mapped links between weak components."""
import csv
import json
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from pedestrian_graph import allowed, PERMITTED
from pedestrian_snapping import load_graph
from pedestrian_areas import add_plaza_links


def components(graph):
    adj = {n: set() for n in graph['coordinates']}
    for a, neighbors in graph['edges'].items():
        for b in neighbors:
            adj[a].add(b)
            adj[b].add(a)
    labels = {}
    for start in adj:
        if start in labels:
            continue
        labels[start] = start
        stack = [start]
        while stack:
            for b in adj[stack.pop()]:
                if b not in labels:
                    labels[b] = start
                    stack.append(b)
    return labels


def audit(graph, payload):
    labels = components(graph)
    sizes = Counter(labels.values())
    blocked = {e['id'] for e in payload['elements'] if e['type'] == 'node' and (
        e.get('tags', {}).get('barrier', 'no') != 'no' or
        any(e.get('tags', {}).get(k, 'yes') not in PERMITTED for k in ('access', 'foot')) or
        any(k.endswith(':conditional') for k in e.get('tags', {})))}
    for e in payload['elements']:
        if e['type'] != 'way':
            continue
        t = e.get('tags', {})
        if 'highway' not in t:
            continue
        ids = e.get('nodes', [])
        shared = [n for n in ids if n in labels]
        groups = set(labels[n] for n in shared)
        if len(groups) < 2:
            continue
        if not e.get('geometry_complete'):
            status = 'incomplete_geometry'
        elif set(ids) & blocked:
            status = 'blocked_node'
        elif not allowed(t):
            status = 'excluded_by_filter'
        else:
            status = 'candidate_review'
        yield {'way_id': e['id'], 'name': t.get('name', ''), 'highway': t['highway'],
               'status': status, 'components': len(groups),
               'component_sizes': ';'.join(map(str, sorted((sizes[g] for g in groups), reverse=True))),
               'shared_nodes': ';'.join(map(str, sorted(set(shared)))),
               'tags': json.dumps(t, ensure_ascii=False, sort_keys=True)}


def main():
    rows = []
    for park in ('AK', 'EPCOT', 'HS', 'MK'):
        payload = json.loads((ROOT / 'geographic_audit' / 'poi' / f'poi_{park}.json').read_text(encoding='utf-8-sig'))
        graph, _ = add_plaza_links(load_graph(park), payload)
        result = list(audit(graph, payload))
        rows.extend({'park': park, **r} for r in result)
        print(park, len(result), dict(Counter(r['status'] for r in result)), flush=True)
    out = ROOT / 'geographic_audit' / 'missing_pedestrian_links.csv'
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['park','way_id','name','highway','status','components','component_sizes','shared_nodes','tags'])
        writer.writeheader()
        writer.writerows(rows)
    print('Saved:', out)


if __name__ == '__main__':
    main()

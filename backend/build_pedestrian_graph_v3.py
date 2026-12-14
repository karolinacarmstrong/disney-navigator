"""Build experimental V3 without replacing the production graph."""
import json
import math
from pathlib import Path
from pedestrian_snapping import load_graph
from pedestrian_areas import add_plaza_links

ROOT = Path(__file__).resolve().parents[1]
PARKS = ('AK', 'EPCOT', 'HS', 'MK')


def main():
    output = ROOT / 'geographic_audit' / 'pedestrian_v3'
    graphs = {}
    for park in PARKS:
        original = load_graph(park)
        source = ROOT / 'geographic_audit' / 'poi' / f'poi_{park}.json'
        payload = json.loads(source.read_text(encoding='utf-8-sig'))
        updated, report = add_plaza_links(original, payload)
        assert updated['coordinates'] == original['coordinates']
        old, new = original['edges'], updated['edges']
        assert old.keys() == new.keys()
        for a, neighbors in old.items():
            assert all(new[a].get(b) == w for b, w in neighbors.items())
        added = 0
        for a, neighbors in new.items():
            for b, w in neighbors.items():
                if b not in old[a]:
                    assert b in new and a != b and math.isfinite(w) and w > 0
                    assert new[b].get(a) == w
                    added += 1
        assert added == 2 * report['new_links']
        graphs[park] = {'schema_version': 1, 'graph_revision': 'v3_experimental',
                        'source': 'OpenStreetMap contributors', 'quality': 'osm_candidate',
                        'access_verified': False, 'plaza_report': report, **updated}
        print(f'{park}: {len(new)} nodes, {sum(map(len,new.values()))} directed edges, {added//2} new links')
    output.mkdir(parents=True, exist_ok=True)
    for park, graph in graphs.items():
        (output / f'{park}.json').write_text(json.dumps(graph, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    (output / 'README.md').write_text('Experimental V3: V1 plus candidate plaza links. Not verified for visitor access. OpenStreetMap contributors, ODbL 1.0: https://www.openstreetmap.org/copyright\n', encoding='utf-8')
    print('Saved:', output)


if __name__ == '__main__':
    main()

"""Offline build from downloaded Overpass JSON; no network calls."""
import argparse
import json
from pathlib import Path
from pedestrian_graph import build_graph

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'geographic_audit')
    parser.add_argument('--output', type=Path, default=ROOT / 'data' / 'pedestrian')
    args = parser.parse_args()
    graphs = {}
    for park in ('AK', 'EPCOT', 'HS', 'MK'):
        payload = json.loads((args.input / f'osm_{park}.json').read_text(encoding='utf-8-sig'))
        graph = build_graph(payload)
        if not graph['edges']:
            raise ValueError(f'Empty graph: {park}')
        graphs[park] = {'schema_version': 1, 'source': 'OpenStreetMap contributors',
                        'source_timestamp': payload.get('osm3s', {}).get('timestamp_osm_base'),
                        'quality': 'osm_candidate', **graph}
    args.output.mkdir(parents=True, exist_ok=True)
    for park, graph in graphs.items():
        (args.output / f'{park}.json').write_text(json.dumps(graph, separators=(',', ':')), encoding='utf-8')
        print(f'{park}: {len(graph["edges"])} nodes, {sum(map(len, graph["edges"].values()))} directed edges')
    (args.output / 'README.md').write_text('Candidate pedestrian data from OpenStreetMap contributors. ODbL 1.0: https://www.openstreetmap.org/copyright\nNot verified for visitor access. Source snapshots: geographic_audit/osm_*.json.\n', encoding='utf-8')


if __name__ == '__main__':
    main()

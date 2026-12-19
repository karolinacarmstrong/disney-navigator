"""Audit actual navigation API for every ordered attraction pair; read-only."""
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'backend'))
from walking_service import resolve_destination
from navigation_service import navigate


def main():
    with (ROOT / 'data/attractions.csv').open(encoding='utf-8-sig') as f:
        attractions = list(csv.DictReader(line for line in f if line.strip()))
    out = ROOT / 'geographic_audit' / 'reports' / 'current_route_validation.csv'
    out.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['park', 'origin', 'destination', 'status', 'reason'])
        for park in ('MK', 'AK', 'HS', 'EPCOT'):
            names = [r['name'] for r in attractions if r['park'] == park]
            points = {n: resolve_destination(park, n) for n in names}
            for a in names:
                for b in names:
                    if a == b:
                        continue
                    if not points[a]:
                        status, reason = 'unavailable', 'origin_unresolved'
                    elif not points[b]:
                        status, reason = 'unavailable', 'destination_unresolved'
                    else:
                        result = navigate(park, points[a][0], b)
                        status, reason = result['status'], result.get('reason', '')
                    writer.writerow([park, a, b, status, reason])
                    counts[park, status, reason] += 1
            print(park, {f'{s}:{r}': v for (p,s,r),v in counts.items() if p == park}, flush=True)
    print('Total:', sum(counts.values()), 'Report:', out)

if __name__ == '__main__':
    main()

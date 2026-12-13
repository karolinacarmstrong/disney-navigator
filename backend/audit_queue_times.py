"""Read-only audit of catalog matches against Queue-Times."""
from data_loader import attractions
from queue_service import PARK_IDS, get_wait_times
from recommendation import find_wait_data


def audit_park(park, catalog, waits):
    rows = catalog[catalog['park'] == park]
    matched, missing, used = [], [], set()
    for row in rows.itertuples(index=False):
        data = find_wait_data(row.name, waits)
        if data is None:
            missing.append((row.type, row.name))
            continue
        api_name = next(name for name, value in waits.items() if value is data)
        used.add(api_name)
        matched.append((row.type, row.name, api_name, data))
    return matched, missing, sorted(set(waits) - used)


def main():
    for park in PARK_IDS:
        print(f'\n=== {park} ===')
        waits = get_wait_times(park, record_history=False)
        if not waits:
            print('No API data: audit inconclusive for this park.')
            continue
        matched, missing, unused = audit_park(park, attractions, waits)
        print(f'Catalog: {len(matched)+len(missing)} | API: {len(waits)} | Matched: {len(matched)} | Unmatched: {len(missing)}')
        print('MATCHED:')
        for kind, name, api_name, data in matched:
            print(f'  [{kind}] {name} -> {api_name} | open={data.get("open")} | wait={data.get("wait_time")} | updated={data.get("last_updated")}')
        print('CATALOG WITHOUT MATCH:')
        for kind, name in missing:
            print(f'  [{kind}] {name}')
        print('API WITHOUT CATALOG MATCH:')
        for name in unused:
            print(f'  {name}')


if __name__ == '__main__':
    main()

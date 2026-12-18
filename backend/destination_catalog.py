"""Browse attractions independently of personalized recommendations."""
from data_loader import attractions
from walking_service import estimate_walk, resolve_destination
from recommendation import calculate_score, find_wait_data
from scoring import wait_time_score
from queue_service import get_wait_times


def browse_attractions(park, area, origin=None):
    items = []
    waits = get_wait_times(park)
    for row in attractions[attractions['park'] == park].to_dict('records'):
        name = row['name']
        walk = estimate_walk(park, area, row['area'], name, origin)
        category = str(row['type']).lower()
        data = find_wait_data(name, waits) if category in ('ride', 'special') else None
        wait = data.get('wait_time') if data and category == 'ride' else None
        items.append({'score': calculate_score(row['priority'], wait_time_score(wait), walk['walking_minutes'], category),
                      'wait_time': wait, 'availability': 'closed' if data and data.get('open') is False else 'open' if data and data.get('open') is True else 'unknown',
                      'name': name, 'area': row['area'], 'type': row['type'],
                      'walking_minutes': walk['walking_minutes'],
                      'walking_quality': walk['quality'],
                      'mapped_destination': resolve_destination(park, name) is not None})
    return sorted(items, key=lambda item: (item['walking_minutes'] is None,
                  item['walking_minutes'] or 0, item['name'].casefold()))

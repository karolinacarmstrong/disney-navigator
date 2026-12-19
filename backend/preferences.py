from activity_catalog import load_catalog, normalize
from visit_state import get_connection
from data_loader import attractions, shows, characters, visa_experiences


def key(name, area, kind):
    return (normalize(str(name)), normalize(str(area)), normalize(str(kind)))


def preference_catalog(park, overrides):
    defaults = {}
    for frame in (attractions, shows, characters, visa_experiences):
        for row in frame[frame['park'] == park].to_dict('records'):
            try:
                defaults[key(row['name'], row['area'], row.get('type','show'))] = int(row['priority'])
            except (KeyError, ValueError, TypeError):
                continue
    return sorted([{**item, 'priority': overrides.get(key(item['name'], item['area'], item['type']), defaults.get(key(item['name'], item['area'], item['type']), 3))}
        for item in load_catalog().values() if item['park'] == park and item['type'] != 'restaurant' and (item['type'] != 'visa_discount')], key=lambda i: i['name'].casefold())


def connection():
    db = get_connection()
    db.execute('CREATE TABLE IF NOT EXISTS activity_preferences (user_id TEXT, park TEXT, activity_id TEXT, priority INTEGER NOT NULL, PRIMARY KEY(user_id,park,activity_id))')
    return db


def read_preferences(user, park):
    db = connection()
    try:
        rows = db.execute('SELECT activity_id,priority FROM activity_preferences WHERE user_id=? AND park=?',(user,park)).fetchall()
        catalog = load_catalog()
        return {key(catalog[r[0]]['name'],catalog[r[0]]['area'],catalog[r[0]]['type']):r[1] for r in rows if r[0] in catalog}
    finally:
        db.close()


def write_preference(user, park, activity_id, priority):
    item = load_catalog().get(activity_id)
    if not item or item['park'] != park or item['type'] == 'restaurant' or priority not in (0,1,2,3):
        raise ValueError('Invalid activity or priority')
    db = connection()
    try:
        with db:
            db.execute('INSERT INTO activity_preferences VALUES (?,?,?,?) ON CONFLICT(user_id,park,activity_id) DO UPDATE SET priority=excluded.priority',(user,park,activity_id,priority))
    finally:
        db.close()


def apply_preferences(frame, park, overrides):
    if not overrides:
        return frame
    result = frame.copy()
    for idx,row in result[result['park']==park].iterrows():
        value = overrides.get(key(row['name'],row['area'],row.get('type','show')))
        if value == 0:
            result = result.drop(idx)
        elif value is not None:
            result.loc[idx,'priority'] = value
    return result

"""Catalog identities and conservative resolution of legacy progress names."""
import csv
import hashlib
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
SOURCES = {'attractions': None, 'shows': 'show', 'characters': 'character',
           'visa_experiences': None, 'restaurants': 'restaurant'}


def normalize(value):
    return ' '.join(unicodedata.normalize('NFC', value).casefold().split())


@lru_cache(maxsize=1)
def load_catalog():
    activities = {}
    for source, default_type in SOURCES.items():
        with (DATA / f'{source}.csv').open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(line for line in stream if line.strip()):
                park, name = row['park'].strip(), row['name'].strip()
                kind = default_type or row['type'].strip()
                if not park or not name or not kind:
                    continue
                key = json.dumps([park, normalize(kind), normalize(name),
                                  normalize(row['area'])], ensure_ascii=False)
                activity_id = hashlib.sha256(key.encode('utf-8')).hexdigest()
                activities[activity_id] = {'activity_id': activity_id, 'park': park,
                                           'type': kind, 'name': name, 'area': row['area']}
    return activities


def resolve_legacy_names(names):
    """Never guess the park for ambiguous or unknown legacy names."""
    resolved, unresolved = [], []
    for name in names:
        matches = [item for item in load_catalog().values()
                   if normalize(item['name']) == normalize(name)]
        if len(matches) == 1:
            if matches[0]['activity_id'] not in resolved:
                resolved.append(matches[0]['activity_id'])
        else:
            unresolved.append({'name': name, 'candidates': matches})
    return {'resolved': resolved, 'unresolved': unresolved}

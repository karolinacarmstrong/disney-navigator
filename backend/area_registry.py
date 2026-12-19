import pandas as pd
from pathlib import Path
from functools import lru_cache

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "data" / "area_registry.csv"


def load_registry():
    return pd.read_csv(REGISTRY_PATH, encoding="utf-8-sig", keep_default_na=False)


@lru_cache(maxsize=4)
def _registry_index(path):
    aliases, names, routable = {}, {}, {}
    for row in load_registry().to_dict("records"):
        park, area_id = row["park"], row["area_id"]
        names.setdefault((park, area_id), row["display_name"])
        for field in ("area_id", "display_name", "geojson_name", "catalog_name", "graph_name"):
            name = row[field]
            if name:
                aliases.setdefault((park, str(name).strip().casefold()), area_id)
        if str(row["active"]).lower() == "true" and str(row["routable"]).lower() == "true":
            routable.setdefault(park, set()).add(area_id)
    # Venue label used by the catalog; preserve existing activity IDs.
    if "MK_MAIN_STREET" in routable.get("MK", ()):
        aliases.setdefault(("MK", "town square theater"), "MK_MAIN_STREET")
    return aliases, names, routable


def normalize_area(park, area_name):
    return _registry_index(REGISTRY_PATH)[0].get((park, str(area_name).strip().casefold()))


def get_area_name(park, area_id):
    return _registry_index(REGISTRY_PATH)[1].get((park, area_id))


def get_routable_areas(park):
    return set(_registry_index(REGISTRY_PATH)[2].get(park, ()))

import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "data" / "area_registry.csv"


def load_registry():
    return pd.read_csv(
        REGISTRY_PATH,
        encoding="utf-8-sig",
        keep_default_na=False
    )


def normalize_area(park, area_name):
    registry = load_registry()

    rows = registry[
        registry["park"] == park
    ]

    for _, row in rows.iterrows():

        names = [
            row["area_id"],
            row["display_name"],
            row["geojson_name"],
            row["catalog_name"],
            row["graph_name"]
        ]

        for name in names:

            if (
                name
                and str(name).strip().casefold()
                == str(area_name).strip().casefold()
            ):
                return row["area_id"]

    return None


def get_area_name(park, area_id):
    registry = load_registry()

    rows = registry[
        (registry["park"] == park)
        & (registry["area_id"] == area_id)
    ]

    if rows.empty:
        return None

    return rows.iloc[0]["display_name"]


def get_routable_areas(park):
    registry = load_registry()
    active = registry["active"].astype(str).str.lower() == "true"
    routable = registry["routable"].astype(str).str.lower() == "true"
    return set(registry.loc[(registry["park"] == park) & active & routable, "area_id"])


from pathlib import Path
import pandas as pd


ROOT = Path(__file__).parent.parent
DATA_FOLDER = ROOT / "data"


def load_csv(filename):
    return pd.read_csv(
        DATA_FOLDER / filename,
        encoding="latin-1"
    )


attractions = load_csv("attractions.csv")
shows = load_csv("shows.csv")
characters = load_csv("characters.csv")
restaurants = load_csv("restaurants.csv")
visa_experiences = load_csv("visa_experiences.csv")
area_connections = load_csv("area_connections.csv")
availability = load_csv("availability.csv")

# GPS reference points
park_locations = load_csv("park_locations.csv")

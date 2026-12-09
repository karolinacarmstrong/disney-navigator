from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent

DATA_FOLDER = ROOT / "data"

attractions = pd.read_csv(
    DATA_FOLDER / "attractions.csv",
    encoding="latin-1"
)

shows = pd.read_csv(
    DATA_FOLDER / "shows.csv",
    encoding="latin-1"
)

characters = pd.read_csv(
    DATA_FOLDER / "characters.csv",
    encoding="latin-1"
)

restaurants = pd.read_csv(
    DATA_FOLDER / "restaurants.csv",
    encoding="latin-1"
)

visa_experiences = pd.read_csv(
    DATA_FOLDER / "visa_experiences.csv",
    encoding="latin-1"
)

area_connections = pd.read_csv(
    DATA_FOLDER / "area_connections.csv",
    encoding="latin-1"
)

availability = pd.read_csv(
    DATA_FOLDER / "availability.csv",
    encoding="latin-1"
)
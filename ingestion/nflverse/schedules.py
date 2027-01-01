"""Save the NFL schedule as a raw file.

Run from the top folder of the repository: python3 ingestion/nflverse/schedules.py
"""
from datetime import date
from pathlib import Path
from urllib.request import urlretrieve

URL = "https://github.com/nflverse/nflverse-data/releases/download/schedules/games.parquet"

folder = Path(f"raw/nflverse/schedules/load_date={date.today()}")
folder.mkdir(parents=True, exist_ok=True)

# Use a temporary name so a failed download does not replace a good file.
temporary = folder / "games.parquet.partial"
urlretrieve(URL, temporary)
temporary.replace(folder / "games.parquet")

print(f"Saved {folder / 'games.parquet'}")

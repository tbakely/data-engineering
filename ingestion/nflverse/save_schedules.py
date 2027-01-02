"""Save the NFL schedule as a raw file.

Run from the top folder of the repository: python3 ingestion/nflverse/save_schedules.py
"""
from datetime import date
from pathlib import Path

from common import download

URL = "https://github.com/nflverse/nflverse-data/releases/download/schedules/games.parquet"

download(URL, Path(f"raw/nflverse/schedules/load_date={date.today()}/games.parquet"))

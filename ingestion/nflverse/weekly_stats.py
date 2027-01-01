"""Save NFL weekly player stats as raw files, one for each season.

Downloads a season if the file is missing or if nflverse has a newer one.
Run from the top folder of the repository: python3 ingestion/nflverse/weekly_stats.py
"""
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen, urlretrieve

RELEASE = "https://api.github.com/repos/nflverse/nflverse-data/releases/tags/stats_player"

# Ask GitHub for the list of files and when each one changed.
with urlopen(RELEASE, timeout=30) as response:
    assets = json.load(response)["assets"]

for asset in assets:
    match = re.fullmatch(r"stats_player_week_(\d{4})\.parquet", asset["name"])
    if not match:
        continue

    file = Path(f"raw/nflverse/weekly_stats/season={match[1]}/stats.parquet")
    changed = datetime.fromisoformat(asset["updated_at"]).timestamp()
    if file.exists() and file.stat().st_mtime > changed:
        continue

    # Use a temporary name so a failed download does not replace a good file.
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(".partial")
    urlretrieve(asset["browser_download_url"], temporary)
    temporary.replace(file)
    print(f"Saved {file}")

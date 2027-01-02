"""Save one dataset from datasets.toml as raw files, one for each season.

Downloads a season if the file is missing or if nflverse has a newer one.
Run from the top folder of the repository: python3 ingestion/nflverse/save_seasons.py weekly_stats
"""
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

from common import DATASETS, download, read_dataset_name

name = read_dataset_name()
release = f"https://api.github.com/repos/nflverse/nflverse-data/releases/tags/{DATASETS[name]['release']}"
pattern = re.escape(DATASETS[name]["file"]).replace(r"\{season\}", r"(\d{4})")

# Ask GitHub for the list of files and when each one changed.
with urlopen(release, timeout=30) as response:
    assets = json.load(response)["assets"]

for asset in assets:
    match = re.fullmatch(pattern, asset["name"])
    if not match:
        continue

    file = Path(f"raw/nflverse/{name}/season={match[1]}/data.parquet")
    changed = datetime.fromisoformat(asset["updated_at"]).timestamp()
    if file.exists() and file.stat().st_mtime > changed:
        continue

    download(asset["browser_download_url"], file)

"""Save one dataset from datasets.toml as raw files.

Downloads a file if it is missing or if nflverse has a newer one.
Run from the top folder of the repository: python3 ingestion/nflverse/save_dataset.py weekly_stats
"""
import json
import re
import time
from datetime import datetime
from pathlib import Path

from common import DATASETS, download, read_dataset_name

RELEASES_URL = "https://api.github.com/repos/nflverse/nflverse-data/releases?per_page=100"
RELEASES_FILE = Path("raw/nflverse/releases.json")
TEN_MINUTES = 600

# GitHub allows 60 requests an hour, so all datasets in one run share this list of files.
if not RELEASES_FILE.exists() or time.time() - RELEASES_FILE.stat().st_mtime > TEN_MINUTES:
    download(RELEASES_URL, RELEASES_FILE)

name = read_dataset_name()
dataset = DATASETS[name]
pattern = re.escape(dataset["file"]).replace(r"\{season\}", r"(?P<season>\d{4})")
releases = json.loads(RELEASES_FILE.read_text())
assets = next(release["assets"] for release in releases if release["tag_name"] == dataset["release"])
matches = [(asset, match) for asset in assets if (match := re.fullmatch(pattern, asset["name"]))]
if not matches:
    raise SystemExit(f"nflverse has no files that match {dataset['file']}")

for asset, match in matches:
    season = match.groupdict().get("season")
    folder = Path(f"raw/nflverse/{name}") / (f"season={season}" if season else "")
    file = folder / "data.parquet"
    changed = datetime.fromisoformat(asset["updated_at"]).timestamp()
    if file.exists() and file.stat().st_mtime > changed:
        continue

    download(asset["browser_download_url"], file)

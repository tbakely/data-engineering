"""Load one dataset from datasets.toml into a Postgres table in bronze.

Loads a file if it is not in the table or if it is newer than the last load.
Run from the top folder of the repository: python3 ingestion/nflverse/load_dataset.py weekly_stats
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

from common import DATASETS, connect, read_as_text, read_dataset_name, replace_rows

name = read_dataset_name()
table = f"pg.bronze.{name}"

# Each file replaces one season, or all rows if the dataset has only one file.
by_season = "{season}" in DATASETS[name]["file"]
all_files = f"raw/nflverse/{name}/season=*/data.parquet" if by_season else f"raw/nflverse/{name}/data.parquet"
part = "season" if by_season else "'all'"

db = connect()
# Read all files, because some can have more columns than others.
db.execute(f"create table if not exists {table} as {read_as_text(all_files)} limit 0")

# Find when each part was last loaded.
loaded = dict(db.execute(f"select {part}, epoch(max(loaded_at)) from {table} group by 1").fetchall())

for file in sorted(Path().glob(all_files)):
    value = file.parent.name.removeprefix("season=") if by_season else "all"
    if loaded.get(value, 0) > file.stat().st_mtime:
        continue

    rows = replace_rows(db, table, read_as_text(file), where=f"{part} = '{value}'")
    print(f"Loaded {rows:,} rows" + (f" for season {value}" if by_season else ""))

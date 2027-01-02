"""Load weekly player stats into the Postgres table bronze.weekly_stats.

Loads a season if it is missing or if its raw file is newer than the last load.
Run from the top folder of the repository: python3 ingestion/nflverse/load_weekly_stats.py
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

from common import connect, replace_rows

TABLE = "pg.bronze.weekly_stats"
files = sorted(Path("raw/nflverse/weekly_stats").glob("season=*/stats.parquet"))


def read(file):
    # Use the season column in the file, not the one in the folder name.
    return f"select *, now() as loaded_at from read_parquet('{file}', hive_partitioning = false)"


db = connect()
db.execute(f"create table if not exists {TABLE} as {read(files[0])} limit 0")

# Find when each season was last loaded.
loaded = dict(db.execute(f"select season, epoch(max(loaded_at)) from {TABLE} group by season").fetchall())

for file in files:
    season = int(file.parent.name.removeprefix("season="))
    if loaded.get(season, 0) > file.stat().st_mtime:
        continue

    rows = replace_rows(db, TABLE, read(file), where=f"season = {season}")
    print(f"Loaded {rows:,} rows for season {season}")

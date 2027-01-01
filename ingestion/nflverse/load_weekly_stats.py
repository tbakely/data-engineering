"""Load weekly player stats into the Postgres table bronze.weekly_stats.

Loads a season if it is missing or if its raw file is newer than the last load.
Run from the top folder of the repository: python3 ingestion/nflverse/load_weekly_stats.py
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

import duckdb

TABLE = "pg.bronze.weekly_stats"
files = sorted(Path("raw/nflverse/weekly_stats").glob("season=*/stats.parquet"))


def read(file):
    # Use the season column in the file, not the one in the folder name.
    return f"select *, now() as loaded_at from read_parquet('{file}', hive_partitioning = false)"


db = duckdb.connect()
db.execute("attach '' as pg (type postgres)")  # Reads the PG variables.
db.execute("create schema if not exists pg.bronze")
db.execute(f"create table if not exists {TABLE} as {read(files[0])} limit 0")

# Find when each season was last loaded.
loaded = dict(db.execute(f"select season, epoch(max(loaded_at)) from {TABLE} group by season").fetchall())

for file in files:
    season = int(file.parent.name.removeprefix("season="))
    if loaded.get(season, 0) > file.stat().st_mtime:
        continue

    # Replace the season in one transaction. If a step fails, the old rows stay.
    db.execute("begin")
    db.execute(f"delete from {TABLE} where season = {season}")
    db.execute(f"insert into {TABLE} by name {read(file)}")
    db.execute("commit")
    print(f"Loaded season {season}")

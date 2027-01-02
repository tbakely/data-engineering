"""Load one dataset from datasets.toml into a Postgres table in bronze.

Loads a season if it is missing or if its raw file is newer than the last load.
Run from the top folder of the repository: python3 ingestion/nflverse/load_seasons.py weekly_stats
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

from common import connect, read_dataset_name, replace_rows

name = read_dataset_name()
table = f"pg.bronze.{name}"
all_files = f"raw/nflverse/{name}/season=*/data.parquet"


def read(path):
    # hive_partitioning: use the season column in the file, not the one in the folder name.
    # union_by_name: if files differ, use every column, with types that fit all files.
    return f"select *, now() as loaded_at from read_parquet('{path}', hive_partitioning = false, union_by_name = true)"


db = connect()
# Read all files for the columns, because a type can change between seasons.
db.execute(f"create table if not exists {table} as {read(all_files)} limit 0")

# Find when each season was last loaded.
loaded = dict(db.execute(f"select season, epoch(max(loaded_at)) from {table} group by season").fetchall())

for file in sorted(Path().glob(all_files)):
    season = int(file.parent.name.removeprefix("season="))
    if loaded.get(season, 0) > file.stat().st_mtime:
        continue

    rows = replace_rows(db, table, read(file), where=f"season = {season}")
    print(f"Loaded {rows:,} rows for season {season}")

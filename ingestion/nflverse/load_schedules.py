"""Load the newest raw schedule file into the Postgres table bronze.schedules.

Run from the top folder of the repository: python3 ingestion/nflverse/load_schedules.py
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

from common import connect, replace_rows

TABLE = "pg.bronze.schedules"

# The folder names contain the date, so the last one is the newest.
file = max(Path("raw/nflverse/schedules").glob("load_date=*/games.parquet"))
query = f"select * from read_parquet('{file}', hive_partitioning = true)"

db = connect()
db.execute(f"create table if not exists {TABLE} as {query} limit 0")
rows = replace_rows(db, TABLE, query)
print(f"Loaded {rows:,} rows")

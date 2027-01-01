"""Load the newest raw schedule file into the Postgres table bronze.schedules.

Run from the top folder of the repository: python3 ingestion/nflverse/load_schedules.py
Set PGHOST, PGUSER, PGPASSWORD, and PGDATABASE first.
"""
from pathlib import Path

import duckdb

# The folder names contain the date, so the last one is the newest.
file = max(Path("raw/nflverse/schedules").glob("load_date=*/games.parquet"))

db = duckdb.connect()
db.execute("attach '' as pg (type postgres)")  # Reads the PG variables.

# Replace the rows in one transaction. If a step fails, the old rows stay.
db.execute("begin")
db.execute("create schema if not exists pg.bronze")
db.execute(f"create temp view raw as from read_parquet('{file}', hive_partitioning = true)")
db.execute("create table if not exists pg.bronze.schedules as from raw limit 0")
db.execute("delete from pg.bronze.schedules")
db.execute("insert into pg.bronze.schedules by name from raw")
db.execute("commit")

rows = db.sql("select count(*) from pg.bronze.schedules").fetchall()[0][0]
print(f"Loaded {rows} rows from {file}")

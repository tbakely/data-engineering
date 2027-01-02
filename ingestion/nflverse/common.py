"""Steps that the nflverse scripts share."""
from urllib.request import urlretrieve

import duckdb


def download(url, file):
    """Download a file. If the download fails, the old file stays."""
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(".partial")
    urlretrieve(url, temporary)
    temporary.replace(file)
    print(f"Saved {file}")


def connect():
    """Connect to Postgres as pg. Uses PGHOST, PGUSER, PGPASSWORD, and PGDATABASE."""
    db = duckdb.connect()
    db.execute("attach '' as pg (type postgres)")
    db.execute("create schema if not exists pg.bronze")
    return db


def replace_rows(db, table, query, where="true"):
    """Replace rows in one transaction. If a step fails, the old rows stay."""
    db.execute("begin")
    db.execute(f"delete from {table} where {where}")
    db.execute(f"insert into {table} by name {query}")
    db.execute("commit")

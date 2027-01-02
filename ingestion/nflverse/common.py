"""Steps that the nflverse scripts share."""
import argparse
import tomllib
from pathlib import Path
from urllib.request import urlretrieve

import duckdb

DATASETS = tomllib.loads(Path(__file__).with_name("datasets.toml").read_text())


def read_dataset_name():
    """Get the dataset name from the command line. Stops if it is not in datasets.toml."""
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=DATASETS)
    return parser.parse_args().dataset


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
    """Replace rows in one transaction and return the count. If a step fails, the old rows stay."""
    db.execute("begin")
    db.execute(f"delete from {table} where {where}")
    rows = db.execute(f"insert into {table} by name {query}").fetchall()[0][0]
    db.execute("commit")
    return rows

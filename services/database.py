import sqlite3
from contextlib import contextmanager

import config


@contextmanager
def connect():
    if not config.DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run: uv run python -m scripts.setup")
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def list_names(table):
    with connect() as conn:
        return [row["name"] for row in conn.execute(f"SELECT name FROM {table} ORDER BY id")]

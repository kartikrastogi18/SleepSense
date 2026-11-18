"""SQLite storage for the Sleep Diary (no extra database server needed)."""
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.environ.get("SLEEPSENSE_DB", ROOT / "instance" / "sleepsense.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS diary (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_date     TEXT NOT NULL,
    sleep_duration REAL NOT NULL,
    sleep_quality  INTEGER NOT NULL,
    stress         INTEGER NOT NULL,
    activity       INTEGER NOT NULL,
    daily_steps    INTEGER NOT NULL,
    score          INTEGER NOT NULL,
    label          TEXT NOT NULL,
    prediction     TEXT NOT NULL,
    confidence     REAL NOT NULL,
    note           TEXT NOT NULL DEFAULT '',
    inputs_json    TEXT NOT NULL,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def add_entry(entry_date: str, note: str, inputs: dict, result: dict) -> dict:
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO diary (entry_date, sleep_duration, sleep_quality, stress, activity,
                   daily_steps, score, label, prediction, confidence, note, inputs_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                entry_date, inputs["sleep_duration"], inputs["sleep_quality"], inputs["stress"],
                inputs["activity"], inputs["daily_steps"], result["score"]["score"],
                result["score"]["label"], result["prediction"], result["confidence"], note,
                json.dumps(inputs),
            ),
        )
        row = conn.execute("SELECT * FROM diary WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row(row)


def list_entries() -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM diary ORDER BY entry_date ASC, id ASC").fetchall()
    return [_row(r) for r in rows]


def delete_entry(entry_id: int) -> bool:
    with connect() as conn:
        cur = conn.execute("DELETE FROM diary WHERE id = ?", (entry_id,))
    return cur.rowcount > 0


def _row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["inputs"] = json.loads(d.pop("inputs_json"))
    return d

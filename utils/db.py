"""SQLite storage for scan history."""

import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scans.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL,
    class_name  TEXT NOT NULL,
    crop_en     TEXT, crop_ta TEXT,
    disease_en  TEXT, disease_ta TEXT,
    healthy     INTEGER NOT NULL,
    confidence  REAL NOT NULL,
    severity    REAL NOT NULL,
    level       TEXT NOT NULL,
    image       TEXT, gradcam TEXT, spots TEXT,
    lang        TEXT
)
"""


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as conn:
        conn.execute(SCHEMA)


def save_scan(**row):
    row["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cols = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    with _conn() as conn:
        cur = conn.execute(f"INSERT INTO scans ({cols}) VALUES ({marks})", list(row.values()))
        return cur.lastrowid


def get_scan(scan_id):
    with _conn() as conn:
        r = conn.execute("SELECT * FROM scans WHERE id = ?", (scan_id,)).fetchone()
        return dict(r) if r else None


def list_scans(limit=200):
    with _conn() as conn:
        rows = conn.execute("SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


def clear_scans():
    with _conn() as conn:
        conn.execute("DELETE FROM scans")

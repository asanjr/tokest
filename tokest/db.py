"""SQLite run cache and backup helpers for tokest."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from tokest.core import RunSummary

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,
    model TEXT NOT NULL,
    total_tokens INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS file_totals (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    characters INTEGER NOT NULL,
    lines INTEGER NOT NULL,
    tokens INTEGER NOT NULL
);
"""


def connect(path: Path) -> sqlite3.Connection:
    """Open a database with foreign keys enabled."""
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create cache tables when absent."""
    conn.executescript(SCHEMA)


def record_run(conn: sqlite3.Connection, summary: RunSummary) -> int:
    """Insert one run and its per-file rows; return the run id."""
    cursor = conn.execute(
        "INSERT INTO runs (root, model, total_tokens) VALUES (?, ?, ?)",
        (summary.root, summary.model, summary.total_tokens),
    )
    run_id = int(cursor.lastrowid)
    conn.executemany(
        "INSERT INTO file_totals (run_id, path, characters, lines, tokens) VALUES (?, ?, ?, ?, ?)",
        [
            (run_id, item.path, item.characters, item.lines, item.tokens)
            for item in summary.files
        ],
    )
    conn.commit()
    return run_id


def backup_database(conn: sqlite3.Connection, destination: Path) -> None:
    """Write a consistent copy using SQLite's online backup API."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(destination)
    try:
        conn.backup(target)
    finally:
        target.close()


def latest_run(conn: sqlite3.Connection) -> tuple[str, str, int] | None:
    """Return the newest run's root, model, and token total."""
    row = conn.execute(
        "SELECT root, model, total_tokens FROM runs ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return None if row is None else (row[0], row[1], row[2])

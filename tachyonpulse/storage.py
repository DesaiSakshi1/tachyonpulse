"""SQLite storage for recorded profiles, the event-loop blockers found in them, and hung-process snapshots."""

import json
import os
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from datetime import UTC, datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    pid INTEGER NOT NULL,
    duration INTEGER NOT NULL,
    mode TEXT NOT NULL,
    folded TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS blockers (
    id INTEGER PRIMARY KEY,
    profile_id INTEGER NOT NULL REFERENCES profiles(id),
    coroutine TEXT NOT NULL,
    function TEXT NOT NULL,
    file TEXT NOT NULL,
    line INTEGER NOT NULL,
    code TEXT NOT NULL,
    start_ms REAL NOT NULL,
    duration_ms REAL NOT NULL
);
-- Every profile page looks up its blockers by profile_id. Without this index SQLite reads the whole table.
CREATE INDEX IF NOT EXISTS blockers_by_profile ON blockers(profile_id);
CREATE TABLE IF NOT EXISTS snapshots (
    id INTEGER PRIMARY KEY,
    created_at TEXT NOT NULL,
    pid INTEGER NOT NULL,
    name TEXT NOT NULL,
    reason TEXT NOT NULL,
    threads TEXT NOT NULL,
    tasks TEXT NOT NULL
);
"""


# Columns added after the first release. Databases made before that get them on the next connect.
NEW_PROFILE_COLUMNS = {
    "name": "TEXT NOT NULL DEFAULT ''",
    "kinds": "TEXT NOT NULL DEFAULT '{}'",
    "detector": "TEXT NOT NULL DEFAULT 'samples'",
    "computer_busy": "REAL",  # percent; empty when it was not measured
}


def connect() -> sqlite3.Connection:
    """Open the database (TACHYONPULSE_DB or tachyonpulse.db) and create the tables if needed."""
    db = sqlite3.connect(os.environ.get("TACHYONPULSE_DB", "tachyonpulse.db"))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")  # SQLite ignores REFERENCES unless this is on, per connection
    db.executescript(SCHEMA)
    if _missing_columns(db):
        with db:
            db.execute("BEGIN IMMEDIATE")  # one upgrade at a time: a second request waits here, then finds it done
            for column in _missing_columns(db):
                db.execute(f"ALTER TABLE profiles ADD COLUMN {column} {NEW_PROFILE_COLUMNS[column]}")
    return db


def _missing_columns(db: sqlite3.Connection) -> list[str]:
    existing = {row["name"] for row in db.execute("PRAGMA table_info(profiles)")}
    return [column for column in NEW_PROFILE_COLUMNS if column not in existing]


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def save_profile(
    pid: int,
    duration: int,
    mode: str,
    folded: str,
    blockers: Iterable[dict] = (),
    name: str = "",
    kinds: dict[str, str] | None = None,
    detector: str = "samples",
    computer_busy: float | None = None,
) -> int:
    """Save one profile with its blockers in a single transaction. Returns the new profile id."""
    with closing(connect()) as db, db:  # `db` as context manager = commit, or roll back on error
        profile_id = db.execute(
            "INSERT INTO profiles (created_at, pid, duration, mode, folded, name, kinds, detector, computer_busy)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                _now(),
                pid,
                duration,
                mode,
                folded,
                name,
                json.dumps(kinds or {}),
                detector,
                computer_busy,
            ),
        ).lastrowid
        db.executemany(
            "INSERT INTO blockers (profile_id, coroutine, function, file, line, code, start_ms, duration_ms)"
            " VALUES (:profile_id, :coroutine, :function, :file, :line, :code, :start_ms, :duration_ms)",
            [{**blocker, "profile_id": profile_id} for blocker in blockers],
        )
        return profile_id


def list_profiles() -> list[dict]:
    """Return every profile without its (large) stacks, newest first."""
    query = """SELECT p.id, p.created_at, p.pid, p.name, p.duration, p.mode,
                      COUNT(b.id) AS blockers,                      MAX(b.duration_ms) AS longest_ms
               FROM profiles p LEFT JOIN blockers b ON b.profile_id = p.id
               GROUP BY p.id ORDER BY p.id DESC"""
    with closing(connect()) as db:
        return [dict(row) for row in db.execute(query)]


def get_profile(profile_id: int) -> dict | None:
    """Return one profile with its folded stacks and blockers, or None."""
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if row is None:
            return None
        blockers = db.execute("SELECT * FROM blockers WHERE profile_id = ? ORDER BY duration_ms DESC", (profile_id,))
        return {**dict(row), "kinds": json.loads(row["kinds"]), "blockers": [dict(blocker) for blocker in blockers]}


def delete_profile(profile_id: int) -> bool:
    """Delete one profile and its blockers in a single transaction. Returns False if it does not exist."""
    with closing(connect()) as db, db:
        db.execute("DELETE FROM blockers WHERE profile_id = ?", (profile_id,))
        return db.execute("DELETE FROM profiles WHERE id = ?", (profile_id,)).rowcount > 0


def save_snapshot(pid: int, name: str, reason: str, threads: str, tasks: str) -> int:
    """Save the two dumps of a hung process. Returns the new snapshot id."""
    with closing(connect()) as db, db:
        return db.execute(
            "INSERT INTO snapshots (created_at, pid, name, reason, threads, tasks) VALUES (?, ?, ?, ?, ?, ?)",
            (_now(), pid, name, reason, threads, tasks),
        ).lastrowid


def list_snapshots() -> list[dict]:
    """Return every snapshot without its dumps, newest first."""
    with closing(connect()) as db:
        rows = db.execute("SELECT id, created_at, pid, name, reason FROM snapshots ORDER BY id DESC")
        return [dict(row) for row in rows]


def get_snapshot(snapshot_id: int) -> dict | None:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM snapshots WHERE id = ?", (snapshot_id,)).fetchone()
        return dict(row) if row else None


def delete_snapshot(snapshot_id: int) -> bool:
    """Delete one snapshot. Returns False if it does not exist."""
    with closing(connect()) as db, db:
        return db.execute("DELETE FROM snapshots WHERE id = ?", (snapshot_id,)).rowcount > 0

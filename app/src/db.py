"""SQLite connection and schema."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 1

DIRECTIONS = ("en_nl", "nl_en")

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL          -- JSON
);

-- One row per dataset.yaml; the hash decides whether it needs re-importing.
CREATE TABLE IF NOT EXISTS datasets (
    path        TEXT PRIMARY KEY,  -- relative to the curriculum directory
    language    TEXT NOT NULL,
    level       TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    imported_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS units (
    id       TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    level    TEXT NOT NULL,
    title    TEXT NOT NULL,
    position INTEGER NOT NULL,
    retired  INTEGER NOT NULL DEFAULT 0  -- no longer in the dataset
);

CREATE TABLE IF NOT EXISTS cards (
    id         TEXT PRIMARY KEY,
    unit_id    TEXT NOT NULL REFERENCES units(id),
    position   INTEGER NOT NULL,
    english    TEXT NOT NULL,
    dutch      TEXT NOT NULL,
    type       TEXT NOT NULL CHECK (type IN ('word', 'phrase')),
    example_nl TEXT,
    forms      TEXT,
    retired    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS cards_unit ON cards(unit_id, position);

-- due_at IS NULL means the card has not been introduced yet.
CREATE TABLE IF NOT EXISTS review_state (
    card_id          TEXT NOT NULL REFERENCES cards(id),
    direction        TEXT NOT NULL CHECK (direction IN ('en_nl', 'nl_en')),
    ease             REAL NOT NULL DEFAULT 2.5,
    interval_days    REAL NOT NULL DEFAULT 0,
    due_at           REAL,
    reps             INTEGER NOT NULL DEFAULT 0,
    lapses           INTEGER NOT NULL DEFAULT 0,
    last_reviewed_at REAL,
    PRIMARY KEY (card_id, direction)
);
CREATE INDEX IF NOT EXISTS review_state_due ON review_state(due_at);

CREATE TABLE IF NOT EXISTS review_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id     TEXT NOT NULL REFERENCES cards(id),
    timestamp   REAL NOT NULL,
    direction   TEXT NOT NULL,
    result      TEXT NOT NULL,     -- rating: again | hard | good | easy
    answer      TEXT,              -- check outcome: correct | almost | wrong
    response_ms INTEGER
);
CREATE INDEX IF NOT EXISTS review_log_card ON review_log(card_id);

CREATE TABLE IF NOT EXISTS daily_session (
    date            TEXT PRIMARY KEY,  -- local YYYY-MM-DD
    focus_unit_id   TEXT REFERENCES units(id),
    seconds_active  INTEGER NOT NULL DEFAULT 0,
    cards_reviewed  INTEGER NOT NULL DEFAULT 0,
    new_cards_added INTEGER NOT NULL DEFAULT 0
);
"""


def connect(path: Path | str) -> sqlite3.Connection:
    """Open (and create if needed) the database at ``path``."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
    init_schema(conn)
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    with conn:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )

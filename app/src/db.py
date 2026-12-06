"""SQLite connection and schema."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = 4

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
    example_en TEXT,  -- English translation of example_nl
    forms      TEXT,
    retired    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS cards_unit ON cards(unit_id, position);

-- due_at IS NULL means the card has not been introduced yet.
CREATE TABLE IF NOT EXISTS review_state (
    card_id          TEXT NOT NULL REFERENCES cards(id),
    direction        TEXT NOT NULL CHECK (direction IN ('en_nl', 'nl_en')),
    ease             REAL NOT NULL DEFAULT 2.5,  -- SM-2 leftover (schema 1), unused
    stability        REAL NOT NULL DEFAULT 0,    -- FSRS: days until recall falls to 90%
    difficulty       REAL NOT NULL DEFAULT 0,    -- FSRS: 1 easy .. 10 hard; 0 = no model yet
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

-- The current batch of new cards. It stays the same until every card in it is verified
-- (both directions answered right), so the learner always continues where they left off.
CREATE TABLE IF NOT EXISTS batch_cards (
    card_id  TEXT PRIMARY KEY REFERENCES cards(id),
    position INTEGER NOT NULL,
    recalled INTEGER NOT NULL DEFAULT 0  -- the recalls right after learning are done
);

CREATE TABLE IF NOT EXISTS daily_session (
    date            TEXT PRIMARY KEY,  -- local YYYY-MM-DD
    focus_unit_id   TEXT REFERENCES units(id),
    seconds_active  INTEGER NOT NULL DEFAULT 0,
    cards_reviewed  INTEGER NOT NULL DEFAULT 0,
    new_cards_added INTEGER NOT NULL DEFAULT 0
);

-- Validated, immutable lesson payloads. The author can change approval without editing a payload.
CREATE TABLE IF NOT EXISTS guided_versions (
    lesson_id   TEXT NOT NULL,
    version     INTEGER NOT NULL,
    source      TEXT NOT NULL,
    status      TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    body        TEXT NOT NULL,
    PRIMARY KEY (lesson_id, version)
);

CREATE TABLE IF NOT EXISTS guided_legacy_refs (
    item_id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES cards(id)
);

-- Sessions may be restored before the matching trusted curriculum is installed.
CREATE TABLE IF NOT EXISTS guided_sessions (
    lesson_id    TEXT PRIMARY KEY,
    version      INTEGER NOT NULL CHECK (version > 0),
    fingerprint  TEXT NOT NULL,
    recall       TEXT NOT NULL,
    position     INTEGER NOT NULL DEFAULT 0 CHECK (position >= 0),
    draft        TEXT NOT NULL DEFAULT '',
    hint_used    INTEGER NOT NULL DEFAULT 0 CHECK (hint_used IN (0, 1)),
    started_at   REAL NOT NULL,
    completed_at REAL
);

CREATE TABLE IF NOT EXISTS guided_attempts (
    lesson_id       TEXT NOT NULL REFERENCES guided_sessions(lesson_id),
    step_id         TEXT NOT NULL,
    result          TEXT NOT NULL CHECK (result IN ('correct', 'almost', 'wrong', 'submitted', 'skipped')),
    answer          TEXT,
    skip_reason     TEXT,
    hint_used       INTEGER NOT NULL CHECK (hint_used IN (0, 1)),
    source_visible  INTEGER NOT NULL CHECK (source_visible IN (0, 1)),
    modality        TEXT NOT NULL CHECK (modality IN ('typed', 'choice')),
    timestamp       REAL NOT NULL,
    response_ms     INTEGER NOT NULL CHECK (response_ms >= 0),
    PRIMARY KEY (lesson_id, step_id)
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
        conn.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        conn.execute(
            "INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )
        _migrate(conn)


def _migrate(conn: sqlite3.Connection) -> None:
    """Upgrade a schema-1 database (SM-2) to FSRS state, keeping each card's progress."""
    if "example_en" not in {r[1] for r in conn.execute("PRAGMA table_info(cards)")}:
        conn.execute("ALTER TABLE cards ADD COLUMN example_en TEXT")
    columns = {r[1] for r in conn.execute("PRAGMA table_info(review_state)")}
    if "stability" not in columns:
        conn.execute("ALTER TABLE review_state ADD COLUMN stability REAL NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE review_state ADD COLUMN difficulty REAL NOT NULL DEFAULT 0")
        # Graduated cards: the SM-2 interval is a fair first guess for stability, and a low
        # SM-2 ease maps to a high FSRS difficulty (ease 2.5 -> about 5.3, 1.3 -> 9.3).
        conn.execute(
            "UPDATE review_state SET stability = interval_days, "
            "difficulty = MIN(10, MAX(1, 5.3 + (2.5 - ease) * 3.3)) "
            "WHERE due_at IS NOT NULL AND interval_days >= 1"
        )
    conn.execute("UPDATE meta SET value = ? WHERE key = 'schema_version'", (str(SCHEMA_VERSION),))

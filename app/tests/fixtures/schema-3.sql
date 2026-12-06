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

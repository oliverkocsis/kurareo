from pathlib import Path

import yaml

from src.db import connect
from src.loader import card_id, sync_curriculum

from .conftest import make_daily_unit, make_units, write_dataset

REPO_CURRICULUM = Path(__file__).resolve().parents[2] / "curriculum"


def test_first_start_loads_everything(tmp_path, curriculum):
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert report.cards_added == 9 and not report.warnings
    assert conn.execute("SELECT COUNT(*) FROM units").fetchone()[0] == 3
    # empty review state, both directions
    assert conn.execute("SELECT COUNT(*) FROM review_state WHERE due_at IS NULL").fetchone()[0] == 18


def test_unchanged_file_is_not_reimported(tmp_path, curriculum):
    conn = connect(tmp_path / "db.sqlite3")
    sync_curriculum(conn, curriculum)
    report = sync_curriculum(conn, curriculum)
    assert report.datasets_imported == [] and report.datasets_unchanged == ["dutch/b1/dataset.yaml"]


def test_ids_are_stable_and_derived_from_content():
    a = card_id("nl", "B1", "Unit A", "omdat", "because")
    assert a == card_id("nl", "b1", "Unit A", "omdat", "because")
    assert a != card_id("nl", "B1", "Unit B", "omdat", "because")


def test_changed_file_adds_cards_and_keeps_review_state(tmp_path, curriculum):
    conn = connect(tmp_path / "db.sqlite3")
    sync_curriculum(conn, curriculum)
    cid = card_id("nl", "B1", "Unit A", "nl-a1", "en-a1")
    conn.execute("UPDATE review_state SET due_at=123, reps=4 WHERE card_id=?", (cid,))
    conn.execute("INSERT INTO review_log(card_id, timestamp, direction, result) VALUES (?, 1, 'en_nl', 'good')",
                 (cid,))
    conn.commit()

    path = curriculum / "dutch" / "b1" / "dataset.yaml"
    data = yaml.safe_load(path.read_text())
    data["units"][0]["cards"][0]["example_nl"] = "Nieuw voorbeeld."
    data["units"][0]["cards"][0]["example_en"] = "New example."
    data["units"][0]["cards"].append({"english": "new", "dutch": "nieuw", "type": "word"})
    del data["units"][2]["cards"][1]  # removed from the dataset
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))

    report = sync_curriculum(conn, curriculum)
    assert (report.cards_added, report.cards_retired) == (1, 1)
    assert conn.execute("SELECT example_nl FROM cards WHERE id=?", (cid,)).fetchone()[0] == "Nieuw voorbeeld."
    assert conn.execute("SELECT example_en FROM cards WHERE id=?", (cid,)).fetchone()[0] == "New example."
    assert conn.execute("SELECT reps FROM review_state WHERE card_id=? AND direction='en_nl'",
                        (cid,)).fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM review_log").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM cards WHERE retired=1").fetchone()[0] == 1


def test_new_dataset_file_is_picked_up(tmp_path, curriculum):
    conn = connect(tmp_path / "db.sqlite3")
    sync_curriculum(conn, curriculum)
    write_dataset(curriculum, "dutch", "A2", make_units({"Unit Z": 2}))
    report = sync_curriculum(conn, curriculum)
    assert report.datasets_imported == ["dutch/a2/dataset.yaml"] and report.cards_added == 2


def test_invalid_dataset_is_reported_not_fatal(tmp_path, curriculum):
    bad = curriculum / "dutch" / "c1" / "dataset.yaml"
    bad.parent.mkdir(parents=True)
    bad.write_text("level: C1\nlanguage: nl\nunits:\n  - title: X\n    cards:\n      - english: only\n")
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert len(report.warnings) == 1 and report.cards_added == 9


def test_repository_b1_dataset_loads(tmp_path):
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, REPO_CURRICULUM)
    assert not report.warnings
    assert conn.execute("SELECT COUNT(*) FROM units WHERE level='B1'").fetchone()[0] == 13
    assert report.cards_added > 600


def _daily_unit(**overrides) -> dict:
    unit = {
        "title": "Daily: 2026-12-01 — Test article",
        "source": {"title": "Test article", "url": "https://nos.nl/l/1", "published_at": "Tue, 1 Dec 2026"},
        "reading": "Een korte Nederlandse tekst.",
        "cards": [{"english": "example", "dutch": "voorbeeld", "type": "vocab",
                   "example_nl": "Dit is een voorbeeld.", "example_en": "This is an example."}],
    }
    unit.update(overrides)
    return unit


def test_daily_unit_with_source_and_reading_loads(tmp_path, curriculum):
    write_dataset(curriculum, "daily", "B1", [_daily_unit()])
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert not report.warnings
    row = conn.execute(
        "SELECT source_title, source_url, source_published_at, reading FROM units "
        "WHERE title LIKE 'Daily:%'"
    ).fetchone()
    assert row["source_title"] == "Test article"
    assert row["source_url"] == "https://nos.nl/l/1"
    assert row["source_published_at"] == "Tue, 1 Dec 2026"
    assert row["reading"] == "Een korte Nederlandse tekst."
    vocab_card = conn.execute("SELECT type FROM cards WHERE dutch='voorbeeld'").fetchone()
    assert vocab_card["type"] == "vocab"


def test_partial_source_is_rejected(tmp_path, curriculum):
    unit = _daily_unit(source={"title": "Test article", "url": "https://nos.nl/l/1"})  # missing published_at
    write_dataset(curriculum, "daily", "B1", [unit])
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert len(report.warnings) == 1
    assert "source" in report.warnings[0]
    assert conn.execute("SELECT COUNT(*) FROM units WHERE title LIKE 'Daily:%'").fetchone()[0] == 0


def test_unit_without_source_or_reading_is_unaffected(tmp_path, curriculum):
    # The existing fixed-curriculum fixture has no source/reading; both columns stay NULL.
    conn = connect(tmp_path / "db.sqlite3")
    sync_curriculum(conn, curriculum)
    row = conn.execute("SELECT source_title, reading FROM units LIMIT 1").fetchone()
    assert row["source_title"] is None
    assert row["reading"] is None


def test_comprehension_and_cloze_round_trip_like_vocab(tmp_path, curriculum):
    write_dataset(curriculum, "daily", "B1", [make_daily_unit()])
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert not report.warnings
    types = {r["type"] for r in conn.execute("SELECT type FROM cards WHERE unit_id IN "
                                              "(SELECT id FROM units WHERE title LIKE 'Daily:%')")}
    assert types == {"vocab", "comprehension", "cloze"}
    comprehension = conn.execute("SELECT english, dutch FROM cards WHERE type='comprehension'").fetchone()
    assert comprehension["english"] == "What is the text about?"
    assert comprehension["dutch"] == "Een belangrijk onderwerp."
    cloze = conn.execute("SELECT english, dutch FROM cards WHERE type='cloze'").fetchone()
    assert cloze["dutch"] == "Dit is een belangrijk ___."
    assert cloze["english"] == "onderwerp"


def test_comprehension_and_cloze_load_without_reading_or_source(tmp_path, curriculum):
    """Card types are independent of the unit-level source/reading fields."""
    unit = {
        "title": "Comprehension practice",
        "cards": [
            {"english": "What color is the sky?", "dutch": "Blauw.", "type": "comprehension"},
            {"english": "blauw", "dutch": "De lucht is ___.", "type": "cloze"},
        ],
    }
    write_dataset(curriculum, "dutch", "A2", [unit])
    conn = connect(tmp_path / "db.sqlite3")
    report = sync_curriculum(conn, curriculum)
    assert not report.warnings
    types = {r["type"] for r in conn.execute(
        "SELECT type FROM cards c JOIN units u ON u.id = c.unit_id WHERE u.title = 'Comprehension practice'"
    )}
    assert types == {"comprehension", "cloze"}


def test_vocab_type_allowed_after_migrating_pre_vocab_database(tmp_path):
    """A database created before 'vocab' existed has the old CHECK (type IN ('word','phrase'))
    baked into the table; re-opening it must widen the constraint without losing data."""
    import sqlite3

    path = tmp_path / "old.sqlite3"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE units (
            id TEXT PRIMARY KEY, language TEXT NOT NULL, level TEXT NOT NULL,
            title TEXT NOT NULL, position INTEGER NOT NULL, retired INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE cards (
            id TEXT PRIMARY KEY, unit_id TEXT NOT NULL REFERENCES units(id), position INTEGER NOT NULL,
            english TEXT NOT NULL, dutch TEXT NOT NULL,
            type TEXT NOT NULL CHECK (type IN ('word', 'phrase')),
            example_nl TEXT, forms TEXT, retired INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE review_state (
            card_id TEXT NOT NULL REFERENCES cards(id), direction TEXT NOT NULL,
            ease REAL NOT NULL DEFAULT 2.5, interval_days REAL NOT NULL DEFAULT 0,
            due_at REAL, reps INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0,
            last_reviewed_at REAL, PRIMARY KEY (card_id, direction)
        );
        """
    )
    conn.execute("INSERT INTO units(id, language, level, title, position) VALUES ('u','nl','B1','U',0)")
    conn.execute(
        "INSERT INTO cards(id, unit_id, position, english, dutch, type) VALUES ('c','u',0,'e','d','word')"
    )
    conn.execute(
        "INSERT INTO review_state(card_id, direction, interval_days, due_at, reps, lapses) "
        "VALUES ('c','en_nl',20,1,3,1)"
    )
    conn.commit()
    conn.close()

    conn = connect(path)  # re-opening runs _migrate, including the cards table rebuild
    # pre-existing row and its review state survive the rebuild
    row = conn.execute("SELECT type FROM cards WHERE id='c'").fetchone()
    assert row["type"] == "word"
    state = conn.execute("SELECT interval_days, reps, lapses FROM review_state WHERE card_id='c'").fetchone()
    assert (state["interval_days"], state["reps"], state["lapses"]) == (20, 3, 1)
    # the widened constraint now accepts 'vocab'
    conn.execute(
        "INSERT INTO cards(id, unit_id, position, english, dutch, type) VALUES ('c2','u',1,'e2','d2','vocab')"
    )
    conn.commit()
    assert conn.execute("SELECT type FROM cards WHERE id='c2'").fetchone()["type"] == "vocab"

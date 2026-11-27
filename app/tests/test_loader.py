from pathlib import Path

import yaml

from src.db import connect
from src.loader import card_id, sync_curriculum

from .conftest import make_units, write_dataset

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

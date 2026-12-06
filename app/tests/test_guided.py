from contextlib import closing
from copy import deepcopy
from dataclasses import replace
import hashlib
import sqlite3
from pathlib import Path

import pytest
import yaml

from src.db import connect
from src.guided import PHASES, GuidedSession, lesson_progress, next_lesson
from src.lesson_content import load_lessons
from src.loader import sync_curriculum
from src.scheduler import Rating
from src.session import Item, ItemKind, PracticeSession
from src.store import Store
from src.transfer import TransferError, export_data, export_to_file, import_data, import_from_file

from .conftest import make_units, write_dataset

CURRICULUM = Path(__file__).resolve().parents[2] / "curriculum"


@pytest.fixture
def authored(tmp_path):
    root = tmp_path / "course"
    folder = root / "dutch" / "b1"
    folder.mkdir(parents=True)
    for name in ("dataset.yaml", "lessons.yaml"):
        (folder / name).write_bytes((CURRICULUM / "dutch" / "b1" / name).read_bytes())
    return root


def edit_content(root, change):
    path = root / "dutch" / "b1" / "lessons.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def answer_for(session, step):
    if step.kind == "choice":
        return str(step.data["correct_option"])
    if step.kind == "cloze":
        return step.data["accepted_answers"][0]
    if step.kind == "recall":
        return session.recall_item(step).answer
    return "Een zelfgeschreven antwoord met een begrijpelijke reden."


def test_all_approved_lessons_complete_and_resume_after_each_transition(tmp_path, clock):
    db = tmp_path / "reopen.sqlite3"
    with closing(connect(db)) as conn:
        sync_curriculum(conn, CURRICULUM)
        assert next_lesson(Store(conn), load_lessons(conn, CURRICULUM)).lesson.id == "midb1.001"

    for number in range(1, 4):
        seen_phases = []
        while True:
            with closing(connect(db)) as conn:
                store = Store(conn, clock=clock)
                catalog = load_lessons(conn, CURRICULUM)
                guided = GuidedSession.start(store, catalog)
                assert guided.lesson.id == f"midb1.{number:03}"
                row = guided.state()
                step = guided.step(row)
                if step.phase not in seen_phases:
                    seen_phases.append(step.phase)
                if step.kind == "feedback":
                    _, attempt, corrections, skips = guided.feedback()
                    if number == 2:
                        assert attempt["result"] == "skipped"
                        assert attempt["skip_reason"] == "Een andere keer"
                        assert skips == 1
                        assert len(corrections) == 1 and "Antwoord: nog lekt" in corrections[0]
                    else:
                        assert attempt["result"] == "submitted"
                        assert attempt["answer"] == answer_for(guided, step)
                        assert not corrections
                    assert guided.advance(step)
                    assert not guided.advance(step)
                    break
                if step.answerable and guided.attempt(step) is None:
                    text = answer_for(guided, step)
                    if step.kind == "free_response" and not row["draft"]:
                        guided.save_input(step, text)
                        guided.reveal_hint(step)
                    elif step.kind == "free_response" and number == 2:
                        assert row["draft"] == text and row["hint_used"]
                        assert not guided.submit(step, skip_reason="  ")
                        assert guided.submit(step, skip_reason="Een andere keer")
                    else:
                        expected = "submitted" if step.kind == "free_response" else "correct"
                        if step.id == "midb1.002.practice.verb":
                            text, expected = "lekt nog", "wrong"
                        assert guided.submit(step, text)
                        assert guided.attempt(step)["result"] == expected
                        assert bool(guided.attempt(step)["source_visible"]) == (step.kind == "choice")
                        if step.kind == "free_response":
                            assert bool(guided.attempt(step)["hint_used"]) == bool(step.data.get("hint_en"))
                        assert not guided.submit(step, text)
                else:
                    assert guided.advance(step)
                    assert not guided.advance(step)
            clock.next_day()
        assert seen_phases == list(PHASES)

    with closing(connect(db)) as conn:
        store = Store(conn, clock=clock)
        catalog = load_lessons(conn, CURRICULUM, drafts=True)
        assert next_lesson(store, catalog).status == "complete"
        assert [p.status for p in lesson_progress(store, catalog)] == ["complete", "apply_skipped", "complete"]
        assert conn.execute("SELECT COUNT(*) FROM review_log").fetchone()[0] == 0


def test_recall_is_shared_bounded_and_does_not_grade_twice(tmp_path, clock):
    with closing(connect(tmp_path / "shared.sqlite3")) as conn:
        store = Store(conn, clock=clock)
        sync_curriculum(conn, CURRICULUM)
        for row in conn.execute("SELECT id FROM cards ORDER BY position, id LIMIT 4").fetchall():
            store.introduce_card(row[0], clock(), store.today())
        clock.advance(180)
        catalog = load_lessons(conn, CURRICULUM, drafts=True)
        guided = GuidedSession.start(store, catalog)
        first, second, reading = guided.steps[:3]
        assert first.phase == second.phase == "recall"
        assert reading.phase == "understand"
        assert first.data["card_id"] != second.data["card_id"]
        import_data(conn, export_data(conn))
        guided = GuidedSession.start(store, catalog)
        assert guided.steps[:3] == [first, second, reading]
        legacy = PracticeSession(store)
        stale_items = []
        for step in (first, second):
            card = guided.recall_item(step).card
            direction = step.data["direction"]
            stale_items.append(Item(ItemKind.REVIEW, card, direction, store.get_state(card.id, direction)))
        already_reviewed, still_due = stale_items
        legacy.rate(already_reviewed, Rating.GOOD)
        assert guided.submit(first, already_reviewed.answer)
        assert guided.advance(first)
        assert guided.submit(second, still_due.answer, response_ms=400)
        assert not guided.submit(second, still_due.answer)
        legacy.rate(still_due, Rating.GOOD)
        logs = conn.execute("SELECT card_id, direction, response_ms FROM review_log ORDER BY id").fetchall()
        assert list(map(tuple, logs)) == [
            (already_reviewed.card.id, already_reviewed.direction, None),
            (still_due.card.id, still_due.direction, 400),
        ]
        assert store.get_state(still_due.card.id, still_due.direction).reps == 1
        assert store.daily(store.today()).cards_reviewed == 2


def test_approval_edits_retirement_and_version_pinning(authored, tmp_path, clock):
    def mark_drafts(data):
        for lesson in data["lessons"]:
            lesson["status"] = "draft"

    edit_content(authored, mark_drafts)
    with closing(connect(tmp_path / "versions.sqlite3")) as conn:
        store = Store(conn, clock=clock)
        sync_curriculum(conn, authored)
        drafts = load_lessons(conn, authored, drafts=True)
        assert not load_lessons(conn, authored).current
        assert len(drafts.current) == 3
        assert len(load_lessons(conn, authored, drafts=True).current) == 3
        assert conn.execute("SELECT COUNT(*) FROM guided_versions").fetchone()[0] == 3

        edit_content(authored, lambda data: data["lessons"][0].update(status="approved"))
        approved = load_lessons(conn, authored)
        session = GuidedSession.start(store, approved)
        original = session.lesson
        assert session.advance(session.step(session.state()))

        edit_content(authored, lambda data: data["lessons"][0].update(title="Een ander opschrift"))
        invalid = load_lessons(conn, authored)
        assert "changed without a new version" in invalid.warnings[0]
        assert next_lesson(store, invalid).status == "missing"

        edit_content(authored, lambda data: data["lessons"][0].update(version=original.version + 1))
        revised = load_lessons(conn, authored)
        assert revised.current[0].version == original.version + 1
        resumed = GuidedSession.start(store, revised)
        assert resumed.lesson == original
        assert resumed.step(resumed.state()).id == "understand.read"

        edit_content(authored, lambda data: data["lessons"][0].update(status="retired"))
        retired = load_lessons(conn, authored)
        assert not retired.current
        assert next_lesson(store, retired).status == "missing"
        assert conn.execute("SELECT version FROM guided_sessions").fetchone()[0] == original.version


def test_stable_item_mapping_and_broken_audio_path(authored):
    with closing(connect(":memory:")) as conn:
        sync_curriculum(conn, authored)
        assert not load_lessons(conn, authored, drafts=True).warnings

        def attach_invalid_audio(data):
            lesson = data["lessons"][0]
            lesson["content"]["audio"] = {
                "lesson_version": lesson["version"],
                "path": "../dataset.yaml",
                "sha256": "0" * 64,
                "transcript_sha256": hashlib.sha256(lesson["content"]["text_nl"].encode()).hexdigest(),
            }

        edit_content(authored, attach_invalid_audio)
        assert ".audio.path" in load_lessons(conn, authored).warnings[0]

        def relink(data):
            data["lessons"][0]["content"].pop("audio")
            data["lessons"][0]["version"] += 1
            data["learning_items"][0].update(text_nl="de reden", legacy_ref={
                "unit": "Opinions and discussion", "dutch": "de reden", "english": "reason",
            })

        edit_content(authored, relink)
        assert "relinking requires a reviewed card migration" in load_lessons(conn, authored).warnings[0]
        assert conn.execute("SELECT COUNT(*) FROM guided_versions").fetchone()[0] == 3


@pytest.mark.parametrize(("damage", "location"), [
    (lambda data: data.update(schema_version=9), ".schema_version"),
    (lambda data: data["learning_items"][0]["legacy_ref"].update(english="unknown"), ".legacy_ref"),
    (lambda data: data["learning_items"][0].update(id=data["learning_items"][1]["id"]), ".id: duplicate"),
    (lambda data: data["lessons"][0]["exercises"][0].update(correct_option=100), ".correct_option"),
    (lambda data: data["lessons"][0]["exercises"][0].update(type="arbitrary"), ".type"),
    (lambda data: data["lessons"][0]["content"].update(audio={
        "lesson_version": data["lessons"][0]["version"],
        "path": "../missing.wav", "sha256": "", "transcript_sha256": "",
    }), ".audio.transcript_sha256"),
])
def test_malformed_content_reports_field_without_partial_import(authored, damage, location):
    edit_content(authored, damage)
    with closing(connect(":memory:")) as conn:
        sync_curriculum(conn, authored)
        catalog = load_lessons(conn, authored, drafts=True)
        assert not catalog.current
        assert len(catalog.warnings) == 1 and location in catalog.warnings[0]
        assert "lessons.yaml" in catalog.warnings[0]
        assert conn.execute("SELECT COUNT(*) FROM guided_versions").fetchone()[0] == 0


def test_duplicate_yaml_keys_rejected(authored):
    path = authored / "dutch" / "b1" / "lessons.yaml"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\nlevel: B1\n")
    with closing(connect(":memory:")) as conn:
        sync_curriculum(conn, authored)
        catalog = load_lessons(conn, authored, drafts=True)
        assert "duplicate mapping key" in catalog.warnings[0]
        assert not catalog.current


@pytest.fixture
def legacy_install(tmp_path, clock, authored):
    """Build a reproducible 0.2.0 database and v1/v2 backups without learner data."""
    original = tmp_path / "v3.sqlite3"
    old_schema = Path(__file__).parent / "fixtures" / "schema-3.sql"
    with closing(sqlite3.connect(original)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(old_schema.read_text(encoding="utf-8"))
        conn.execute("INSERT INTO meta(key, value) VALUES ('schema_version', '3')")
        old = Store(conn, clock=clock)
        write_dataset(authored, "dutch", "A2", make_units({"Old A": 6, "Retired C": 1}))
        sync_curriculum(conn, authored)
        unit = old.units_in_order()[0]
        cards = [card for card, _ in old.unit_cards(unit.id)]
        for card in cards[:3]:
            old.introduce_card(card.id, clock(), old.today())
        conn.execute(
            "UPDATE review_state SET stability=25, difficulty=5, interval_days=25, reps=4 "
            "WHERE card_id=?", (cards[1].id,),
        )
        conn.commit()
        old.add_to_batch(cards[0].id)
        old.add_to_batch(cards[3].id)
        old.mark_recalled(cards[0].id)
        old.add_to_batch(cards[-1].id)
        old.introduce_card(cards[-1].id, clock(), old.today())
        old.record_review(cards[-1].id, "en_nl", old.get_state(cards[-1].id, "en_nl"),
                          Rating.AGAIN, "wrong", 1200, clock(), old.today())
        old.add_active_seconds(old.today(), 33)
        old.save_settings(replace(old.settings, daily_goal_minutes=45, theme="dark"))
        write_dataset(authored, "dutch", "A2", make_units({"Old A": 5}))
        sync_curriculum(conn, authored)
        snapshots = {
            table: list(map(tuple, conn.execute(f"SELECT * FROM {table} ORDER BY 1")))
            for table in ("units", "cards", "review_state", "review_log", "daily_session", "batch_cards", "settings")
        }
        migrated = tmp_path / "copied.sqlite3"
        with closing(sqlite3.connect(migrated)) as copy:
            conn.backup(copy)
    return migrated, snapshots


def test_copied_legacy_migration_and_backups(legacy_install, authored, tmp_path, clock):
    path, snapshots = legacy_install
    backup = tmp_path / "progress.json"
    with closing(connect(path)) as conn:
        assert conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()[0] == "4"
        for table, rows in snapshots.items():
            assert list(map(tuple, conn.execute(f"SELECT * FROM {table} ORDER BY 1"))) == rows
        store = Store(conn, clock=clock)
        assert store.settings.daily_goal_minutes == 45
        assert store.settings.theme == "dark"
        guided = GuidedSession.start(store, load_lessons(conn, authored, drafts=True))
        assert guided.advance(guided.step(guided.state()))
        assert guided.advance(guided.step(guided.state()))
        step = guided.step(guided.state())
        assert guided.submit(step, answer_for(guided, step), response_ms=301)
        assert guided.advance(step)
        guided.save_input(guided.step(guided.state()), "3")
        expected = export_data(conn)
        export_to_file(conn, backup)

    with closing(connect(tmp_path / "restore.sqlite3")) as restored:
        sync_curriculum(restored, authored)
        catalog = load_lessons(restored, authored, drafts=True)
        report = import_from_file(restored, backup)
        assert (report.lessons, report.attempts, report.skipped) == (1, 1, 0)
        actual = export_data(restored)
        expected.pop("exported_at")
        actual.pop("exported_at")
        assert actual == expected
        guided = GuidedSession.start(Store(restored, clock=clock), catalog)
        assert guided.state()["draft"] == "3"

        damaged = deepcopy(actual)
        damaged["guided_attempts"][0]["lesson_id"] = "missing"
        damaged["settings"]["daily_goal_minutes"] = 20
        with pytest.raises(TransferError):
            import_data(restored, damaged)
        result = export_data(restored)
        result.pop("exported_at")
        assert result == expected

        old = {key: deepcopy(actual[key]) for key in (
            "format", "settings", "review_state", "review_log", "daily_session",
        )}
        for version in (2, 1):
            old["version"] = version
            if version == 1:
                for state in old["review_state"]:
                    state.pop("stability")
                    state.pop("difficulty")
                    state["ease"] = 2.5
            report = import_data(restored, old)
            assert report.logs == 1
            assert report.states == len(old["review_state"])
            assert not export_data(restored)["guided_sessions"]
            assert not export_data(restored)["batch_cards"]
            assert Store(restored).settings.daily_goal_minutes == 45
            learned = restored.execute("SELECT stability FROM review_state WHERE interval_days=25").fetchall()
            assert [row[0] for row in learned] == [25, 25]

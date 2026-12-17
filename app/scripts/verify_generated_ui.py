"""Walk the real Qt screens on a read-only backup and save shareable captures."""

import argparse
import json
import os
import sqlite3
import time
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from scripts.evaluate_units import CASES
from src.app import open_store
from src.codex_cli import generate_unit
from src.paths import default_curriculum_dir
from src.session import ItemKind
from src.ui.create_unit import CreateUnitDialog, ProductionDialog
from src.ui.main_window import MainWindow
from src.ui.theme import apply_theme


def read_learner_state(conn):
    """Compare only baseline rows. Do not copy any learner data to the output."""
    queries = {
        "units": "SELECT * FROM units WHERE id NOT LIKE 'ai-%' ORDER BY id",
        "cards": "SELECT * FROM cards WHERE id NOT LIKE 'ai-%' ORDER BY id",
        "directions": "SELECT * FROM review_state WHERE card_id NOT LIKE 'ai-%' ORDER BY card_id, direction",
        "reviews": "SELECT * FROM review_log WHERE card_id NOT LIKE 'ai-%' ORDER BY id",
        "batches": "SELECT * FROM batch_cards WHERE card_id NOT LIKE 'ai-%' ORDER BY card_id",
        "navigation": "SELECT * FROM unit_navigation WHERE unit_id NOT LIKE 'ai-%' ORDER BY unit_id",
        "days": "SELECT * FROM daily_session ORDER BY date",
        "settings": "SELECT * FROM settings ORDER BY key",
    }
    return {key: [tuple(row) for row in conn.execute(sql)] for key, sql in queries.items()}


def capture(output, name, widget):
    QApplication.processEvents()
    if not widget.grab().save(str(output / (name + ".png"))):
        raise RuntimeError(f"Could not capture {name}.")


def walkthrough(db_path, output, case, replay):
    app = QApplication([])
    apply_theme(app, "light")
    store, warnings = open_store(db_path, default_curriculum_dir())
    assert not warnings
    now = time.time()
    store.clock = lambda: now
    before = read_learner_state(store.conn)
    initial_ids = {row[0] for row in store.conn.execute("SELECT id FROM units")}
    window = MainWindow(store, db_path, generator=generate_unit if replay is None else lambda *_a, **_kw: replay)
    window.resize(800, 620)
    window.show()

    def dialog_run(*, capture_form=False):
        problem = []

        def fill():
            form = window.findChild(CreateUnitDialog)
            _, submitted, level = CASES[case]
            form.input.setPlainText(submitted)
            form.level.setCurrentText(level)
            if capture_form:
                capture(output, "create", form)
            form.create.click()

            def check_error():
                if not form.isVisible():
                    return
                if form.result is None and form.unit_id is None:
                    problem.append(form.status.text())
                    form.reject()
                elif not form.cancelled.is_set():
                    QTimer.singleShot(200, check_error)

            QTimer.singleShot(200, check_error)

        QTimer.singleShot(0, fill)
        window.home.findChild(QPushButton, "createUnit").click()
        window.activateWindow()
        app.processEvents()
        if problem:
            raise RuntimeError(problem[0])

    dialog_run(capture_form=True)
    created = list({row[0] for row in store.conn.execute("SELECT id FROM units")} - initial_ids)
    assert len(created) == 1
    uid = created[0]
    assert read_learner_state(store.conn) == before
    def open_from_home():
        button = next(b for b in window.home.buttons if b.property("unitId") == uid)
        window.home.scroll.ensureWidgetVisible(button)
        return button

    open_from_home()
    # Hide personal catalog rows in the shareable capture, not in the database.
    for shelf in window.home.shelves:
        if shelf.heading.text() in ("Continue Learning", "Recommended Next"):
            shelf.hide()
    open_from_home()
    capture(output, "catalog", window)
    window.home.refresh()
    button = open_from_home()
    QTest.keyClick(button, Qt.Key_Return)
    review = window.review
    assert review.item.kind == ItemKind.NEW
    capture(output, "learn", window)
    review.study_continue.click()
    assert review.item.kind == ItemKind.RECALL
    review.input.setText(review.item.answer.split(" / ")[0])
    QTest.keyClick(review.input, Qt.Key_Return)
    QTest.keyClick(review, Qt.Key_Return)
    assert review.item.kind == ItemKind.EXAMPLE
    checkpoint = review.item
    window.close()
    store.conn.close()

    store, _ = open_store(db_path, default_curriculum_dir())
    store.clock = lambda: now
    window = MainWindow(store, db_path)  # No provider on restart.
    window.resize(800, 620)
    window.show()
    window.activateWindow()
    app.processEvents()
    QTest.keyClick(open_from_home(), Qt.Key_Return)
    review = window.review
    assert review.item is not None, "Catalog keyboard activation did not open the resumed review."
    assert (review.item.kind, review.item.card, review.item.direction) == (
        checkpoint.kind, checkpoint.card, checkpoint.direction
    ), (review.item.kind, review.item.card.id, checkpoint.kind, checkpoint.card.id)
    now += 180
    review.input.setText(review.item.answer)
    QTest.keyClick(review.input, Qt.Key_Return)
    QTest.keyClick(review, Qt.Key_Return)
    assert review.item.scheduled and review.item.card == checkpoint.card
    review.input.setText(review.item.answer.split(" / ")[0])
    QTest.keyClick(review.input, Qt.Key_Return)
    assert store.conn.execute("SELECT COUNT(*) FROM review_log WHERE card_id=? AND result='good'",
                              (checkpoint.card.id,)).fetchone()[0] == 1

    def reveal():
        dialog = window.findChild(ProductionDialog)
        dialog.reveal.click()
        try:
            capture(output, "independent-task", dialog)
        finally:
            dialog.accept()

    before_task = list(store.conn.iterdump())
    QTimer.singleShot(0, reveal)
    review.production.click()
    assert list(store.conn.iterdump()) == before_task

    # Go Home and reimport the exact payload via the normal UI, even after review.
    unit = json.loads(store.conn.execute("SELECT payload FROM generated_units WHERE unit_id=?", (uid,)).fetchone()[0])
    baseline = read_learner_state(store.conn)
    # A generated scheduled review updates the global day's normal counters, not existing history.
    assert {k: v for k, v in baseline.items() if k != "days"} == {k: v for k, v in before.items() if k != "days"}
    window.generator = lambda *_a, **_kw: unit
    window.home.can_create = True
    window.show_screen(window.home)
    before_duplicate = list(store.conn.iterdump())
    dialog_run()
    assert list(store.conn.iterdump()) == before_duplicate
    assert read_learner_state(store.conn) == baseline
    window.close()
    store.conn.close()
    (output / "unit.json").write_text(json.dumps(unit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Verified: read-only SQLite snapshot; baseline row counts", {k: len(v) for k, v in before.items()})
    print("Verified: import → catalog → Learn → Recall → restart → FSRS Good → reveal; identical reimport is a no-op.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Existing database to open read-only and copy.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", default="dev-appointment", choices=CASES)
    parser.add_argument("--replay", type=Path, help="Validated lesson JSON from a prior trial, instead of live Codex.")
    args = parser.parse_args()
    if args.replay is None and CASES[args.case][0] != "topic":
        parser.error("Live generation accepts topic cases only; use --replay to open an excerpt-based unit.")
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="daily-dutch-snapshot-") as work:
        snapshot = Path(work) / "snapshot.sqlite3"
        source = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
        copy = sqlite3.connect(snapshot)
        try:
            source.backup(copy)
        finally:
            copy.close()
            source.close()
        replay = json.loads(args.replay.read_text(encoding="utf-8")) if args.replay else None
        walkthrough(snapshot, args.output, args.case, replay)


if __name__ == "__main__":
    main()

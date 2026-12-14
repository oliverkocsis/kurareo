"""Exercise the actual Create, Learn, Recall and restart workflow."""

import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from src.app import open_store
from src.db import connect
from src.generated_units import UnitError, import_unit, load_unit
from src.loader import sync_curriculum
from src.session import ItemKind
from src.transfer import TransferError, export_data, import_data
from src.ui.create_unit import CreateUnitDialog, ProductionDialog
from src.ui.main_window import MainWindow
from src.ui.theme import apply_theme


def appointment(level="B1"):
    rows = [
        ("een afspraak verzetten", "to reschedule an appointment",
         "Ik wil graag mijn afspraak verzetten.", "I’d like to reschedule my appointment."),
        ("het komt niet uit", "it doesn’t work for me",
         "Donderdagmiddag komt me niet uit.", "Thursday afternoon doesn’t work for me."),
        ("een ander tijdstip", "a different time",
         "Is er een ander tijdstip mogelijk?", "Is a different time possible?"),
        ("dat schikt", "that suits me",
         "Vrijdagochtend schikt me wel.", "Friday morning does suit me."),
    ]
    return {
        "version": 1, "level": level, "title": "Rescheduling an appointment",
        "objective": "Politely arrange a different appointment time by phone.",
        "cards": [
            {"id": f"v{i}", "type": "phrase", "dutch": nl, "english": en,
             "example_nl": ex_nl, "example_en": ex_en, "forms": None}
            for i, (nl, en, ex_nl, ex_en) in enumerate(rows, 1)
        ],
        "task": {
            "id": "task", "mode": "speaking", "uses": ["v1", "v2", "v3"],
            "prompt": "Call the dentist. Your appointment is on Monday at eleven, but you have to work. "
                      "Explain the conflict and propose two times that work for you.",
            "criteria": ["Say which appointment you want to move and why.", "Offer two specific times."],
            "sample_nl": "Goedemorgen, ik wil graag mijn afspraak van maandag om elf uur verzetten. "
                         "Maandag komt me niet uit, want dan moet ik werken. Is er een ander tijdstip mogelijk? "
                         "Ik kan dinsdag om drie uur of woensdag om half tien.",
        },
    }


def test_atomic_import_keeps_progress_and_is_idempotent(store, curriculum, clock):
    conn = store.conn
    card = store.next_new_card(store.units_in_order()[0].id)
    store.introduce_card(card.id, clock(), store.today())
    before = list(conn.iterdump())
    invalid = appointment()
    invalid["source"] = "Do not retain."
    with pytest.raises(UnitError):
        import_unit(conn, invalid)
    invalid = appointment()
    invalid["cards"][0]["dutch"] = "Ik ben [naam]"
    with pytest.raises(UnitError, match="fill-in"):
        import_unit(conn, invalid)
    assert list(conn.iterdump()) == before

    conn.executescript("""
        CREATE TEMP TRIGGER fail_card BEFORE INSERT ON cards
        WHEN NEW.position=2 BEGIN SELECT RAISE(ABORT, 'disk write failed'); END;
    """)
    with pytest.raises(sqlite3.IntegrityError):
        import_unit(conn, appointment())
    assert list(conn.iterdump()) == before
    conn.execute("DROP TRIGGER fail_card")

    unit_id, created = import_unit(conn, appointment())
    assert created and load_unit(conn, unit_id) == appointment()
    assert all(row in list(conn.iterdump()) for row in before)
    generated = store.next_new_card(unit_id)
    store.introduce_card(generated.id, clock(), store.today())
    imported = list(conn.iterdump())
    assert import_unit(conn, appointment()) == (unit_id, False)
    assert list(conn.iterdump()) == imported
    sync_curriculum(conn, curriculum, force=True)
    assert store.unit(unit_id)
    assert conn.execute("SELECT COUNT(*) FROM cards WHERE unit_id=? AND retired=0", (unit_id,)).fetchone()[0] == 4


def test_generated_backup_restores_cards_and_progress_and_rolls_back(store, curriculum, clock, tmp_path):
    uid, _ = import_unit(store.conn, appointment())
    card = store.next_new_card(uid)
    store.introduce_card(card.id, clock(), store.today())
    exported = export_data(store.conn)
    restored, _ = open_store(tmp_path / "restored.db", curriculum)
    assert import_data(restored.conn, exported).states == 2
    assert export_data(restored.conn)["review_state"] == exported["review_state"]
    assert load_unit(restored.conn, uid) == appointment()
    before = list(restored.conn.iterdump())
    exported["generated_units"].append(appointment("A2"))
    exported["generated_units"].append({})
    with pytest.raises(TransferError):
        import_data(restored.conn, exported)
    assert list(restored.conn.iterdump()) == before
    restored.conn.close()


def test_concurrent_reimport_cannot_duplicate_or_replace_a_builtin(curriculum, tmp_path):
    path = tmp_path / "concurrent.sqlite3"
    store, _ = open_store(path, curriculum)
    builtin = store.units_in_order()[0]
    lesson = {**appointment(), "title": builtin.title}
    ready = Barrier(2, timeout=5)

    def save():
        conn = connect(path)
        try:
            ready.wait()
            return import_unit(conn, lesson)
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: save(), range(2)))
    assert results[0][0] == results[1][0] != builtin.id
    assert sorted(created for _, created in results) == [False, True]
    assert len(store.units_in_order()) == 4 and store.unit(builtin.id) == builtin
    store.conn.close()


def test_create_open_practise_and_restart(curriculum, clock, tmp_path):
    application = QApplication.instance() or QApplication([])
    apply_theme(application, "light")
    path = tmp_path / "restart.db"
    store, warnings = open_store(path, curriculum)
    assert not warnings
    store.clock = clock
    seen = []

    def fixture(mode, submitted, level, *, cancelled, progress):
        seen.append((mode, submitted, level))
        assert not cancelled.is_set()
        return appointment(level)

    window = MainWindow(store, path, generator=fixture)
    window.show()

    def fill():
        form = window.findChild(CreateUnitDialog)
        form.input.setPlainText("I need to call to reschedule an appointment.")
        QTest.mouseClick(form.create, Qt.LeftButton)

    QTimer.singleShot(0, fill)
    QTest.mouseClick(window.home.findChild(QPushButton, "createUnit"), Qt.LeftButton)
    window.activateWindow()
    application.processEvents()
    assert seen == [("topic", "I need to call to reschedule an appointment.", "B1")]
    button = next(b for b in window.home.buttons if b.accessibleName() == "Open Rescheduling an appointment")
    QTest.keyClick(button, Qt.Key_Return)
    review = window.review
    assert review.item.kind == ItemKind.NEW
    assert review.objective.isVisible()
    QTest.keyClick(review, Qt.Key_Return)
    assert review.item.kind == ItemKind.RECALL
    review.input.setText(review.item.answer)
    QTest.keyClick(review.input, Qt.Key_Return)
    QTest.keyClick(review, Qt.Key_Return)
    assert review.item.kind == ItemKind.EXAMPLE
    card_id = review.item.card.id
    assert store.conn.execute("SELECT count(*) FROM review_log").fetchone()[0] == 0
    window.close()
    store.conn.close()

    store, _ = open_store(path, curriculum)
    store.clock = clock
    window = MainWindow(store, path)  # No provider of any kind.
    window.show()
    window.activateWindow()
    application.processEvents()
    review = window.review
    button = next(b for b in window.home.buttons if b.accessibleName() == "Resume Rescheduling an appointment")
    QTest.keyClick(button, Qt.Key_Return)
    assert review.item.kind == ItemKind.EXAMPLE and review.item.card.id == card_id
    clock.advance(180)
    review.input.setText(review.item.answer)
    QTest.keyClick(review.input, Qt.Key_Return)
    QTest.keyClick(review, Qt.Key_Return)
    assert review.item.scheduled and review.item.card.id == card_id
    review.input.setText(review.item.answer)
    QTest.keyClick(review.input, Qt.Key_Return)
    assert store.conn.execute("SELECT card_id, result FROM review_log").fetchone()[:] == (card_id, "good")

    def reveal():
        dialog = window.findChild(ProductionDialog)
        assert not dialog.feedback.isVisible()
        QTest.mouseClick(dialog.reveal, Qt.LeftButton)
        assert "One possible response" in dialog.feedback.text() and dialog.feedback.isVisible()
        dialog.accept()

    before = list(store.conn.iterdump())
    QTimer.singleShot(0, reveal)
    QTest.mouseClick(review.production, Qt.LeftButton)
    assert list(store.conn.iterdump()) == before
    window.close()
    store.conn.close()


def test_long_independent_sample_can_be_scrolled_to_end():
    application = QApplication.instance() or QApplication([])
    unit = appointment()
    unit["task"]["prompt"] = ("Explain what you would change and offer an alternative. " * 5).strip()
    unit["task"]["criteria"] = [
        "State your choice and give a specific reason. Explain which part of the original plan no longer works.",
        "Give a full alternative, including a date and a time. Make it clear that this is a suggestion.",
        "Acknowledge the other person's constraints. Leave room for them to offer something different.",
        "End by repeating what you agreed so that both people have the same understanding of the new plan.",
    ]
    unit["task"]["sample_nl"] = ("Ik wil graag mijn afspraak verzetten, omdat ik moet werken. " * 7).strip()
    dialog = ProductionDialog(unit)
    dialog.resize(420, 290)
    dialog.show()
    dialog.reveal.click()
    application.processEvents()
    scrollbar = dialog.scroll.verticalScrollBar()
    assert scrollbar.maximum() > 0
    assert dialog.feedback.height() >= dialog.feedback.heightForWidth(dialog.feedback.width())
    scrollbar.setValue(scrollbar.maximum())
    application.processEvents()
    feedback_bottom = dialog.feedback.mapTo(dialog.scroll.viewport(), dialog.feedback.rect().bottomLeft())
    assert feedback_bottom.y() < dialog.scroll.viewport().height()
    dialog.close()


def test_cancel_after_start_cannot_import_even_if_provider_returns_success(store):
    application = QApplication.instance() or QApplication([])
    before = list(store.conn.iterdump())

    def slow_fixture(_mode, _submitted, level, *, cancelled, progress):
        assert cancelled.wait(2)
        return appointment(level)

    dialog = CreateUnitDialog(store.conn, slow_fixture)

    def fill_then_cancel():
        dialog.input.setPlainText("Reschedule an appointment")
        QTest.mouseClick(dialog.create, Qt.LeftButton)
        QTest.mouseClick(dialog.cancel_button, Qt.LeftButton)

    QTimer.singleShot(0, fill_then_cancel)
    assert dialog.exec() == CreateUnitDialog.Rejected
    application.processEvents()
    assert list(store.conn.iterdump()) == before

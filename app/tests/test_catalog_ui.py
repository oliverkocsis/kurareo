"""Walk the real Qt screens without using the learner's database."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from src.app import open_store
from src.paths import default_curriculum_dir
from src.ui.main_window import MainWindow
from src.ui.theme import apply_theme


@pytest.fixture(scope="module")
def application():
    return QApplication.instance() or QApplication([])


def test_open_a_builtin_shelf_card_by_keyboard(application, tmp_path):
    path = tmp_path / "practice.sqlite3"
    store, warnings = open_store(path, default_curriculum_dir())
    assert not warnings
    apply_theme(application, "light")
    window = MainWindow(store, path)
    window.resize(720, 560)
    window.show()
    application.processEvents()

    assert len(window.home.buttons) == len(store.units_in_order()) == 13
    target = next(b for b in window.home.buttons if b.accessibleName() == "Open Environment and travel")
    # Walk forward from Home's initial button; focus must scroll the target into view.
    for _ in window.home.buttons:
        if target.hasFocus():
            break
        QTest.keyClick(application.focusWidget(), Qt.Key_Tab)
        application.processEvents()
    assert target.hasFocus()
    assert window.home.scroll.verticalScrollBar().value() > 0
    QTest.keyClick(target, Qt.Key_Return)
    assert window.stack.currentWidget() is window.review
    assert window.review.session.focus.title == "Environment and travel"
    assert window.review.item.card.unit_id == window.review.session.focus.id
    QTest.keyClick(window.review, Qt.Key_Escape)
    assert window.stack.currentWidget() is window.home
    window.close()
    store.conn.close()


def test_returning_learner_can_resume_review_hide_and_find_other_units(application, tmp_path):
    path = tmp_path / "practice.sqlite3"
    store, warnings = open_store(path, default_curriculum_dir())
    assert not warnings
    units = store.units_in_order()
    # Crowded personalized shelves, plus a long title with a long unbroken word.
    title = "Making arrangements with the woningbouwvereniging and our new neighbours"
    with store.conn:
        store.conn.execute("UPDATE units SET title = ? WHERE id = ?", (title, units[6].id))
    for index, unit in enumerate(units[:9]):
        store.introduce_card(store.next_new_card(unit.id).id, store.clock() - (index + 1) * 1800, store.today())
    apply_theme(application, "dark")
    window = MainWindow(store, path)
    window.resize(720, 560)
    window.show()
    application.processEvents()

    def find(name):
        return next(b for b in window.home.buttons if b.accessibleName() == name)

    def visit(name):
        button = find(name)
        button.setFocus()
        application.processEvents()
        assert button.hasFocus()
        QTest.keyClick(button, Qt.Key_Space)
        application.processEvents()

    first_due = units[8]
    visit(f"Practise {first_due.title}")
    assert window.review.item.scheduled
    pending = window.review.item
    QTest.keyClick(window.review, Qt.Key_Escape)
    application.processEvents()
    visit(f"Resume {first_due.title}")
    assert (window.review.item.card, window.review.item.direction) == (pending.card, pending.direction)
    window.review.input.setText(pending.answer)
    QTest.keyClick(window.review.input, Qt.Key_Return)
    assert store.conn.execute("SELECT COUNT(*) FROM review_log").fetchone()[0] == 1
    # Leaving on saved feedback must not submit the same direction again.
    QTest.keyClick(window.review, Qt.Key_Escape)
    application.processEvents()
    visit(f"Resume {first_due.title}")
    assert (window.review.item.card, window.review.item.direction) != (pending.card, pending.direction)
    QTest.keyClick(window.review, Qt.Key_Escape)
    application.processEvents()
    visit(f"Hide {first_due.title} from Continue Learning")
    assert not any(b.accessibleName() == f"Resume {first_due.title}" for b in window.home.buttons)
    assert find(f"Practise {first_due.title}") and find(f"Open {first_due.title}")
    browse = next(b for b in window.home.findChildren(QPushButton) if b.text() == "Browse units")
    browse.setFocus()
    QTest.keyClick(browse, Qt.Key_Space)
    application.processEvents()
    assert application.focusWidget().accessibleName().startswith("Open ")
    long_card = find(f"Open {title}")
    assert long_card.width() <= window.home.scroll.viewport().width() // 3
    visit("Open Speaking naturally")  # not due or in progress
    assert window.review.item.card.unit_id == units[-1].id
    window.close()
    store.conn.close()

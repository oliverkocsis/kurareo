"""Keyboard smoke test through the same Qt window used by the desktop launcher."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel

from src.app import open_store
from src.lesson_content import load_lessons
from src.ui.main_window import MainWindow
from src.ui.theme import apply_theme

from .test_guided import CURRICULUM


@pytest.fixture(scope="module")
def qt_app():
    app = QApplication.instance() or QApplication(["daily-dutch-test", "-platform", "offscreen"])
    yield app


def test_guided_and_vocabulary_keyboard_flow(tmp_path, qt_app, clock):
    db = tmp_path / "qt.sqlite3"

    def open_window():
        store, warnings = open_store(db, CURRICULUM)
        assert not warnings
        store.clock = clock
        catalog = load_lessons(store.conn, CURRICULUM)
        assert not catalog.warnings
        apply_theme(qt_app, "light")
        window = MainWindow(store, db, catalog)
        window.resize(720, 560)
        window.show()
        window.activateWindow()
        qt_app.processEvents()
        return window

    def close_window(window):
        window.close()
        qt_app.processEvents()
        window.store.conn.close()
        window.deleteLater()

    def key(code, modifier=Qt.NoModifier):
        target = qt_app.focusWidget()
        assert target is not None
        QTest.keyClick(target, code, modifier)
        qt_app.processEvents()

    def start_guided(window):
        window.home.practice.setFocus()
        key(Qt.Key_Tab, Qt.ShiftModifier)
        assert window.home.guided.hasFocus()
        key(Qt.Key_Return)
        assert window.stack.currentWidget() is window.guided

    window = open_window()
    try:
        # Legacy Home/Enter still starts vocabulary, and its batch survives reopening.
        window.home.practice.setFocus()
        key(Qt.Key_Return)
        assert window.stack.currentWidget() is window.review
        card = window.review.item.card.id
        key(Qt.Key_Return)
        key(Qt.Key_Escape)
        batch = window.store.batch()
        assert batch[0].card.id == card and batch[0].introduced
        close_window(window)
        clock.advance(180)
        window = open_window()
        assert window.store.batch() == batch

        for lesson_number in range(1, 4):
            start_guided(window)
            visited = set()
            while window.stack.currentWidget() is window.guided:
                screen = window.guided
                step = screen.step
                if step.phase not in visited:
                    visited.add(step.phase)
                    key(Qt.Key_Escape)
                    assert window.stack.currentWidget() is window.home
                    start_guided(window)
                    assert screen.step == step
                if screen.attempt or not step.answerable:
                    if step.kind == "feedback":
                        captions = [widget.text() for widget in screen.scroll.widget().findChildren(QLabel)]
                        assert "Voorbeeldantwoord" in captions
                        assert any("Bericht voor de test" in caption for caption in captions)
                    key(Qt.Key_Return)
                    continue
                if step.kind == "choice":
                    assert screen.choices.button(1).hasFocus(), (qt_app.focusWidget(), screen.choices.button(1).focusPolicy())
                    key(Qt.Key_Space)
                    for _ in range(step.data["correct_option"] - 1):
                        key(Qt.Key_Down)
                    assert screen.choices.checkedId() == step.data["correct_option"]
                    key(Qt.Key_Return)
                elif step.kind == "free_response":
                    assert not any(
                        "Voorbeeldantwoord" in widget.text()
                        for widget in screen.scroll.widget().findChildren(QLabel)
                    )
                    assert screen.editor.hasFocus()
                    QTest.keyClicks(screen.editor, "Bericht voor de test.")
                    key(Qt.Key_Return)
                    assert screen.editor.toPlainText().endswith("\n")
                    if lesson_number == 1:
                        close_window(window)
                        window = open_window()
                        start_guided(window)
                        screen = window.guided
                        assert screen.step == step
                        assert screen.editor.toPlainText() == "Bericht voor de test.\n"
                    key(Qt.Key_Return, Qt.ControlModifier)
                else:
                    if step.kind == "recall":
                        answer = screen.session.recall_item(step).answer
                    else:
                        answer = step.data["accepted_answers"][0]
                    assert screen.editor.hasFocus()
                    QTest.keyClicks(screen.editor, answer)
                    key(Qt.Key_Return)
            assert visited == {"recall", "understand", "practice", "apply", "feedback"}
        assert "afgerond" in window.home.lesson_title.text()
        assert not window.home.guided.isVisible()
        key(Qt.Key_2, Qt.ControlModifier)
        assert window.curriculum.guided_list.count() == 3
        assert all("Afgerond" in window.curriculum.guided_list.item(i).text() for i in range(3))
    finally:
        close_window(window)

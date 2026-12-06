"""Main window: navigation between Home, Curriculum, Settings and the Review session."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QFileDialog, QFrame, QHBoxLayout, QMainWindow, QMessageBox,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from .. import APP_NAME
from ..lesson_content import LessonCatalog
from ..settings import Settings
from ..store import Store
from ..transfer import TransferError, export_to_file, import_from_file
from .curriculum import CurriculumScreen
from .guided_lesson import GuidedLessonScreen
from .home import HomeScreen
from .review import ReviewScreen
from .settings_page import SettingsScreen
from .theme import apply_theme


class MainWindow(QMainWindow):
    def __init__(self, store: Store, db_path: Path, lessons: LessonCatalog | None = None):
        super().__init__()
        self.store = store
        self.db_path = db_path
        self.setWindowTitle(APP_NAME)
        self.resize(980, 720)
        self.setMinimumSize(720, 560)

        lessons = lessons or LessonCatalog()
        self.home = HomeScreen(store, lessons=lessons)
        self.review = ReviewScreen(store)
        self.guided = GuidedLessonScreen(store, lessons)
        self.curriculum = CurriculumScreen(store, lessons=lessons)
        self.settings = SettingsScreen(store)
        self.settings.set_db_path(str(db_path))

        self.stack = QStackedWidget()
        for screen in (self.home, self.review, self.guided, self.curriculum, self.settings):
            self.stack.addWidget(screen)

        self.navbar = QFrame()
        self.navbar.setObjectName("navbar")
        nav = QHBoxLayout(self.navbar)
        nav.setContentsMargins(24, 4, 24, 4)
        self.nav_group = QButtonGroup(self)
        self.nav_buttons = {}
        for name, screen, key in (("Home", self.home, "Ctrl+1"), ("Curriculum", self.curriculum, "Ctrl+2"),
                                  ("Settings", self.settings, "Ctrl+,")):
            btn = QPushButton(name)
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setToolTip(QKeySequence(key).toString(QKeySequence.NativeText))
            btn.clicked.connect(lambda _=False, s=screen: self.show_screen(s))
            self.nav_group.addButton(btn)
            nav.addWidget(btn)
            self.nav_buttons[screen] = btn
            action = QAction(self)
            action.setShortcut(QKeySequence(key))
            action.triggered.connect(lambda _=False, s=screen: self.show_screen(s))
            self.addAction(action)
        nav.addStretch(1)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.navbar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self._build_menu()
        self.home.practice_requested.connect(self.start_practice)
        self.home.guided_requested.connect(self.start_guided)
        self.review.finished.connect(lambda: self.show_screen(self.home))
        self.guided.finished.connect(lambda: self.show_screen(self.home))
        self.settings.changed.connect(self._settings_changed)
        self.settings.export_requested.connect(self.export_data)
        self.settings.import_requested.connect(self.import_data)

        hints = QApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            hints.colorSchemeChanged.connect(self._system_theme_changed)

        self.show_screen(self.home)

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        export_action = file_menu.addAction("Export data…")
        export_action.triggered.connect(self.export_data)
        import_action = file_menu.addAction("Import data…")
        import_action.triggered.connect(self.import_data)
        file_menu.addSeparator()
        quit_action = file_menu.addAction("Quit")
        quit_action.setShortcut(QKeySequence.Quit)
        quit_action.setMenuRole(QAction.QuitRole)
        quit_action.triggered.connect(self.close)

    # ---------------------------------------------------------------- screens
    def show_screen(self, screen: QWidget) -> None:
        if self.stack.currentWidget() is self.review and screen is not self.review and self.review.session:
            self.review.stop()
        if self.stack.currentWidget() is self.guided and screen is not self.guided:
            self.guided.stop()
        if hasattr(screen, "refresh"):
            screen.refresh()
        self.stack.setCurrentWidget(screen)
        self.navbar.setVisible(screen not in (self.review, self.guided))
        if screen in self.nav_buttons:
            self.nav_buttons[screen].setChecked(True)
        if screen is self.home:
            self.home.practice.setFocus()

    def start_practice(self) -> None:
        if self.stack.currentWidget() is not self.home:
            return
        self.show_screen(self.review)
        self.review.start()

    def start_guided(self) -> None:
        if self.stack.currentWidget() is self.home:
            self.show_screen(self.guided)
            if not self.guided.start():
                self.show_screen(self.home)

    def _settings_changed(self, settings: Settings) -> None:
        apply_theme(QApplication.instance(), settings.theme)

    def _system_theme_changed(self, *_args) -> None:
        if self.store.settings.theme == "system":
            apply_theme(QApplication.instance(), "system")

    # ------------------------------------------------------------ import/export
    def export_data(self) -> None:
        default = str(Path.home() / "daily-dutch-export.json")
        path, _ = QFileDialog.getSaveFileName(self, "Export data", default, "JSON files (*.json)")
        if not path:
            return
        try:
            export_to_file(self.store.conn, Path(path))
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Export complete", f"Your progress was saved to\n{path}")

    def import_data(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import data", str(Path.home()), "JSON files (*.json)")
        if not path:
            return
        answer = QMessageBox.question(
            self, "Replace your progress?",
            "Importing replaces vocabulary and lesson progress, history and settings with the "
            "contents of the file. Export first if you want to keep a copy.",
            QMessageBox.Cancel | QMessageBox.Yes, QMessageBox.Cancel,
        )
        if answer != QMessageBox.Yes:
            return
        self.show_screen(self.home)
        try:
            report = import_from_file(self.store.conn, Path(path))
        except TransferError as exc:
            QMessageBox.warning(self, "Import failed", str(exc))
            return
        apply_theme(QApplication.instance(), self.store.reload_settings().theme)
        skipped = f"\n{report.skipped} entries for unknown cards were skipped." if report.skipped else ""
        QMessageBox.information(
            self, "Import complete",
            f"Imported {report.states} review states, {report.logs} reviews, {report.days} days, "
            f"{report.lessons} lesson sessions and {report.attempts} lesson answers.{skipped}",
        )
        self.show_screen(self.home)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self.review.session:
            self.review.stop()
        self.guided.stop()
        super().closeEvent(event)

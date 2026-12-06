"""Home screen: today's focus unit, due count, time practised, Practice button."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QPushButton, QVBoxLayout, QWidget

from ..focus import current_focus
from ..guided import GUIDED_MINUTES, PHASES, next_lesson
from ..lesson_content import LessonCatalog
from ..store import Store
from .widgets import card_frame, label


class HomeScreen(QWidget):
    practice_requested = Signal()
    guided_requested = Signal()

    def __init__(self, store: Store, parent=None, *, lessons: LessonCatalog | None = None):
        super().__init__(parent)
        self.store = store
        self.lessons = lessons or LessonCatalog()

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 28, 40, 28)
        root.setSpacing(14)

        self.greeting = label("Today", "h1")
        root.addWidget(self.greeting)

        lesson_frame, lesson_box = card_frame()
        lesson_header = QHBoxLayout()
        lesson_header.addWidget(label("Begeleide les", "h2"))
        lesson_header.addStretch()
        lesson_header.addWidget(label(f"Ongeveer {GUIDED_MINUTES} min", "muted"))
        self.guided = QPushButton("Start de les")
        self.guided.setMinimumHeight(34)
        self.guided.clicked.connect(self.guided_requested)
        lesson_header.addWidget(self.guided)
        lesson_box.addLayout(lesson_header)
        self.lesson_title = label("", wrap=True)
        self.lesson_detail = label("", "muted", wrap=True)
        lesson_box.addWidget(self.lesson_title)
        lesson_box.addWidget(self.lesson_detail)
        root.addWidget(lesson_frame)

        focus_frame, focus_box = card_frame()
        focus_box.addWidget(label("Focus unit", "muted"))
        self.focus_title = label("", "h2", wrap=True)
        self.focus_detail = label("", "muted", wrap=True)
        self.focus_bar = QProgressBar()
        self.focus_bar.setTextVisible(False)
        focus_box.addWidget(self.focus_title)
        focus_box.addWidget(self.focus_detail)
        focus_box.addWidget(self.focus_bar)
        root.addWidget(focus_frame)

        stats = QHBoxLayout()
        stats.setSpacing(18)
        self.due_value, due_frame = self._stat("Due for review")
        self.new_value, new_frame = self._stat("New cards today")
        self.time_value, time_frame = self._stat("Practised today")
        self.goal_bar = QProgressBar()
        self.goal_bar.setTextVisible(False)
        time_frame.layout().addWidget(self.goal_bar)
        for frame in (due_frame, new_frame, time_frame):
            stats.addWidget(frame, 1)
        root.addLayout(stats)

        root.addStretch(1)
        self.practice = QPushButton("Practice vocabulary")
        self.practice.setObjectName("primary")
        self.practice.setDefault(True)
        self.practice.setCursor(Qt.PointingHandCursor)
        self.practice.clicked.connect(self.practice_requested)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.practice)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(2)

        for key in (Qt.Key_Return, Qt.Key_Enter):
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(self._enter)

    def _enter(self) -> None:
        if self.guided.hasFocus():
            self.guided_requested.emit()
        else:
            self.practice_requested.emit()

    def _stat(self, caption: str):
        frame, box = card_frame()
        box.addWidget(label(caption, "muted"))
        value = label("", "stat")
        box.addWidget(value)
        return value, frame

    def refresh(self) -> None:
        store = self.store
        now = store.clock()
        today = store.today(now)
        settings = store.settings
        daily = store.daily(today)

        guided = next_lesson(store, self.lessons)
        if guided.lesson is None:
            messages = {
                "missing": "De opgeslagen lesversie is niet beschikbaar.",
                "empty": "Er zijn nog geen goedgekeurde lessen beschikbaar.",
                "complete": "Je hebt alle beschikbare lessen afgerond.",
            }
            self.lesson_title.setText(messages[guided.status])
            self.lesson_detail.hide()
            self.guided.hide()
        else:
            lesson = guided.lesson
            title = lesson.title if lesson.status == "approved" else f"{lesson.title} · concept"
            self.lesson_title.setText(title)
            phase = ""
            if guided.status == "resume":
                index = list(PHASES).index(guided.phase) + 1
                phase = f"\n{PHASES[guided.phase]}  ·  {index} / {len(PHASES)}"
            self.lesson_detail.setText(lesson.objective + phase)
            self.lesson_detail.show()
            self.guided.setText("Hervat de les" if guided.status == "resume" else "Start de les")
            self.guided.show()

        focus = current_focus(store, today, persist=False)
        if focus is None:
            if not store.active_level_keys():
                self.focus_title.setText("No active levels")
                self.focus_detail.setText("Turn on a level in Settings to get new cards.")
            else:
                self.focus_title.setText("Every card has been introduced")
                self.focus_detail.setText("Reviews continue as cards come due.")
            self.focus_bar.hide()
        else:
            progress = next((p for p in store.unit_progress() if p.unit.id == focus.id), None)
            self.focus_title.setText(f"{focus.title}")
            if progress:
                self.focus_detail.setText(
                    f"{focus.level} · unit {focus.position + 1} · "
                    f"{progress.introduced} of {progress.total} cards introduced"
                )
                self.focus_bar.setRange(0, max(1, progress.total))
                self.focus_bar.setValue(progress.introduced)
                self.focus_bar.show()

        self.due_value.setText(str(store.due_count(now)))
        self.new_value.setText(str(daily.new_cards_added))
        minutes = daily.seconds_active // 60
        goal = settings.daily_goal_minutes
        self.time_value.setText(f"{minutes} / {goal} min")
        self.goal_bar.setRange(0, goal * 60)
        self.goal_bar.setValue(min(goal * 60, daily.seconds_active))
        self.practice.setFocus()

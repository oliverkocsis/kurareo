"""Home screen: today's focus unit, due count, time practised, Practice button."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QProgressBar, QPushButton, QVBoxLayout, QWidget

from ..focus import current_focus
from ..store import Store
from .widgets import card_frame, label


class HomeScreen(QWidget):
    practice_requested = Signal()

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 32, 40, 32)
        root.setSpacing(18)

        self.greeting = label("Today", "h1")
        root.addWidget(self.greeting)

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
        self.practice = QPushButton("Practice")
        self.practice.setObjectName("primary")
        self.practice.setDefault(True)
        self.practice.setCursor(Qt.PointingHandCursor)
        self.practice.clicked.connect(self.practice_requested)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self.practice)
        row.addStretch(1)
        root.addLayout(row)
        self.hint = label("Press Enter to start. Stop whenever you like.", "muted")
        self.hint.setAlignment(Qt.AlignCenter)
        root.addWidget(self.hint)
        root.addStretch(2)

        for key in (Qt.Key_Return, Qt.Key_Enter):
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(self.practice_requested)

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
        limit = settings.new_cards_per_day
        self.new_value.setText(
            f"{daily.new_cards_added} / {limit}" if limit is not None else str(daily.new_cards_added)
        )
        minutes = daily.seconds_active // 60
        goal = settings.daily_goal_minutes
        if goal:
            self.time_value.setText(f"{minutes} / {goal} min")
            self.goal_bar.setRange(0, goal * 60)
            self.goal_bar.setValue(min(goal * 60, daily.seconds_active))
            self.goal_bar.show()
        else:
            self.time_value.setText(f"{minutes} min")
            self.goal_bar.hide()
        self.practice.setFocus()

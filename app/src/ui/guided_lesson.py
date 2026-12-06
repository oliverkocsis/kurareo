"""Qt presentation for the offline, reading-based guided lesson."""

from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QHBoxLayout, QInputDialog, QLineEdit, QPlainTextEdit,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QVBoxLayout, QWidget,
)

from ..guided import GUIDED_MINUTES, PHASES, GuidedSession, Step
from ..lesson_content import LessonCatalog
from ..store import Store
from .review import FLUSH_EVERY_SECONDS, IDLE_AFTER_SECONDS
from .widgets import ActivityWatcher, card_frame, format_minutes, label

RESULTS = {
    "correct": "Goed.",
    "almost": "Bijna goed.",
    "wrong": "Bekijk het antwoord.",
    "skipped": "Overgeslagen.",
}


class GuidedLessonScreen(QWidget):
    finished = Signal()

    def __init__(self, store: Store, catalog: LessonCatalog):
        super().__init__()
        self.store = store
        self.catalog = catalog
        self.session: GuidedSession | None = None
        self.step: Step | None = None
        self._pending_seconds = 0
        self._pending_date = ""
        self._watcher = ActivityWatcher(self)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 18, 32, 24)
        top = QHBoxLayout()
        back = QPushButton("Pauzeren (Esc)")
        back.clicked.connect(self.finished)
        self.time_label = label("", "muted")
        top.addWidget(back)
        top.addStretch()
        top.addWidget(self.time_label)
        layout.addLayout(top)
        self.title = label("", "h1", wrap=True)
        layout.addWidget(self.title)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(PHASES))
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.phase = label("", "muted")
        layout.addWidget(self.phase)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        layout.addWidget(self.scroll, 1)
        footer = QHBoxLayout()
        self.skip = QPushButton("Overslaan…")
        self.skip.clicked.connect(self._skip)
        self.action = QPushButton("Verder")
        self.action.setObjectName("primary")
        self.action.clicked.connect(self._accept)
        footer.addWidget(self.skip)
        footer.addStretch()
        footer.addWidget(self.action)
        layout.addLayout(footer)

        for key, handler in (("Escape", self.finished.emit), ("Ctrl+Return", self._accept),
                             ("Return", self._enter), ("Enter", self._enter)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(handler)

    def start(self) -> bool:
        self.session = GuidedSession.start(self.store, self.catalog)
        if self.session is None:
            return False
        QApplication.instance().installEventFilter(self._watcher)
        self._watcher.last = time.monotonic()
        self._timer.start(1000)
        self._update_time()
        self._render()
        return True

    def stop(self) -> None:
        if self.session is None:
            return
        self._timer.stop()
        QApplication.instance().removeEventFilter(self._watcher)
        self._flush_time()
        self.session = None
        self.step = None

    def _tick(self) -> None:
        date = self.store.today()
        if date != self._pending_date:
            self._flush_time()
            self._pending_date = date
        if QApplication.applicationState() == Qt.ApplicationActive:
            if time.monotonic() - self._watcher.last < IDLE_AFTER_SECONDS:
                self._pending_seconds += 1
        if self._pending_seconds >= FLUSH_EVERY_SECONDS:
            self._flush_time()
        self._update_time()

    def _flush_time(self) -> None:
        if self._pending_seconds:
            self.store.add_active_seconds(self._pending_date, self._pending_seconds)
            self._pending_seconds = 0

    def _update_time(self) -> None:
        today = self.store.today()
        pending = self._pending_seconds if today == self._pending_date else 0
        seconds = self.store.daily(today).seconds_active + pending
        self.time_label.setText(f"Vandaag  {format_minutes(seconds)}  ·  Lesdoel {GUIDED_MINUTES} min")

    def _render(self) -> None:
        row = self.session.state()
        self.step = self.session.step(row)
        if self.step is None:
            self.finished.emit()
            return
        old = self.scroll.takeWidget()
        if old is not None:
            old.hide()
            old.deleteLater()
        pane = QWidget()
        self.body = QVBoxLayout(pane)
        self.body.setContentsMargins(0, 0, 10, 0)
        self.body.setSpacing(12)
        self.editor = None
        self.choices = None
        self.attempt = self.session.attempt(self.step) if self.step.answerable else None
        lesson = self.session.lesson
        title = lesson.title if lesson.status == "approved" else f"{lesson.title} · concept"
        self.title.setText(title)
        phase_number = list(PHASES).index(self.step.phase) + 1
        self.progress.setValue(phase_number)
        self.phase.setText(f"{PHASES[self.step.phase]}  ·  {phase_number} / {len(PHASES)}")
        self.skip.setVisible(self.step.answerable and self.attempt is None)
        self.action.setText("Verder")
        self.action.setEnabled(True)
        self._shown_at = time.monotonic()

        if self.step.kind == "feedback":
            self._feedback()
        elif self.step.id == "recall.empty":
            self.body.addWidget(label("Er staan geen woorden klaar om te herhalen.", wrap=True))
        elif self.step.answerable:
            self._question(row)
        if self.step.phase == "understand":
            self._panel("Lees de tekst", lesson.body["content"]["text_nl"])
        self.body.addStretch()
        self.scroll.setWidget(pane)
        if self.choices is not None:
            (self.choices.checkedButton() or self.choices.button(1)).setFocus()
        else:
            (self.editor or self.action).setFocus()

    def _panel(self, heading: str, content: str) -> None:
        frame, box = card_frame()
        box.addWidget(label(heading, "h2", wrap=True))
        text = label(content, wrap=True)
        text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(text)
        self.body.addWidget(frame)

    def _question(self, row) -> None:
        step = self.step
        if step.kind == "recall":
            item = self.session.recall_item(step)
            if item is None:
                self.body.addWidget(label("Deze kaart ontbreekt. Sla de vraag over om verder te gaan.", wrap=True))
                self.action.setEnabled(self.attempt is not None)
                return
            direction = "Vertaal naar het Nederlands." if item.direction == "en_nl" else "Vertaal naar het Engels."
            self.body.addWidget(label(direction, "muted"))
            prompt = item.prompt
        else:
            prompt = step.data["prompt_nl"]
        self.body.addWidget(label(prompt, "h2", wrap=True))

        if self.attempt:
            outcome = self.attempt["result"]
            text = self.attempt["skip_reason"] if outcome == "skipped" else self.session.explanation(step)
            self._panel(RESULTS[outcome], text)
            return
        if step.kind == "choice":
            self.choices = QButtonGroup(self.body.parentWidget())
            for index, option in enumerate(step.data["options_nl"], 1):
                button = QRadioButton(option)
                self.body.addWidget(button)
                self.choices.addButton(button, index)
                button.setChecked(row["draft"] == str(index))
            self.choices.idToggled.connect(lambda index, checked: checked and self._save(step, str(index)))
        elif step.kind == "free_response":
            self.editor = QPlainTextEdit()
            self.editor.setPlaceholderText("Schrijf je antwoord.")
            self.editor.setMinimumHeight(110)
            self.editor.setPlainText(row["draft"])
            self.editor.textChanged.connect(lambda: self._save(step, self.editor.toPlainText()))
        else:
            if step.kind == "cloze":
                grammar = self.session.lesson.body["items"][self.session.lesson.body["primary_grammar_id"]]
                self.body.addWidget(label(grammar["rule_nl"], "muted", wrap=True))
            self.editor = QLineEdit(row["draft"])
            self.editor.setPlaceholderText("Typ je antwoord.")
            self.editor.textChanged.connect(lambda text: self._save(step, text))
        if self.editor is not None:
            self.editor.setAccessibleName(prompt)
            self.body.addWidget(self.editor)
        self.action.setText("Antwoord opslaan")
        self.action.setEnabled(bool(row["draft"].strip()))
        if step.data.get("hint_en"):
            hint = label(step.data["hint_en"], "muted", wrap=True)
            hint_button = QPushButton("Hulp in het Engels")
            self.body.addWidget(hint_button, alignment=Qt.AlignLeft)
            self.body.addWidget(hint)
            hint.setVisible(bool(row["hint_used"]))
            hint_button.setEnabled(not row["hint_used"])
            hint_button.clicked.connect(lambda: self._reveal(step, hint, hint_button))

    def _save(self, step: Step, value: str) -> None:
        self.session.save_input(step, value)
        self.action.setEnabled(bool(value.strip()))

    def _reveal(self, step: Step, hint, button: QPushButton) -> None:
        self.session.reveal_hint(step)
        hint.show()
        button.setEnabled(False)
        (self.editor or self.action).setFocus()

    def _feedback(self) -> None:
        step, attempt, corrections, skips = self.session.feedback()
        if attempt and attempt["result"] == "submitted":
            self._panel("Jouw antwoord", attempt["answer"])
            self._panel("Voorbeeldantwoord", step.data["model_nl"])
            self._panel("Vergelijk je antwoord", "\n".join(f"• {item}" for item in step.data["rubric_nl"]))
        else:
            self.body.addWidget(label("Je hebt de schrijfopdracht overgeslagen.", wrap=True))
        if skips:
            self.body.addWidget(label(f"Overgeslagen opdrachten  {skips}", "muted"))
        if corrections:
            self._panel("Om te onthouden", "\n\n".join(corrections))
        self.action.setText("Les afronden")

    def _enter(self) -> None:
        focus = QApplication.focusWidget()
        if focus is self.editor and isinstance(self.editor, QPlainTextEdit):
            self.editor.insertPlainText("\n")
        elif isinstance(focus, QPushButton):
            focus.click()
        else:
            self._accept()

    def _accept(self) -> None:
        if self.session is None or self.step is None or not self.action.isEnabled():
            return
        self._flush_time()
        if self.step.answerable and self.attempt is None:
            if self.choices is not None:
                answer = str(self.choices.checkedId())
            elif isinstance(self.editor, QPlainTextEdit):
                answer = self.editor.toPlainText()
            else:
                answer = self.editor.text()
            self.session.submit(self.step, answer, response_ms=self._elapsed_ms())
        else:
            self.session.advance(self.step)
        self._render()

    def _skip(self) -> None:
        reason, accepted = QInputDialog.getText(self, "Opdracht overslaan", "Waarom sla je deze opdracht over?")
        if accepted and reason.strip():
            self._flush_time()
            self.session.submit(self.step, skip_reason=reason, response_ms=self._elapsed_ms())
            self._render()

    def _elapsed_ms(self) -> int:
        return int((time.monotonic() - self._shown_at) * 1000)

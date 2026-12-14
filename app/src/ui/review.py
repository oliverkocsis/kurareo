"""Review screen: the continuous practice session.

Keyboard flow (no mouse needed):
  new card    Enter continues
  question    type the answer, Enter submits
  feedback    Enter continues (the rating is worked out from the answer)
  any time    Esc ends the session
"""

from __future__ import annotations

import time
from enum import Enum, auto
from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLineEdit, QProgressBar, QPushButton, QVBoxLayout,
    QWidget,
)

from ..checker import CheckResult, Status
from ..generated_units import load_unit
from ..session import Item, ItemKind, Pause, PracticeSession
from ..store import Store, Unit
from . import theme
from .create_unit import ProductionDialog
from .widgets import card_frame, esc, format_minutes, label

IDLE_AFTER_SECONDS = 30
FLUSH_EVERY_SECONDS = 15



class Phase(Enum):
    STUDY = auto()
    ASK = auto()
    FEEDBACK = auto()
    PAUSED = auto()


def diff_html(result: CheckResult) -> str:
    c = theme.colors()
    parts = []
    for op, text in result.diff:
        t = esc(text).replace(" ", "&nbsp;")
        if op == "equal":
            parts.append(t)
        elif op == "missing":
            parts.append(f'<span style="background:{c.missing_bg}; text-decoration: underline;">{t}</span>')
        else:
            parts.append(f'<span style="background:{c.extra_bg}; text-decoration: line-through;">{t}</span>')
    return "".join(parts)


class _ActivityWatcher(QObject):
    """Records the time of the last key press or mouse click anywhere in the app."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.last = time.monotonic()

    def eventFilter(self, obj, event):  # noqa: N802 (Qt API)
        if event.type() in (QEvent.KeyPress, QEvent.MouseButtonPress, QEvent.Wheel):
            self.last = time.monotonic()
        return False


class ReviewScreen(QWidget):
    finished = Signal()

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        self.session: Optional[PracticeSession] = None
        self.item: Optional[Item] = None
        self.result: Optional[CheckResult] = None
        self.phase = Phase.PAUSED
        self._asked_at = 0.0
        self._response_ms: Optional[int] = None
        self._pending_seconds = 0
        self._since_flush = 0
        self.generated_unit = None
        self._watcher = _ActivityWatcher(self)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self.setFocusPolicy(Qt.StrongFocus)  # takes focus from the input box after submitting
        self._build()
        self._build_shortcuts()

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 18, 32, 24)
        root.setSpacing(14)

        top = QHBoxLayout()
        self.back = QPushButton("End session  (Esc)")
        self.back.setFocusPolicy(Qt.NoFocus)
        self.back.clicked.connect(self.end_session)
        top.addWidget(self.back)
        top.addStretch(1)
        self.production = QPushButton("Independent practice")
        self.production.clicked.connect(self._open_production)
        self.production.hide()
        top.addWidget(self.production)
        self.timer_label = label("0:00", "h2")
        self.timer_label.setToolTip("Active practice time today. Pauses after 30 seconds without input.")
        top.addWidget(self.timer_label)
        root.addLayout(top)
        self.objective = label("", "muted", wrap=True)
        self.objective.hide()
        root.addWidget(self.objective)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        root.addWidget(self.progress)
        self.progress_caption = label("", "muted")
        root.addWidget(self.progress_caption)

        root.addStretch(1)
        frame, box = card_frame()
        box.setContentsMargins(32, 26, 32, 26)
        box.setSpacing(10)
        self.mode_label = label("", "muted")
        box.addWidget(self.mode_label)
        self.prompt = label("", "prompt", wrap=True)
        self.prompt.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box.addWidget(self.prompt)

        # One page is visible at a time (plain show/hide keeps word-wrapped labels sized right).
        self.pages: list[QWidget] = []
        root.addWidget(frame)
        root.addStretch(2)

        # STUDY page: the answer with forms and example, shown before testing.
        study = QWidget()
        sl = QVBoxLayout(study)
        sl.setContentsMargins(0, 6, 0, 0)
        self.study_answer = label("", "answer", wrap=True)
        self.study_details = label("", wrap=True, rich=True)
        self.study_continue = QPushButton("Got it  (Enter)")
        self.study_continue.setFocusPolicy(Qt.NoFocus)
        self.study_continue.clicked.connect(self._continue_after_study)
        sl.addWidget(self.study_answer)
        sl.addWidget(self.study_details)
        sl.addSpacing(8)
        sl.addWidget(self.study_continue, 0, Qt.AlignLeft)
        box.addWidget(study)
        self.pages.append(study)

        # ASK and FEEDBACK pages share the input box.
        answer_page = QWidget()
        al = QVBoxLayout(answer_page)
        al.setContentsMargins(0, 6, 0, 0)
        al.setSpacing(10)
        self.input = QLineEdit()
        self.input.setObjectName("answerInput")
        self.input.setPlaceholderText("Type the answer and press Enter")
        self.input.returnPressed.connect(self._submit)
        al.addWidget(self.input)
        self.feedback = QWidget()
        fl = QVBoxLayout(self.feedback)
        fl.setContentsMargins(0, 4, 0, 0)
        fl.setSpacing(6)
        self.status_label = label("", "h2", rich=True)
        self.diff_label = label("", wrap=True, rich=True)
        self.diff_label.setStyleSheet("font-size: 20px;")
        self.expected_label = label("", wrap=True, rich=True)
        self.details_label = label("", wrap=True, rich=True)
        for w in (self.status_label, self.diff_label, self.expected_label, self.details_label):
            fl.addWidget(w)
        self.next_label = label("", "muted")
        fl.addSpacing(6)
        fl.addWidget(self.next_label)
        self.rating_hint = label("Enter to continue", "muted")
        fl.addWidget(self.rating_hint)
        al.addWidget(self.feedback)
        box.addWidget(answer_page)
        self.pages.append(answer_page)

        # PAUSED page: today's work is done, offer extra practice.
        paused = QWidget()
        pl = QVBoxLayout(paused)
        pl.setContentsMargins(0, 6, 0, 0)
        self.paused_text = label("", wrap=True)
        pl.addWidget(self.paused_text)
        row = QHBoxLayout()
        self.extra_button = QPushButton("Extra practice  (Enter)")
        self.extra_button.setFocusPolicy(Qt.NoFocus)
        self.extra_button.clicked.connect(self._start_extra)
        self.home_button = QPushButton("Back to Home  (Esc)")
        self.home_button.setFocusPolicy(Qt.NoFocus)
        self.home_button.clicked.connect(self.end_session)
        row.addWidget(self.extra_button)
        row.addWidget(self.home_button)
        row.addStretch(1)
        pl.addSpacing(8)
        pl.addLayout(row)
        box.addWidget(paused)
        self.pages.append(paused)
        self._show_page(2)

    def _build_shortcuts(self) -> None:
        def shortcut(key, slot) -> QShortcut:
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(slot)
            return sc

        shortcut(Qt.Key_Escape, self.end_session)
        # Enter is handled by the input box while asking, so these are toggled per phase.
        self._enter_shortcuts = [shortcut(k, self._enter) for k in (Qt.Key_Return, Qt.Key_Enter)]

    # --------------------------------------------------------------- lifecycle
    def start(self, unit: Unit) -> None:
        self.generated_unit = load_unit(self.store.conn, unit.id)
        self.production.setVisible(self.generated_unit is not None)
        self.objective.setVisible(self.generated_unit is not None)
        self.objective.setText(self.generated_unit["objective"] if self.generated_unit else "")
        self.session = PracticeSession(self.store, unit=unit)
        self._pending_seconds = 0
        self._since_flush = 0
        self._watcher.last = time.monotonic()
        QApplication.instance().installEventFilter(self._watcher)
        self._timer.start()
        self._next()

    def _open_production(self) -> None:
        dialog = ProductionDialog(self.generated_unit, self)
        dialog.exec()
        dialog.deleteLater()

    def stop(self) -> None:
        """Save the active time and stop the timer (session state is already saved)."""
        self._timer.stop()
        QApplication.instance().removeEventFilter(self._watcher)
        self._flush_time()
        self.session = None
        self.item = None

    def end_session(self) -> None:
        self.stop()
        self.finished.emit()

    # ------------------------------------------------------------------ timer
    def _tick(self) -> None:
        if time.monotonic() - self._watcher.last <= IDLE_AFTER_SECONDS:
            self._pending_seconds += 1
            self._since_flush += 1
            if self._since_flush >= FLUSH_EVERY_SECONDS:
                self._flush_time()
            idle = False
        else:
            idle = True
        self._update_progress(idle)

    def _flush_time(self) -> None:
        if self._pending_seconds and self.session:
            self.session.add_active_seconds(self._pending_seconds)
        self._pending_seconds = 0
        self._since_flush = 0

    def _update_progress(self, idle: bool = False) -> None:
        if not self.session:
            return
        daily = self.store.daily(self.store.today())
        seconds = daily.seconds_active + self._pending_seconds
        self.timer_label.setText(format_minutes(seconds) + ("  ⏸" if idle else ""))
        self.timer_label.setToolTip(
            "Paused: no input for 30 seconds." if idle
            else "Active practice time today. Pauses after 30 seconds without input."
        )
        goal = self.store.settings.daily_goal_minutes
        self.progress.setRange(0, goal * 60)
        self.progress.setValue(min(goal * 60, seconds))
        reached = " · goal reached, keep going if you like" if seconds >= goal * 60 else ""
        self.progress_caption.setText(f"{seconds // 60} of {goal} minutes today{reached}")

    # ------------------------------------------------------------------ phases
    def _set_phase(self, phase: Phase) -> None:
        self.phase = phase
        for sc in self._enter_shortcuts:
            sc.setEnabled(phase != Phase.ASK)
        if phase == Phase.ASK:
            self.input.setReadOnly(False)
            self.input.setFocus()
        else:
            self.input.setReadOnly(True)
            self.setFocus()

    def _show_page(self, index: int) -> None:
        """Show one of the card pages: 0 study, 1 question/feedback, 2 paused."""
        for i, page in enumerate(self.pages):
            page.setVisible(i == index)

    def _enter(self) -> None:
        if self.phase == Phase.STUDY:
            self._continue_after_study()
        elif self.phase == Phase.FEEDBACK and self.result:
            self._continue_after_feedback()
        elif self.phase == Phase.PAUSED and self.extra_button.isVisible():
            self._start_extra()

    def _next(self) -> None:
        assert self.session is not None
        self.item = self.session.next_item()
        self.result = None
        self._update_progress()
        if self.item is None:
            self._show_paused()
        elif self.item.kind == ItemKind.NEW:
            self._show_study(self.item)
        else:
            self._show_question(self.item)

    def _unit_caption(self, item: Item) -> str:
        unit = self.store.unit(item.card.unit_id)
        return f"{unit.level} · {unit.title}" if unit else ""

    def _details_html(self, item: Item) -> str:
        c = theme.colors()
        rows = []
        if item.card.forms:
            rows.append(f'<span style="color:{c.muted}">Forms:</span> {esc(item.card.forms)}')
        if item.card.example_nl:
            english = (f' <span style="color:{c.muted}">({esc(item.card.example_en)})</span>'
                       if item.card.example_en else "")
            rows.append(f'<span style="color:{c.muted}">Example:</span> <i>{esc(item.card.example_nl)}</i>{english}')
        return "<br>".join(rows)

    def _show_study(self, item: Item) -> None:
        self.mode_label.setText(f"Learn · new {item.card.type} · {self._unit_caption(item)}")
        self.prompt.setText(item.card.english)
        self.study_answer.setText(item.card.dutch)
        details = self._details_html(item)
        self.study_details.setText(details)
        self.study_details.setVisible(bool(details))
        self._show_page(0)
        self._set_phase(Phase.STUDY)

    def _continue_after_study(self) -> None:
        if self.phase != Phase.STUDY or not self.item or not self.session:
            return
        self.session.mark_introduced(self.item)
        self._next()

    def _show_question(self, item: Item) -> None:
        if item.kind == ItemKind.EXAMPLE:
            self.mode_label.setText("Recall · translate the sentence into Dutch")
        else:
            kind = {ItemKind.EXTRA: "Extra practice", ItemKind.RECALL: "Recall"}.get(item.kind, "Review")
            self.mode_label.setText(f"{kind} · {item.direction_label}")
        self.prompt.setText(item.prompt)
        self.input.clear()
        placeholder = (
            "Type the Dutch sentence and press Enter" if item.kind == ItemKind.EXAMPLE
            else "Type the Dutch and press Enter" if item.answer_lang == "nl"
            else "Type the English and press Enter"
        )
        self.input.setPlaceholderText(placeholder)
        self.feedback.hide()
        self._show_page(1)
        self._asked_at = time.monotonic()
        self._set_phase(Phase.ASK)

    def _submit(self) -> None:
        if self.phase != Phase.ASK or not self.item or not self.session:
            return
        self._response_ms = int((time.monotonic() - self._asked_at) * 1000)
        self.result = self.session.check(self.item, self.input.text())
        leech = self.session.is_leech(self.item, self.result)
        seconds, self._pending_seconds, self._since_flush = self._pending_seconds, 0, 0
        self.session.answer(self.item, self.result, self._response_ms, active_seconds=seconds)
        self._show_feedback(self.item, self.result, leech)

    def _show_feedback(self, item: Item, result: CheckResult, leech: bool) -> None:
        c = theme.colors()
        color = {Status.CORRECT: c.correct, Status.ALMOST: c.almost, Status.WRONG: c.wrong}[result.status]
        note = f' <span style="font-weight:400; color:{c.muted}">{esc(result.note)}</span>' if result.note else ""
        self.status_label.setText(f'<span style="color:{color}">{result.status.label}</span>{note}')
        model_comparison = self.generated_unit is not None and item.kind == ItemKind.EXAMPLE
        if model_comparison and result.status != Status.CORRECT:
            self.status_label.setText("Compare with the model sentence. Other translations can be valid.")
        if result.diff and result.typed:
            self.diff_label.setText(diff_html(result))
            self.diff_label.setToolTip(
                "Green: only in the model · Red: only in your response" if model_comparison
                else "Green: missing from your answer · Red: not in the answer"
            )
            self.diff_label.show()
        else:
            self.diff_label.hide()
        # The diff already shows the answer, and a correct answer is in the input box, so the
        # separate answer line is only for a miss without anything typed.
        self.expected_label.setText(f'<span style="font-size:20px; font-weight:600">{esc(item.answer)}</span>')
        self.expected_label.setVisible(not self.diff_label.isVisibleTo(self) and result.status != Status.CORRECT)
        details = self._details_html(item)
        self.details_label.setText(details)
        self.details_label.setVisible(bool(details))

        if not item.scheduled:
            again = item.kind == ItemKind.RECALL and result.status == Status.WRONG and not item.retried
            note = "Once more, to help it stick." if again else ""
            self.next_label.setText(note)
            self.feedback.show()
            self._set_phase(Phase.FEEDBACK)
            return
        self.next_label.setText("This word keeps slipping: try a mnemonic or say it in a sentence." if leech else "")
        self.feedback.show()
        self._set_phase(Phase.FEEDBACK)

    def _continue_after_feedback(self) -> None:
        if self.phase != Phase.FEEDBACK or not self.item or not self.session:
            return
        self._next()

    def _show_paused(self) -> None:
        assert self.session is not None
        self.mode_label.setText("All caught up")
        self._show_page(2)
        if self.session.pause == Pause.OFFER_EXTRA:
            self.prompt.setText("Nothing is due right now.")
            self.paused_text.setText(
                "There are no new cards left in this unit. You can keep going with extra practice on the cards that come due soonest, "
                "or stop here. Extra practice doesn't push cards further out; a miss brings a card back."
            )
            self.extra_button.show()
        else:
            self.prompt.setText("Nothing to practise yet.")
            self.paused_text.setText(
                "There are no cards in this unit. You can choose another unit from Home."
            )
            self.extra_button.hide()
        self._set_phase(Phase.PAUSED)

    def _start_extra(self) -> None:
        if self.session and self.phase == Phase.PAUSED:
            self.session.start_extra_practice()
            self._next()

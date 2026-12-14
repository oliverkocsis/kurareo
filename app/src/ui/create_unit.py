"""Generate a lesson off the UI thread, then import only on the UI thread."""

from __future__ import annotations

import sqlite3
from concurrent.futures import Future
from queue import Empty, SimpleQueue
from threading import Event, Thread

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QHBoxLayout, QPlainTextEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from ..generated_units import MAX_INPUT, UnitError, import_unit, validate_input, validate_unit
from ..loader import LEVEL_ORDER
from .widgets import label


_STEP_LABELS = {
    "objective": "Setting the learning goal",
    "vocabulary": "Drafting the vocabulary and examples",
    "task": "Drafting the independent task",
    "teacher review": "Checking the Dutch, level and answer keys",
    "teacher review vocabulary": "Checking the vocabulary, examples and answer keys",
    "teacher review activity": "Checking the goal and independent task",
    "revision": "Fixing issues found in review",
    "teacher recheck": "Checking the fixes and related items",
    "teacher recheck vocabulary": "Rechecking the vocabulary and examples",
    "teacher recheck activity": "Rechecking the goal and independent task",
}


def _generate(generator, arguments, cancelled, result, updates):
    try:
        def progress(step, retrying):
            updates.put(f"{_STEP_LABELS[step]}{' (retry)' if retrying else ''}…")

        result.set_result(generator(*arguments, cancelled=cancelled, progress=progress))
    except Exception as exc:
        result.set_exception(exc)


class CreateUnitDialog(QDialog):
    def __init__(self, conn, generator, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.generator = generator
        self.result = None
        self.updates = SimpleQueue()
        self.unit_id = None
        self.cancelled = Event()
        self.timer = QTimer(self, interval=80)
        self.timer.timeout.connect(self._finish_generation)

        self.setWindowTitle("Create a Unit")
        self.resize(560, 390)
        root = QVBoxLayout(self)
        root.addWidget(label("Create a Unit", "h1"))
        root.addWidget(label(
            "Enter something you want to do in Dutch, or paste a short excerpt to discuss. "
            "Only your submission, level and lesson drafts are sent to Ollama on this computer.",
            wrap=True,
        ))
        form = QFormLayout()
        self.mode = QComboBox()
        self.mode.addItem("Topic", "topic")
        self.mode.addItem("Pasted excerpt", "source")
        form.addRow("&Input type", self.mode)
        self.level = QComboBox()
        self.level.addItems(LEVEL_ORDER)
        self.level.setCurrentText("B1")
        form.addRow("&Dutch level", self.level)
        root.addLayout(form)

        self.input = QPlainTextEdit()
        self.input.setAccessibleName("Topic or pasted excerpt")
        self.input.setPlaceholderText("I need to call to reschedule an appointment.")
        self.input.textChanged.connect(self._update_limit)
        root.addWidget(self.input, 1)
        self.limit = label("", "muted")
        root.addWidget(self.limit)
        self.status = label("", wrap=True)
        root.addWidget(self.status)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        self.create = QPushButton("Create unit")
        self.create.clicked.connect(self._start_generation)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.create)
        root.addLayout(buttons)
        self._update_limit()
        self.input.setFocus()

    def _update_limit(self):
        count = len(self.input.toPlainText().strip())
        self.limit.setText(f"{count:,} / {MAX_INPUT:,} characters")
        self.create.setEnabled(self.result is None and 0 < count <= MAX_INPUT)

    def _start_generation(self):
        if self.result is not None:
            return
        mode, level = self.mode.currentData(), self.level.currentText()
        try:
            submitted = validate_input(mode, self.input.toPlainText(), level)
        except UnitError as exc:
            self.status.setText(str(exc))
            return
        self.result = Future()
        self.updates = SimpleQueue()
        self.cancelled = Event()
        self._set_running(True)
        self.status.setText("Checking local Ollama…")
        Thread(target=_generate,
               args=(self.generator, (mode, submitted, level), self.cancelled, self.result, self.updates),
               daemon=True).start()
        self.timer.start()

    def _set_running(self, running):
        for widget in (self.mode, self.level, self.input):
            widget.setEnabled(not running)
        self._update_limit()

    def _finish_generation(self):
        while not self.cancelled.is_set():
            try:
                status = self.updates.get_nowait()
            except Empty:
                break
            self.status.setText(f"{status} This can take a few minutes on CPU.")
        if not self.result.done():
            return
        self.timer.stop()
        result, self.result = self.result, None
        if self.cancelled.is_set():
            super().reject()
            return
        self._set_running(False)
        try:
            payload = validate_unit(result.result())
            if payload["level"] != self.level.currentText():
                raise UnitError("The generated level does not match your selection. Try again.")
            self.unit_id, _ = import_unit(self.conn, payload)
        except UnitError as exc:
            self.status.setText(f"No unit saved. {exc}")
        except sqlite3.Error:
            self.status.setText("No unit saved. The local database could not save it. "
                                "Check available disk space and try again.")
        except Exception:
            self.status.setText("No unit saved. Generation failed. Check that Ollama is running and try again.")
        else:
            self.input.clear()
            self.accept()

    def reject(self):
        if self.result is None:
            super().reject()
        else:
            self.cancelled.set()
            self.cancel_button.setEnabled(False)
            self.status.setText("Cancelling. No unit will be saved.")


class ProductionDialog(QDialog):
    def __init__(self, unit, parent=None):
        super().__init__(parent)
        task = unit["task"]
        self.setWindowTitle("Independent practice")
        self.resize(560, 420)
        root = QVBoxLayout(self)
        root.addWidget(label(f"Independent {task['mode']} practice", "h2"))
        root.addWidget(label("Try it after practising the vocabulary. This task isn’t graded or scheduled.", wrap=True))
        self.scroll = QScrollArea()
        self.scroll.setAccessibleName("Task and sample response")
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(True)
        content = QWidget()
        body = QVBoxLayout(content)
        body.setContentsMargins(0, 0, 0, 0)
        body.addWidget(label(task["prompt"], wrap=True))
        self.feedback = label(
            "Check your response:\n" + "\n".join(f"• {item}" for item in task["criteria"])
            + f"\n\nOne possible response (other answers can work):\n{task['sample_nl']}",
            wrap=True,
        )
        self.feedback.hide()
        body.addWidget(self.feedback)
        body.addStretch(1)
        self.scroll.setWidget(content)
        root.addWidget(self.scroll, 1)
        buttons = QHBoxLayout()
        self.reveal = QPushButton("Show criteria and sample")
        self.reveal.setCheckable(True)
        self.reveal.toggled.connect(self._toggle_feedback)
        buttons.addWidget(self.reveal)
        buttons.addStretch(1)
        close = QPushButton("Done")
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        root.addLayout(buttons)

    def _toggle_feedback(self, visible):
        self.feedback.setVisible(visible)
        self.reveal.setText("Hide criteria and sample" if visible else "Show criteria and sample")

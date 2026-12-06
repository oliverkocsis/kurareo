"""Small shared widgets and helpers."""

from __future__ import annotations

import html
import time

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout


class ActivityWatcher(QObject):
    """Track input for the practice screens' idle timers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.last = time.monotonic()

    def eventFilter(self, obj, event):  # noqa: N802 (Qt API)
        if event.type() in (QEvent.KeyPress, QEvent.MouseButtonPress, QEvent.Wheel):
            self.last = time.monotonic()
        return False


def label(text: str = "", name: str | None = None, *, wrap: bool = False, rich: bool = False) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    lbl.setWordWrap(wrap)
    lbl.setTextFormat(Qt.RichText if rich else Qt.PlainText)
    return lbl


def card_frame() -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 16, 20, 16)
    layout.setSpacing(6)
    return frame, layout


def esc(text: str | None) -> str:
    return html.escape(text or "")


def format_minutes(seconds: int) -> str:
    minutes, secs = divmod(max(0, int(seconds)), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"

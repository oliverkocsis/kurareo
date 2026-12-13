"""Light and dark themes (Fusion style with custom palettes)."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Colors:
    window: str
    base: str
    alt_base: str
    text: str
    muted: str
    accent: str
    accent_text: str
    border: str
    correct: str
    almost: str
    wrong: str
    missing_bg: str
    extra_bg: str


LIGHT = Colors(
    window="#f6f5f2", base="#ffffff", alt_base="#f0efeb", text="#1d1d1f", muted="#6b6b70",
    accent="#1f6feb", accent_text="#ffffff", border="#d9d7d0",
    correct="#1a7f37", almost="#9a6700", wrong="#cf222e",
    missing_bg="#d2f4d8", extra_bg="#ffd8d3",
)
DARK = Colors(
    window="#1e1f22", base="#2a2b2f", alt_base="#25262a", text="#e8e8ea", muted="#9d9da3",
    accent="#4c8dff", accent_text="#ffffff", border="#3b3c42",
    correct="#57c26b", almost="#e3b341", wrong="#ff7b72",
    missing_bg="#1f4d2b", extra_bg="#5c2525",
)

_current = LIGHT


def colors() -> Colors:
    return _current


def system_is_dark() -> bool:
    hints = QGuiApplication.styleHints()
    scheme = getattr(hints, "colorScheme", None)
    if scheme is not None:
        return scheme() == Qt.ColorScheme.Dark
    return QGuiApplication.palette().window().color().lightness() < 128


def _palette(c: Colors) -> QPalette:
    p = QPalette()
    roles = {
        QPalette.Window: c.window, QPalette.WindowText: c.text, QPalette.Base: c.base,
        QPalette.AlternateBase: c.alt_base, QPalette.Text: c.text, QPalette.Button: c.base,
        QPalette.ButtonText: c.text, QPalette.Highlight: c.accent, QPalette.HighlightedText: c.accent_text,
        QPalette.ToolTipBase: c.base, QPalette.ToolTipText: c.text, QPalette.PlaceholderText: c.muted,
        QPalette.Link: c.accent, QPalette.Mid: c.border, QPalette.Midlight: c.border,
    }
    for role, value in roles.items():
        p.setColor(role, QColor(value))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(c.muted))
    return p


def _stylesheet(c: Colors) -> str:
    return f"""
    QWidget {{ font-size: 14px; }}
    QLabel#muted, QLabel[muted="true"] {{ color: {c.muted}; }}
    QLabel#h1 {{ font-size: 26px; font-weight: 600; }}
    QLabel#h2 {{ font-size: 17px; font-weight: 600; }}
    QLabel#prompt {{ font-size: 32px; font-weight: 600; }}
    QLabel#answer {{ font-size: 26px; font-weight: 600; color: {c.accent}; }}
    QLabel#stat {{ font-size: 28px; font-weight: 600; }}
    QFrame#card {{ background: {c.base}; border: 1px solid {c.border}; border-radius: 10px; }}
    QFrame#navbar {{ background: {c.alt_base}; border-bottom: 1px solid {c.border}; }}
    QLineEdit#answerInput {{
        font-size: 22px; padding: 10px 12px; border: 2px solid {c.border}; border-radius: 8px;
        background: {c.base};
    }}
    QLineEdit#answerInput:focus {{ border-color: {c.accent}; }}
    QPushButton {{
        padding: 7px 16px; border: 1px solid {c.border}; border-radius: 7px; background: {c.base};
    }}
    QPushButton:hover {{ border-color: {c.accent}; }}
    QPushButton:focus {{ border-color: {c.accent}; }}
    QPushButton#unitCard {{ padding: 0; border-width: 2px; }}
    QLabel#catalogAction {{ color: {c.accent}; font-weight: 600; }}
    QPushButton#catalogSecondary {{ padding: 4px 8px; background: transparent; }}
    QPushButton#primary {{
        background: {c.accent}; color: {c.accent_text}; border: none; font-size: 17px;
        font-weight: 600; padding: 12px 36px;
    }}
    QPushButton#nav {{ border: none; background: transparent; padding: 8px 14px; }}
    QPushButton#nav:checked {{ color: {c.accent}; font-weight: 600; }}
    QProgressBar {{
        border: none; border-radius: 4px; background: {c.alt_base}; max-height: 8px; text-align: center;
    }}
    QProgressBar::chunk {{ background: {c.accent}; border-radius: 4px; }}
    QTreeWidget {{ background: {c.base}; alternate-background-color: {c.alt_base}; border: 1px solid {c.border}; }}
    """


def apply_theme(app: QApplication, theme: str) -> Colors:
    """Apply 'light', 'dark' or 'system' and return the active colors."""
    global _current
    dark = system_is_dark() if theme == "system" else theme == "dark"
    _current = DARK if dark else LIGHT
    app.setStyle("Fusion")
    app.setPalette(_palette(_current))
    app.setStyleSheet(_stylesheet(_current))
    return _current

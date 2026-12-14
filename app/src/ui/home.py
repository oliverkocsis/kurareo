"""A browsable home catalog of themed learning units."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from ..catalog import CatalogCard, build_catalog
from ..store import Store
from .widgets import label


class Shelf(QWidget):
    """Wrap cards rather than requiring horizontal scrolling to find a unit."""

    def __init__(self, title: str):
        super().__init__()
        self.cards: list[QWidget] = []
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.heading = label(title, "h2")
        self.root.addWidget(self.heading)
        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        self.root.addLayout(self.grid)
        self.columns = 0

    def add_card(self, card: QWidget) -> None:
        self.cards.append(card)
        self.columns = 0

    def reflow(self, width: int) -> None:
        columns = min(3, max(1, (width + 10) // 215))
        if self.columns == columns:
            return
        while self.grid.count():
            self.grid.takeAt(0)
        for column in range(3):
            self.grid.setColumnStretch(column, int(column < columns))
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // columns, index % columns)
        self.columns = columns


class UnitButton(QPushButton):
    """Include the wrapped card content in the button's layout hints."""

    def __init__(self):
        super().__init__()
        policy = QSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width):  # noqa: N802 (Qt API)
        layout = self.layout()
        return layout.totalHeightForWidth(max(1, width - 4)) + 4 if layout else 0

    def minimumSizeHint(self):  # noqa: N802 (Qt API)
        return QSize(0, self.heightForWidth(205))

    def sizeHint(self):  # noqa: N802 (Qt API)
        return QSize(205, self.heightForWidth(205))


class HomeScreen(QWidget):
    practice_requested = Signal(str)
    create_requested = Signal()

    def __init__(self, store: Store, parent=None, *, can_create=False):
        super().__init__(parent)
        self.store = store
        self.can_create = can_create
        self.shelves: list[Shelf] = []
        self.buttons: list[QPushButton] = []
        self.last_unit = ""
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.viewport().installEventFilter(self)
        root.addWidget(self.scroll)

    def _watch_button(self, button: QPushButton) -> None:
        button.installEventFilter(self)
        self.buttons.append(button)

    def _open(self, unit_id: str) -> None:
        self.last_unit = unit_id
        self.practice_requested.emit(unit_id)

    def _card(self, card: CatalogCard, action: str) -> QWidget:
        progress, unit = card.progress, card.unit
        frame = QWidget()
        box = QVBoxLayout(frame)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(3)
        button = UnitButton()
        button.setObjectName("unitCard")
        button.setProperty("unitId", unit.id)
        button.setAccessibleName(f"{action} {unit.title}")
        button.clicked.connect(lambda: self._open(unit.id))
        content = QVBoxLayout(button)
        content.setContentsMargins(13, 10, 13, 10)
        content.setSpacing(3)
        detail = f"{unit.level} · {progress.introduced}/{progress.total} introduced"
        if card.due:
            detail += f" · {card.due} due"
        for line in (label(unit.title, "h2", wrap=True), label(detail, "muted", wrap=True),
                     label(f"{action}  →", "catalogAction")):
            line.setAttribute(Qt.WA_TransparentForMouseEvents)
            content.addWidget(line)
        content.addStretch()
        button.setAccessibleDescription(detail)
        self._watch_button(button)
        box.addWidget(button, 1)
        if action == "Resume":
            hide = QPushButton("Hide from this row")
            hide.setObjectName("catalogSecondary")
            hide.setAccessibleName(f"Hide {unit.title} from Continue Learning")
            hide.clicked.connect(lambda: self._hide(unit.id))
            self._watch_button(hide)
            box.addWidget(hide, 0, Qt.AlignLeft)
        return frame

    def _add_shelf(self, layout: QVBoxLayout, title: str, cards: list[CatalogCard], action: str,
                   empty: str = "") -> Shelf:
        shelf = Shelf(title)
        for card in cards:
            shelf.add_card(self._card(card, action))
        if not cards:
            shelf.root.addWidget(label(empty, "muted", wrap=True))
        self.shelves.append(shelf)
        layout.addWidget(shelf)
        return shelf

    def _jump_to(self, shelf: Shelf) -> None:
        button = shelf.findChild(QPushButton, "unitCard")
        if button:
            button.setFocus()
        self.scroll.ensureWidgetVisible(shelf.heading, 0, 12)

    def _hide(self, unit_id: str) -> None:
        self.store.hide_unit(unit_id)
        self.refresh()
        self.focus_catalog(remember=False)

    def _restore(self) -> None:
        self.store.restore_hidden_units()
        self.refresh()
        self.focus_catalog(remember=False)

    def refresh(self) -> None:
        now = self.store.clock()
        today = self.store.daily(self.store.today(now))
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 20, 24, 28)
        layout.setSpacing(16)
        heading = QHBoxLayout()
        heading.addWidget(label("Your Dutch practice", "h1"))
        heading.addStretch()
        goal = self.store.settings.daily_goal_minutes
        heading.addWidget(label(f"Today · {today.seconds_active // 60}/{goal} min", "muted"))
        if self.can_create:
            create = QPushButton("Create a Unit")
            create.setObjectName("createUnit")
            create.clicked.connect(self.create_requested)
            heading.addWidget(create)
        layout.addLayout(heading)
        goal_bar = QProgressBar()
        goal_bar.setTextVisible(False)
        goal_bar.setAccessibleName("Today's practice time goal")
        goal_bar.setRange(0, goal * 60)
        goal_bar.setValue(min(today.seconds_active, goal * 60))
        layout.addWidget(goal_bar)
        self.shelves.clear()
        self.buttons.clear()
        catalog = build_catalog(self.store, now)
        jumps = QHBoxLayout()
        if catalog.continuing or catalog.recommended:
            layout.addLayout(jumps)
        continuing = self._add_shelf(layout, "Continue Learning", catalog.continuing, "Resume",
                                     "Units you start will appear here.")
        if catalog.hidden_count:
            restore = QPushButton("Restore hidden units")
            restore.setObjectName("catalogSecondary")
            restore.clicked.connect(self._restore)
            self._watch_button(restore)
            continuing.root.addWidget(restore, 0, Qt.AlignLeft)
        recommended = self._add_shelf(layout, "Recommended Next", catalog.recommended, "Practise",
                                      "No reviews due in your active levels.")
        layout.addWidget(label("Browse by Theme", "h2"))
        if not any(catalog.themed.values()):
            layout.addWidget(label("No units are installed yet.", "muted"))
        themed = []
        for theme, cards in catalog.themed.items():
            if cards:
                themed.append(self._add_shelf(layout, theme, cards, "Open"))
        if catalog.continuing or catalog.recommended:
            destinations = [("Browse units", themed[0])]
            if catalog.recommended:
                destinations.insert(0, ("Due reviews", recommended))
            for name, shelf in destinations:
                jump = QPushButton(name)
                jump.setObjectName("catalogSecondary")
                jump.clicked.connect(lambda _checked=False, target=shelf: self._jump_to(target))
                jump.installEventFilter(self)
                jumps.addWidget(jump)
            jumps.addStretch()
        layout.addStretch()
        self.scroll.setWidget(body)
        self._reflow()

    def focus_catalog(self, *, remember: bool = True) -> None:
        if self.buttons:
            preferred = next((b for b in self.buttons if b.property("unitId") == self.last_unit), None)
            target = preferred if remember and preferred else self.buttons[0]
            target.setFocus()

    def _reflow(self) -> None:
        for shelf in self.shelves:
            shelf.reflow(self.scroll.viewport().width() - 48)

    def eventFilter(self, watched, event):  # noqa: N802
        if watched is self.scroll.viewport() and event.type() == QEvent.Resize:
            self._reflow()
        elif event.type() == QEvent.FocusIn and watched in self.buttons:
            self.scroll.ensureWidgetVisible(watched)
        elif event.type() == QEvent.KeyPress and watched in self.buttons:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                watched.click()
                return True
        return super().eventFilter(watched, event)

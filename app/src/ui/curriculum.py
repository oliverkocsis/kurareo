"""Curriculum screen: read-only levels, units and cards with progress."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView, QListWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from ..guided import lesson_progress
from ..lesson_content import LessonCatalog
from ..scheduler import LEARNED_INTERVAL_DAYS
from ..store import Store
from .widgets import label

_LOADED = Qt.UserRole + 1
_UNIT_ID = Qt.UserRole


class CurriculumScreen(QWidget):
    def __init__(self, store: Store, parent=None, *, lessons: LessonCatalog | None = None):
        super().__init__(parent)
        self.store = store
        self.lessons = lessons or LessonCatalog()
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 28, 40, 28)
        root.setSpacing(10)
        root.addWidget(label("Curriculum", "h1"))
        self.guided_label = label("Begeleide lessen", "h2")
        self.guided_list = QListWidget()
        self.guided_list.setAccessibleName("Begeleide lessen")
        self.guided_list.setMaximumHeight(94)
        root.addWidget(self.guided_label)
        root.addWidget(self.guided_list)
        root.addWidget(label(
            "Units come up in this order, one focus unit per day. A card counts as learned when both "
            f"directions have an interval of at least {int(LEARNED_INTERVAL_DAYS)} days.",
            "muted", wrap=True,
        ))
        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(["English", "Dutch", "Introduced", "Learned", "Next review"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        header = self.tree.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for col in (2, 3, 4):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.tree.itemExpanded.connect(self._load_cards)
        root.addWidget(self.tree, 1)

    def refresh(self) -> None:
        progress = lesson_progress(self.store, self.lessons)
        self.guided_label.setVisible(bool(progress))
        self.guided_list.setVisible(bool(progress))
        self.guided_list.clear()
        statuses = {
            "new": "Nog niet begonnen", "resume": "Bezig", "complete": "Afgerond",
            "apply_skipped": "Afgerond · schrijfopdracht overgeslagen",
        }
        for entry in progress:
            lesson = entry.lesson
            concept = " · concept" if lesson.status != "approved" else ""
            self.guided_list.addItem(f"{lesson.title}{concept}  ·  {statuses[entry.status]}")
        expanded = {
            self.tree.topLevelItem(i).text(0)
            for i in range(self.tree.topLevelItemCount())
            if self.tree.topLevelItem(i).isExpanded()
        }
        self.tree.clear()
        active = set(self.store.active_level_keys())
        levels: dict[str, QTreeWidgetItem] = {}
        totals: dict[str, list[int]] = {}
        for prog in self.store.unit_progress():
            unit = prog.unit
            key = unit.level_key
            if key not in levels:
                name = f"{unit.level} ({unit.language})" + ("" if key in active else " · inactive")
                level_item = QTreeWidgetItem([name])
                font = level_item.font(0)
                font.setBold(True)
                level_item.setFont(0, font)
                self.tree.addTopLevelItem(level_item)
                levels[key] = level_item
                totals[key] = [0, 0, 0]
            t = totals[key]
            t[0] += prog.total
            t[1] += prog.introduced
            t[2] += prog.learned
            item = QTreeWidgetItem([f"{unit.position + 1}. {unit.title}", "",
                                    f"{prog.introduced} / {prog.total}", f"{prog.learned} / {prog.total}", ""])
            item.setData(0, _UNIT_ID, unit.id)
            item.setChildIndicatorPolicy(QTreeWidgetItem.ShowIndicator)
            levels[key].addChild(item)
        for key, item in levels.items():
            total, intro, learned = totals[key]
            item.setText(2, f"{intro} / {total}")
            item.setText(3, f"{learned} / {total}")
            item.setExpanded(item.text(0) in expanded or len(levels) == 1)

    def _load_cards(self, item: QTreeWidgetItem) -> None:
        unit_id = item.data(0, _UNIT_ID)
        if not unit_id or item.data(0, _LOADED):
            return
        item.setData(0, _LOADED, True)
        now = self.store.clock()
        for card, states in self.store.unit_cards(unit_id):
            introduced = any(s.introduced for s in states.values())
            learned = len(states) == 2 and all(s.interval_days >= LEARNED_INTERVAL_DAYS for s in states.values())
            due_times = [s.due_at for s in states.values() if s.due_at is not None]
            if not due_times:
                nxt = ""
            elif min(due_times) <= now:
                nxt = "due"
            else:
                when = datetime.fromtimestamp(min(due_times))
                same_day = when.date() == datetime.fromtimestamp(now).date()
                nxt = when.strftime("today %H:%M") if same_day else when.strftime("%Y-%m-%d")
            child = QTreeWidgetItem([card.english, card.dutch, "✓" if introduced else "",
                                     "✓" if learned else "", nxt])
            tips = [t for t in (card.forms, card.example_nl) if t]
            if tips:
                child.setToolTip(1, "\n".join(tips))
            item.addChild(child)

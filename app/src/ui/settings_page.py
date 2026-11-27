"""Settings screen. Changes are saved as soon as they're made."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from ..settings import Settings
from ..store import Store
from .widgets import label

STRICTNESS = [
    ("lenient", "Lenient: more typos count as almost correct"),
    ("normal", "Normal: small typos count as almost correct"),
    ("strict", "Strict: no typos, and accents must be right"),
]
THEMES = [("system", "Follow the system"), ("light", "Light"), ("dark", "Dark")]


class SettingsScreen(QWidget):
    changed = Signal(object)  # Settings
    export_requested = Signal()
    import_requested = Signal()

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        self._loading = False

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 28, 40, 28)
        root.setSpacing(14)
        root.addWidget(label("Settings", "h1"))

        form = QFormLayout()
        form.setSpacing(12)
        form.setFieldGrowthPolicy(QFormLayout.FieldsStayAtSizeHint)

        self.levels_box = QVBoxLayout()
        self.levels_box.setSpacing(4)
        levels_holder = QWidget()
        levels_holder.setLayout(self.levels_box)
        form.addRow("Active levels", levels_holder)
        self.level_checks: dict[str, QCheckBox] = {}

        self.goal_on = QCheckBox("On")
        self.goal_minutes = QSpinBox()
        self.goal_minutes.setRange(1, 600)
        self.goal_minutes.setSuffix(" min")
        form.addRow("Daily time goal", self._pair(self.goal_on, self.goal_minutes))

        self.limit_on = QCheckBox("Limit")
        self.limit_value = QSpinBox()
        self.limit_value.setRange(0, 500)
        self.limit_value.setSuffix(" cards")
        form.addRow("New cards per day", self._pair(self.limit_on, self.limit_value))

        self.ratio = QSpinBox()
        self.ratio.setRange(0, 10)
        self.ratio.setSuffix(" reviews")
        form.addRow("After each new card, up to", self.ratio)

        self.strictness = QComboBox()
        for key, text in STRICTNESS:
            self.strictness.addItem(text, key)
        form.addRow("Typing strictness", self.strictness)

        self.theme = QComboBox()
        for key, text in THEMES:
            self.theme.addItem(text, key)
        form.addRow("Theme", self.theme)
        root.addLayout(form)

        root.addSpacing(10)
        root.addWidget(label("Your data", "h2"))
        self.db_label = label("", "muted", wrap=True)
        root.addWidget(self.db_label)
        row = QHBoxLayout()
        export_btn = QPushButton("Export to JSON…")
        export_btn.clicked.connect(self.export_requested)
        import_btn = QPushButton("Import from JSON…")
        import_btn.clicked.connect(self.import_requested)
        row.addWidget(export_btn)
        row.addWidget(import_btn)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)

        for w in (self.goal_on, self.limit_on):
            w.toggled.connect(self._save)
        for w in (self.goal_minutes, self.limit_value, self.ratio):
            w.valueChanged.connect(self._save)
        for w in (self.strictness, self.theme):
            w.currentIndexChanged.connect(self._save)

    @staticmethod
    def _pair(check: QCheckBox, spin: QSpinBox) -> QWidget:
        holder = QWidget()
        lay = QHBoxLayout(holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(check)
        lay.addWidget(spin)
        lay.addStretch(1)
        check.toggled.connect(spin.setEnabled)
        return holder

    def set_db_path(self, path: str) -> None:
        self.db_label.setText(f"Saved automatically after every review in {path}")

    def refresh(self) -> None:
        self._loading = True
        s = self.store.settings
        # Level checkboxes reflect the datasets that exist right now.
        while self.levels_box.count():
            w = self.levels_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.level_checks.clear()
        active = set(self.store.active_level_keys())
        levels = self.store.available_levels()
        for language, level in levels:
            key = f"{language}/{level}"
            box = QCheckBox(f"{level} ({language})")
            box.setChecked(key in active)
            box.toggled.connect(self._save)
            self.levels_box.addWidget(box)
            self.level_checks[key] = box
        if not levels:
            self.levels_box.addWidget(label("No datasets found.", "muted"))

        self.goal_on.setChecked(s.daily_goal_minutes is not None)
        self.goal_minutes.setValue(s.daily_goal_minutes or 30)
        self.goal_minutes.setEnabled(s.daily_goal_minutes is not None)
        self.limit_on.setChecked(s.new_cards_per_day is not None)
        self.limit_value.setValue(15 if s.new_cards_per_day is None else s.new_cards_per_day)
        self.limit_value.setEnabled(s.new_cards_per_day is not None)
        self.ratio.setValue(s.reviews_per_new)
        self.strictness.setCurrentIndex(max(0, self.strictness.findData(s.strictness)))
        self.theme.setCurrentIndex(max(0, self.theme.findData(s.theme)))
        self._loading = False

    def _save(self) -> None:
        if self._loading:
            return
        chosen = [k for k, box in self.level_checks.items() if box.isChecked()]
        all_levels = len(chosen) == len(self.level_checks)
        new = replace(
            self.store.settings,
            active_levels=None if all_levels else chosen,
            daily_goal_minutes=self.goal_minutes.value() if self.goal_on.isChecked() else None,
            new_cards_per_day=self.limit_value.value() if self.limit_on.isChecked() else None,
            reviews_per_new=self.ratio.value(),
            strictness=self.strictness.currentData(),
            theme=self.theme.currentData(),
        )
        saved: Settings = self.store.save_settings(new)
        self.changed.emit(saved)

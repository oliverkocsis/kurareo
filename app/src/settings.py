"""Learner settings, stored as JSON values in the ``settings`` table."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, fields
from typing import Optional

from .checker import STRICTNESS_LEVELS

THEMES = ("system", "light", "dark")


@dataclass
class Settings:
    # None: every level that has a dataset. Otherwise a list of "language/LEVEL" keys.
    active_levels: Optional[list[str]] = None
    daily_goal_minutes: Optional[int] = 30  # None: off
    new_cards_per_day: Optional[int] = 15  # None: off (no limit)
    reviews_per_new: int = 2  # mix: up to this many due reviews after each new card
    strictness: str = "normal"
    theme: str = "system"

    def validated(self) -> "Settings":
        s = Settings(**asdict(self))
        if s.daily_goal_minutes is not None:
            s.daily_goal_minutes = max(1, int(s.daily_goal_minutes))
        if s.new_cards_per_day is not None:
            s.new_cards_per_day = max(0, int(s.new_cards_per_day))
        s.reviews_per_new = max(0, int(s.reviews_per_new))
        if s.strictness not in STRICTNESS_LEVELS:
            s.strictness = "normal"
        if s.theme not in THEMES:
            s.theme = "system"
        if s.active_levels is not None:
            s.active_levels = [str(k) for k in s.active_levels]
        return s


def level_key(language: str, level: str) -> str:
    return f"{language}/{level.upper()}"


def load_settings(conn: sqlite3.Connection) -> Settings:
    stored = {row["key"]: row["value"] for row in conn.execute("SELECT key, value FROM settings")}
    values = {}
    for f in fields(Settings):
        if f.name in stored:
            try:
                values[f.name] = json.loads(stored[f.name])
            except ValueError:
                pass
    try:
        return Settings(**values).validated()
    except (TypeError, ValueError):
        return Settings()


def save_settings(conn: sqlite3.Connection, settings: Settings) -> Settings:
    settings = settings.validated()
    with conn:
        conn.executemany(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            [(k, json.dumps(v)) for k, v in asdict(settings).items()],
        )
    return settings

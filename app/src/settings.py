"""Learner settings, stored as JSON values in the ``settings`` table.

Only a few things are the learner's choice. Everything about *how* to learn (batch size,
how many reviews come between new words, answer strictness, target retention) is fixed
in code so that the app decides.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, fields
from typing import Optional

THEMES = ("system", "light", "dark")
GOAL_STEP = 5  # the daily goal moves in 5-minute steps
GOAL_MAX = 600


@dataclass
class Settings:
    # None: every level that has a dataset. Otherwise a list of "language/LEVEL" keys.
    active_levels: Optional[list[str]] = None
    daily_goal_minutes: int = 30  # always on; changed in steps of GOAL_STEP
    theme: str = "system"

    def validated(self) -> "Settings":
        s = Settings(**asdict(self))
        try:
            minutes = int(s.daily_goal_minutes)
        except (TypeError, ValueError):  # an old "off" (null) or damaged value
            minutes = 30
        s.daily_goal_minutes = min(GOAL_MAX, max(GOAL_STEP, round(minutes / GOAL_STEP) * GOAL_STEP))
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
        write_settings(conn, settings)
    return settings


def write_settings(conn: sqlite3.Connection, settings: Settings) -> None:
    """Write validated settings inside the caller's transaction."""
    conn.executemany(
        "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        [(k, json.dumps(v)) for k, v in asdict(settings).items()],
    )

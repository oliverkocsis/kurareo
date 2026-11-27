"""Where the database and the curriculum live."""

from __future__ import annotations

import os
import sys
from pathlib import Path

DB_ENV = "DAILY_DUTCH_DB"
CURRICULUM_ENV = "DAILY_DUTCH_CURRICULUM"
DB_FILENAME = "daily-dutch.sqlite3"


def default_data_dir() -> Path:
    """Per-user application data directory for the current platform."""
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "Daily Dutch"
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA")
        return (Path(base) if base else home / "AppData" / "Roaming") / "Daily Dutch"
    base = os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else home / ".local" / "share") / "daily-dutch"


def default_db_path() -> Path:
    override = os.environ.get(DB_ENV)
    if override:
        return Path(override).expanduser()
    return default_data_dir() / DB_FILENAME


def default_curriculum_dir() -> Path:
    """The bundled curriculum: next to a frozen executable, or at the repo root."""
    override = os.environ.get(CURRICULUM_ENV)
    if override:
        return Path(override).expanduser()
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir) / "curriculum"
    here = Path(__file__).resolve().parent  # app/src
    repo_root = here.parent.parent
    for candidate in (here / "curriculum", here.parent / "curriculum", repo_root / "curriculum"):
        if candidate.is_dir():
            return candidate
    return repo_root / "curriculum"

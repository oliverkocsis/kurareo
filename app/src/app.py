"""Application entry point."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import APP_NAME, __version__
from .db import connect
from .lesson_content import load_lessons
from .loader import find_datasets, sync_curriculum
from .paths import default_curriculum_dir, default_db_path
from .store import Store


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="daily-dutch", description=APP_NAME)
    parser.add_argument("--db", type=Path, default=None, help="database file (default: per-user data dir)")
    parser.add_argument("--curriculum", type=Path, default=None, help="curriculum directory")
    parser.add_argument("--lesson-drafts", action="store_true", help="preview draft lessons for development")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def open_store(db_path: Path, curriculum_dir: Path) -> tuple[Store, list[str]]:
    """Open the database and bring the curriculum up to date. Returns warnings."""
    conn = connect(db_path)
    report = sync_curriculum(conn, curriculum_dir)
    warnings = list(report.warnings)
    if not find_datasets(curriculum_dir) and not conn.execute("SELECT 1 FROM cards LIMIT 1").fetchone():
        warnings.append(f"No dataset files were found in {curriculum_dir}.")
    return Store(conn), warnings


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")

    from PySide6.QtWidgets import QApplication, QMessageBox

    from .ui.main_window import MainWindow
    from .ui.theme import apply_theme

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)

    db_path = (args.db or default_db_path()).expanduser()
    curriculum_dir = (args.curriculum or default_curriculum_dir()).expanduser()
    store, warnings = open_store(db_path, curriculum_dir)
    lessons = load_lessons(store.conn, curriculum_dir, drafts=args.lesson_drafts)
    apply_theme(app, store.settings.theme)

    window = MainWindow(store, db_path, lessons)
    window.show()
    warnings.extend(lessons.warnings)
    if warnings:
        QMessageBox.warning(window, "Curriculum", "\n\n".join(warnings))
    code = app.exec()
    store.conn.close()
    return code


if __name__ == "__main__":
    raise SystemExit(main())

"""Export and import the learner's data as JSON.

The curriculum itself comes from the dataset files, so only learner data is
exported: settings, review state, review log and daily sessions. Import replaces
the learner data in the database; entries for cards that no longer exist are
skipped.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .settings import Settings, load_settings, save_settings

FORMAT = "daily-dutch-export"
FORMAT_VERSION = 2  # 2: FSRS stability and difficulty replace SM-2 ease


class TransferError(ValueError):
    pass


@dataclass
class ImportReport:
    states: int = 0
    logs: int = 0
    days: int = 0
    skipped: int = 0


def _memory(s: dict) -> tuple[float, float]:
    """FSRS (stability, difficulty); version 1 exports used SM-2, so convert those."""
    if "stability" in s:
        return float(s["stability"]), float(s["difficulty"])
    interval = float(s["interval_days"])
    if interval < 1:
        return 0.0, 0.0
    return interval, min(10.0, max(1.0, 5.3 + (2.5 - float(s["ease"])) * 3.3))


def export_data(conn: sqlite3.Connection) -> dict:
    def rows(sql: str) -> list[dict]:
        return [dict(r) for r in conn.execute(sql)]

    return {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "app_version": __version__,
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "settings": asdict(load_settings(conn)),
        "review_state": rows(
            "SELECT rs.card_id, c.english, c.dutch, rs.direction, rs.stability, rs.difficulty, rs.interval_days, rs.due_at, "
            "rs.reps, rs.lapses, rs.last_reviewed_at FROM review_state rs JOIN cards c ON c.id = rs.card_id "
            "WHERE rs.due_at IS NOT NULL ORDER BY rs.card_id, rs.direction"
        ),
        "review_log": rows(
            "SELECT card_id, timestamp, direction, result, answer, response_ms FROM review_log ORDER BY id"
        ),
        "daily_session": rows(
            "SELECT date, focus_unit_id, seconds_active, cards_reviewed, new_cards_added "
            "FROM daily_session ORDER BY date"
        ),
    }


def export_to_file(conn: sqlite3.Connection, path: Path) -> None:
    data = export_data(conn)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def import_data(conn: sqlite3.Connection, data: dict) -> ImportReport:
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise TransferError("This file is not a Daily Dutch export.")
    if int(data.get("version", 0)) > FORMAT_VERSION:
        raise TransferError("This export was made by a newer version of the app.")
    report = ImportReport()
    cards = {r[0] for r in conn.execute("SELECT id FROM cards")}
    units = {r[0] for r in conn.execute("SELECT id FROM units")}
    try:
        with conn:
            conn.execute("DELETE FROM review_log")
            conn.execute("DELETE FROM daily_session")
            conn.execute(
                "UPDATE review_state SET stability=0, difficulty=0, interval_days=0, due_at=NULL, reps=0, "
                "lapses=0, last_reviewed_at=NULL"
            )
            for s in data.get("review_state", []):
                if s.get("card_id") not in cards:
                    report.skipped += 1
                    continue
                conn.execute(
                    "UPDATE review_state SET stability=?, difficulty=?, interval_days=?, due_at=?, reps=?, lapses=?, "
                    "last_reviewed_at=? WHERE card_id=? AND direction=?",
                    (*_memory(s), float(s["interval_days"]), s.get("due_at"), int(s["reps"]),
                     int(s["lapses"]), s.get("last_reviewed_at"), s["card_id"], s["direction"]),
                )
                report.states += 1
            for entry in data.get("review_log", []):
                if entry.get("card_id") not in cards:
                    report.skipped += 1
                    continue
                conn.execute(
                    "INSERT INTO review_log(card_id, timestamp, direction, result, answer, response_ms) "
                    "VALUES (?,?,?,?,?,?)",
                    (entry["card_id"], float(entry["timestamp"]), entry["direction"], entry["result"],
                     entry.get("answer"), entry.get("response_ms")),
                )
                report.logs += 1
            for day in data.get("daily_session", []):
                focus = day.get("focus_unit_id")
                conn.execute(
                    "INSERT INTO daily_session(date, focus_unit_id, seconds_active, cards_reviewed, "
                    "new_cards_added) VALUES (?,?,?,?,?)",
                    (str(day["date"]), focus if focus in units else None, int(day.get("seconds_active", 0)),
                     int(day.get("cards_reviewed", 0)), int(day.get("new_cards_added", 0))),
                )
                report.days += 1
    except (KeyError, TypeError, ValueError, sqlite3.Error) as exc:
        raise TransferError(f"The export file is damaged: {exc}") from exc
    if isinstance(data.get("settings"), dict):
        try:
            known = {f.name for f in fields(Settings)}
            save_settings(conn, Settings(**{k: v for k, v in data["settings"].items() if k in known}))
        except TypeError:
            pass
    return report


def import_from_file(conn: sqlite3.Connection, path: Path) -> ImportReport:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise TransferError(f"Could not read {path}: {exc}") from exc
    return import_data(conn, data)


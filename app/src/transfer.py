"""Back up and restore local learner data in a versioned JSON format."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .db import DIRECTIONS
from .guided import RECALL_LIMIT
from .lesson_content import ID_PATTERN
from .loader import card_id, unit_id
from .settings import Settings, load_settings, write_settings

FORMAT = "daily-dutch-export"
FORMAT_VERSION = 3
SESSION_FIELDS = (
    "lesson_id", "version", "fingerprint", "recall", "position",
    "draft", "hint_used", "started_at", "completed_at",
)
ATTEMPT_FIELDS = (
    "lesson_id", "step_id", "result", "answer", "skip_reason", "hint_used",
    "source_visible", "modality", "timestamp", "response_ms",
)


class TransferError(ValueError):
    pass


@dataclass
class ImportReport:
    states: int = 0
    logs: int = 0
    days: int = 0
    skipped: int = 0
    lessons: int = 0
    attempts: int = 0


def _memory(s: dict) -> tuple[float, float]:
    """FSRS (stability, difficulty); version 1 exports used SM-2, so convert those."""
    if "stability" in s:
        return float(s["stability"]), float(s["difficulty"])
    interval = float(s["interval_days"])
    if interval < 1:
        return 0.0, 0.0
    return interval, min(10.0, max(1.0, 5.3 + (2.5 - float(s["ease"])) * 3.3))


def export_data(conn: sqlite3.Connection) -> dict:
    # One read snapshot keeps attempts and their session cursor in sync across app windows.
    conn.execute("SAVEPOINT export_snapshot")
    try:
        return _export_snapshot(conn)
    finally:
        conn.execute("RELEASE export_snapshot")


def _export_snapshot(conn: sqlite3.Connection) -> dict:
    def rows(sql: str) -> list[dict]:
        return [dict(r) for r in conn.execute(sql)]

    sessions = rows("SELECT * FROM guided_sessions ORDER BY lesson_id")
    for session in sessions:
        session["recall"] = json.loads(session["recall"])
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
        "batch_cards": rows("SELECT card_id, position, recalled FROM batch_cards ORDER BY position"),
        "retired_units": rows("SELECT * FROM units WHERE retired=1 ORDER BY id"),
        "retired_cards": rows(
            "SELECT c.* FROM cards c JOIN units u ON u.id=c.unit_id "
            "WHERE c.retired=1 OR u.retired=1 ORDER BY c.id"
        ),
        "guided_sessions": sessions,
        "guided_attempts": rows("SELECT * FROM guided_attempts ORDER BY lesson_id, timestamp, step_id"),
    }


def export_to_file(conn: sqlite3.Connection, path: Path) -> None:
    data = export_data(conn)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _insert(conn: sqlite3.Connection, table: str, fields: tuple[str, ...], values: tuple) -> None:
    columns = ", ".join(fields)
    placeholders = ", ".join("?" for _ in fields)
    conn.execute(f"INSERT INTO {table}({columns}) VALUES ({placeholders})", values)


def _restore_retired(conn: sqlite3.Connection, data: dict) -> None:
    for unit in data.get("retired_units", []):
        uid = unit_id(unit["language"], unit["level"], unit["title"])
        if unit["id"] != uid:
            raise ValueError(f"invalid retired unit ID {unit['id']!r}")
        conn.execute(
            "INSERT OR IGNORE INTO units(id, language, level, title, position, retired) VALUES (?,?,?,?,?,1)",
            (uid, unit["language"], unit["level"], unit["title"], int(unit["position"])),
        )
    for card in data.get("retired_cards", []):
        parent = conn.execute(
            "SELECT language, level, title FROM units WHERE id=?", (card["unit_id"],)
        ).fetchone()
        if parent is None:
            raise ValueError(f"missing unit for retired card {card['id']!r}")
        cid = card_id(*parent, card["dutch"], card["english"])
        if card["id"] != cid:
            raise ValueError(f"invalid retired card ID {card['id']!r}")
        conn.execute(
            "INSERT INTO cards(id, unit_id, position, english, dutch, type, example_nl, example_en, forms, retired) "
            "VALUES (?,?,?,?,?,?,?,?,?,1) ON CONFLICT(id) DO NOTHING",
            (cid, card["unit_id"], int(card["position"]), card["english"], card["dutch"], card["type"],
             card.get("example_nl"), card.get("example_en"), card.get("forms")),
        )
        conn.executemany(
            "INSERT OR IGNORE INTO review_state(card_id, direction) VALUES (?,?)",
            [(cid, direction) for direction in DIRECTIONS],
        )


def _number(value) -> bool:
    return type(value) in (float, int) and math.isfinite(value)


def _restore_guided(conn: sqlite3.Connection, data: dict, report: ImportReport) -> None:
    for row in data.get("guided_sessions", []):
        lesson_id, version, digest, recall, position, draft, hint, started, completed = (
            row[key] for key in SESSION_FIELDS
        )
        if not (
            isinstance(lesson_id, str) and ID_PATTERN.fullmatch(lesson_id)
            and type(version) is int and version > 0
            and isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest)
            and type(position) is int and position >= 0
            and isinstance(draft, str) and hint in (0, 1)
            and _number(started) and (completed is None or (_number(completed) and completed >= started))
            and isinstance(recall, list) and len(recall) <= RECALL_LIMIT
        ):
            raise ValueError(f"invalid guided session {lesson_id!r}")
        card_ids = set()
        for item in recall:
            cid = item["card_id"]
            if not (
                isinstance(cid, str) and re.fullmatch(r"[a-f0-9]{16}", cid) and cid not in card_ids
                and item["direction"] in DIRECTIONS and _number(item["due_at"])
                and type(item["reps"]) is int and item["reps"] >= 0
                and (item["last_reviewed_at"] is None or _number(item["last_reviewed_at"]))
            ):
                raise ValueError(f"invalid recall item in {lesson_id!r}")
            card_ids.add(cid)
        _insert(conn, "guided_sessions", SESSION_FIELDS, (
            lesson_id, version, digest, json.dumps(recall), position, draft, hint, started, completed,
        ))
        report.lessons += 1
    for row in data.get("guided_attempts", []):
        values = tuple(row[key] for key in ATTEMPT_FIELDS)
        lesson_id, step_id, result, answer, reason, hint, source, modality, stamp, duration = values
        if not (
            isinstance(step_id, str) and ID_PATTERN.fullmatch(step_id)
            and hint in (0, 1) and source in (0, 1) and modality in ("typed", "choice")
            and _number(stamp) and type(duration) is int and duration >= 0
        ):
            raise ValueError(f"invalid attempt in {lesson_id!r}")
        if result == "skipped":
            valid_answer = isinstance(reason, str) and reason.strip() and answer is None
        else:
            valid_answer = isinstance(answer, str) and answer.strip() and reason is None
        if not valid_answer:
            raise ValueError(f"invalid answer for {step_id!r}")
        _insert(conn, "guided_attempts", ATTEMPT_FIELDS, values)
        report.attempts += 1


def import_data(conn: sqlite3.Connection, data: dict) -> ImportReport:
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise TransferError("This file is not a Daily Dutch export.")
    report = ImportReport()
    try:
        version = int(data["version"])
        if version > FORMAT_VERSION:
            raise TransferError("This export was made by a newer version of the app.")
        if version < 1:
            raise ValueError(f"invalid export version {version}")
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if version == 3:
                _restore_retired(conn, data)
            cards = {r[0] for r in conn.execute("SELECT id FROM cards")}
            units = {r[0] for r in conn.execute("SELECT id FROM units")}
            conn.execute("DELETE FROM guided_attempts")
            conn.execute("DELETE FROM guided_sessions")
            conn.execute("DELETE FROM batch_cards")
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
            if version == 3:
                for entry in data.get("batch_cards", []):
                    if entry["card_id"] not in cards:
                        report.skipped += 1
                        continue
                    _insert(conn, "batch_cards", ("card_id", "position", "recalled"),
                            (entry["card_id"], int(entry["position"]), int(entry["recalled"])))
                _restore_guided(conn, data, report)
            if isinstance(data.get("settings"), dict):
                known = {f.name for f in fields(Settings)}
                settings = Settings(**{k: v for k, v in data["settings"].items() if k in known})
                write_settings(conn, settings.validated())
    except TransferError:
        raise
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, sqlite3.Error) as exc:
        raise TransferError(f"The export file is damaged: {exc}") from exc
    return report


def import_from_file(conn: sqlite3.Connection, path: Path) -> ImportReport:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise TransferError(f"Could not read {path}: {exc}") from exc
    return import_data(conn, data)


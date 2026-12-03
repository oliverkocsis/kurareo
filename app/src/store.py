"""Data access for the trainer. Every write commits immediately (auto-save)."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Iterable, Optional

from .db import DIRECTIONS
from .loader import level_index
from .scheduler import DAY, LEARN_SECONDS, LEARNED_INTERVAL_DAYS, CardState, Rating
from .settings import Settings, level_key, load_settings, save_settings


@dataclass(frozen=True)
class Unit:
    id: str
    language: str
    level: str
    title: str
    position: int
    source_title: Optional[str] = None
    source_url: Optional[str] = None
    source_published_at: Optional[str] = None
    reading: Optional[str] = None

    @property
    def level_key(self) -> str:
        return level_key(self.language, self.level)

    @property
    def sort_key(self) -> tuple:
        return (self.language, level_index(self.level), self.level, self.position)

    @property
    def is_daily_content(self) -> bool:
        return self.reading is not None


@dataclass(frozen=True)
class Card:
    id: str
    unit_id: str
    position: int
    english: str
    dutch: str
    type: str
    example_nl: Optional[str]
    forms: Optional[str]
    example_en: Optional[str] = None  # English translation of example_nl


@dataclass(frozen=True)
class DueEntry:
    card: Card
    direction: str
    state: CardState


@dataclass
class Daily:
    date: str
    focus_unit_id: Optional[str] = None
    seconds_active: int = 0
    cards_reviewed: int = 0
    new_cards_added: int = 0
    stage: Optional[str] = None  # daily-content session stage: remember | understand | improve


@dataclass(frozen=True)
class BatchEntry:
    card: Card
    introduced: bool  # shown in Learn
    recalled: bool  # the recalls right after learning are done
    verified: bool  # answered right in both directions (graduated)


@dataclass(frozen=True)
class UnitProgress:
    unit: Unit
    total: int
    introduced: int
    learned: int


_CARD_COLS = "c.id, c.unit_id, c.position, c.english, c.dutch, c.type, c.example_nl, c.forms, c.example_en"
_STATE_COLS = "rs.direction, rs.stability, rs.difficulty, rs.interval_days, rs.due_at, rs.reps, rs.lapses, rs.last_reviewed_at"


def _card(row: sqlite3.Row) -> Card:
    return Card(row["id"], row["unit_id"], row["position"], row["english"], row["dutch"],
                row["type"], row["example_nl"], row["forms"], row["example_en"])


def _state(row: sqlite3.Row) -> CardState:
    return CardState(row["stability"], row["difficulty"], row["interval_days"], row["due_at"], row["reps"], row["lapses"],
                     row["last_reviewed_at"])


_UNIT_COLS = "id, language, level, title, position, source_title, source_url, source_published_at, reading"


def _unit(row: sqlite3.Row) -> Unit:
    return Unit(row["id"], row["language"], row["level"], row["title"], row["position"],
                row["source_title"], row["source_url"], row["source_published_at"], row["reading"])


def local_date(ts: float) -> str:
    return datetime.fromtimestamp(ts).date().isoformat()


class Store:
    def __init__(self, conn: sqlite3.Connection, clock: Callable[[], float] = time.time):
        self.conn = conn
        self.clock = clock
        self._settings: Optional[Settings] = None

    # ----------------------------------------------------------------- settings
    @property
    def settings(self) -> Settings:
        if self._settings is None:
            self._settings = load_settings(self.conn)
        return self._settings

    def reload_settings(self) -> Settings:
        self._settings = None
        return self.settings

    def save_settings(self, settings: Settings) -> Settings:
        self._settings = save_settings(self.conn, settings)
        return self._settings

    def today(self, now: Optional[float] = None) -> str:
        return local_date(self.clock() if now is None else now)

    # ------------------------------------------------------------------- levels
    def available_levels(self) -> list[tuple[str, str]]:
        """(language, level) pairs that have cards, in curriculum order."""
        rows = self.conn.execute(
            "SELECT DISTINCT u.language, u.level FROM units u JOIN cards c ON c.unit_id = u.id "
            "WHERE u.retired = 0 AND c.retired = 0"
        ).fetchall()
        return sorted(((r[0], r[1]) for r in rows), key=lambda p: (p[0], level_index(p[1]), p[1]))

    def active_level_keys(self) -> list[str]:
        available = [level_key(lang, lvl) for lang, lvl in self.available_levels()]
        chosen = self.settings.active_levels
        if chosen is None:
            return available
        return [k for k in available if k in set(chosen)]

    def _active_sql(self, alias: str = "u") -> tuple[str, list[str]]:
        keys = self.active_level_keys()
        if not keys:
            return "0", []
        marks = ",".join("?" * len(keys))
        return f"({alias}.language || '/' || {alias}.level) IN ({marks})", keys

    # -------------------------------------------------------------------- units
    def units_in_order(self, *, active_only: bool = False) -> list[Unit]:
        rows = self.conn.execute(
            f"SELECT {_UNIT_COLS} FROM units WHERE retired = 0"
        ).fetchall()
        units = sorted((_unit(r) for r in rows), key=lambda u: u.sort_key)
        if active_only:
            active = set(self.active_level_keys())
            units = [u for u in units if u.level_key in active]
        return units

    def unit(self, unit_id: Optional[str]) -> Optional[Unit]:
        if not unit_id:
            return None
        row = self.conn.execute(
            f"SELECT {_UNIT_COLS} FROM units WHERE id = ?", (unit_id,)
        ).fetchone()
        return _unit(row) if row else None

    # Cards that were never introduced and are not reserved by the current batch.
    _UNUSED = (
        "c.retired = 0 AND NOT EXISTS "
        "(SELECT 1 FROM review_state rs WHERE rs.card_id = c.id AND rs.due_at IS NOT NULL) "
        "AND NOT EXISTS (SELECT 1 FROM batch_cards b WHERE b.card_id = c.id)"
    )

    def unintroduced_counts(self) -> dict[str, int]:
        rows = self.conn.execute(
            f"SELECT c.unit_id, COUNT(*) FROM cards c WHERE {self._UNUSED} GROUP BY c.unit_id"
        ).fetchall()
        return {r[0]: r[1] for r in rows}

    def next_new_card(self, unit_id: str) -> Optional[Card]:
        row = self.conn.execute(
            f"SELECT {_CARD_COLS} FROM cards c WHERE c.unit_id = ? AND {self._UNUSED} "
            "ORDER BY c.position LIMIT 1",
            (unit_id,),
        ).fetchone()
        return _card(row) if row else None

    # ------------------------------------------------------------------- batch
    def batch(self) -> list[BatchEntry]:
        """The current batch in order (cards of inactive levels and retired cards are left out)."""
        active, keys = self._active_sql()
        rows = self.conn.execute(
            f"SELECT {_CARD_COLS}, b.recalled, "
            "(SELECT COUNT(*) FROM review_state rs WHERE rs.card_id = c.id AND rs.due_at IS NOT NULL) AS introduced, "
            "(SELECT COUNT(*) FROM review_state rs WHERE rs.card_id = c.id AND rs.due_at IS NOT NULL "
            " AND rs.interval_days >= 1) AS graduated "
            "FROM batch_cards b JOIN cards c ON c.id = b.card_id JOIN units u ON u.id = c.unit_id "
            f"WHERE c.retired = 0 AND u.retired = 0 AND {active} ORDER BY b.position",
            keys,
        ).fetchall()
        return [BatchEntry(_card(r), r["introduced"] > 0, bool(r["recalled"]), r["graduated"] >= len(DIRECTIONS))
                for r in rows]

    def add_to_batch(self, card_id: str) -> None:
        with self.conn:
            position = self.conn.execute("SELECT COALESCE(MAX(position), -1) + 1 FROM batch_cards").fetchone()[0]
            self.conn.execute("INSERT OR IGNORE INTO batch_cards(card_id, position) VALUES (?, ?)",
                              (card_id, position))

    def clear_batch(self) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM batch_cards")

    def mark_recalled(self, card_id: str) -> None:
        with self.conn:
            self.conn.execute("UPDATE batch_cards SET recalled = 1 WHERE card_id = ?", (card_id,))

    def card(self, card_id: str) -> Optional[Card]:
        row = self.conn.execute(f"SELECT {_CARD_COLS} FROM cards c WHERE c.id = ?", (card_id,)).fetchone()
        return _card(row) if row else None

    # ------------------------------------------------------------- review state
    def get_state(self, card_id: str, direction: str) -> CardState:
        row = self.conn.execute(
            f"SELECT {_STATE_COLS} FROM review_state rs WHERE rs.card_id = ? AND rs.direction = ?",
            (card_id, direction),
        ).fetchone()
        return _state(row) if row else CardState()

    def _query_entries(self, where: str, params: Iterable, order: str, limit: int) -> list[DueEntry]:
        active, keys = self._active_sql()
        rows = self.conn.execute(
            f"SELECT {_CARD_COLS}, {_STATE_COLS} FROM review_state rs "
            "JOIN cards c ON c.id = rs.card_id JOIN units u ON u.id = c.unit_id "
            f"WHERE c.retired = 0 AND u.retired = 0 AND {active} AND rs.due_at IS NOT NULL AND {where} "
            f"ORDER BY {order} LIMIT ?",
            (*keys, *params, limit),
        ).fetchall()
        return [DueEntry(_card(r), r["direction"], _state(r)) for r in rows]

    def due_entries(self, now: float, limit: int = 10) -> list[DueEntry]:
        """Due cards: in-session learning first, then oldest due day, weakest first."""
        return self._query_entries(
            "rs.due_at <= ?", (now,),
            "(rs.interval_days < 1) DESC, "
            "CASE WHEN rs.interval_days < 1 THEN rs.due_at END ASC, "
            f"CAST(rs.due_at / {DAY} AS INTEGER) ASC, rs.difficulty DESC, rs.lapses DESC, rs.due_at ASC",
            limit,
        )

    def upcoming_learning(self, now: float, limit: int = 5) -> list[DueEntry]:
        """Learning cards that come due later in this session, soonest first."""
        return self._query_entries("rs.due_at > ? AND rs.interval_days < 1", (now,), "rs.due_at ASC", limit)

    def soonest_entries(self, now: float, limit: int = 50) -> list[DueEntry]:
        """Introduced cards that aren't due yet, soonest first (for extra practice)."""
        return self._query_entries("rs.due_at > ?", (now,), "rs.due_at ASC, rs.difficulty DESC", limit)

    def due_count(self, now: float) -> int:
        active, keys = self._active_sql()
        return self.conn.execute(
            "SELECT COUNT(*) FROM review_state rs JOIN cards c ON c.id = rs.card_id "
            f"JOIN units u ON u.id = c.unit_id WHERE c.retired = 0 AND u.retired = 0 AND {active} "
            "AND rs.due_at IS NOT NULL AND rs.due_at <= ?",
            (*keys, now),
        ).fetchone()[0]

    def has_introduced(self) -> bool:
        return bool(self._query_entries("1", (), "rs.due_at", 1))

    def introduce_card(self, card_id: str, now: float, today: str) -> None:
        """Mark a new card as introduced: both directions get tested a little later."""
        with self.conn:
            for offset, direction in enumerate(DIRECTIONS, start=1):
                self.conn.execute(
                    "UPDATE review_state SET due_at = ?, interval_days = 0, reps = 0 "
                    "WHERE card_id = ? AND direction = ? AND due_at IS NULL",
                    (now + offset * LEARN_SECONDS, card_id, direction),
                )
            self._bump_daily(today, new=1)

    def record_review(self, card_id: str, direction: str, state: CardState, rating: Rating,
                      answer: str, response_ms: Optional[int], now: float, today: str,
                      seconds: int = 0) -> None:
        """Save the new state, the log entry and today's counters in one transaction."""
        with self.conn:
            self.conn.execute(
                "UPDATE review_state SET stability=?, difficulty=?, interval_days=?, due_at=?, reps=?, lapses=?, "
                "last_reviewed_at=? WHERE card_id=? AND direction=?",
                (state.stability, state.difficulty, state.interval_days, state.due_at, state.reps, state.lapses,
                 state.last_reviewed_at, card_id, direction),
            )
            self.conn.execute(
                "INSERT INTO review_log(card_id, timestamp, direction, result, answer, response_ms) "
                "VALUES (?,?,?,?,?,?)",
                (card_id, now, direction, Rating(rating).name.lower(), answer, response_ms),
            )
            self._bump_daily(today, reviewed=1, seconds=seconds)

    # -------------------------------------------------------------------- daily
    def daily(self, date: str) -> Daily:
        row = self.conn.execute(
            "SELECT date, focus_unit_id, seconds_active, cards_reviewed, new_cards_added, stage "
            "FROM daily_session WHERE date = ?", (date,)
        ).fetchone()
        return Daily(*row) if row else Daily(date)

    def set_stage(self, date: str, stage: Optional[str]) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO daily_session(date, stage) VALUES (?, ?) "
                "ON CONFLICT(date) DO UPDATE SET stage = excluded.stage",
                (date, stage),
            )

    def _bump_daily(self, date: str, *, seconds: int = 0, reviewed: int = 0, new: int = 0) -> None:
        self.conn.execute(
            "INSERT INTO daily_session(date, seconds_active, cards_reviewed, new_cards_added) VALUES (?,?,?,?) "
            "ON CONFLICT(date) DO UPDATE SET seconds_active = seconds_active + excluded.seconds_active, "
            "cards_reviewed = cards_reviewed + excluded.cards_reviewed, "
            "new_cards_added = new_cards_added + excluded.new_cards_added",
            (date, seconds, reviewed, new),
        )

    def bump_new_card(self, date: str) -> None:
        with self.conn:
            self._bump_daily(date, new=1)

    def add_active_seconds(self, date: str, seconds: int) -> None:
        if seconds > 0:
            with self.conn:
                self._bump_daily(date, seconds=seconds)

    def set_focus(self, date: str, unit_id: Optional[str]) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO daily_session(date, focus_unit_id) VALUES (?, ?) "
                "ON CONFLICT(date) DO UPDATE SET focus_unit_id = excluded.focus_unit_id",
                (date, unit_id),
            )

    def last_focus_before(self, date: str) -> Optional[str]:
        row = self.conn.execute(
            "SELECT focus_unit_id FROM daily_session WHERE date < ? AND focus_unit_id IS NOT NULL "
            "ORDER BY date DESC LIMIT 1", (date,)
        ).fetchone()
        return row[0] if row else None

    # --------------------------------------------------------------- curriculum
    def unit_progress(self) -> list[UnitProgress]:
        rows = self.conn.execute(
            "SELECT c.unit_id, COUNT(*) AS total, "
            "SUM(CASE WHEN intro > 0 THEN 1 ELSE 0 END) AS introduced, "
            "SUM(CASE WHEN learned = 2 THEN 1 ELSE 0 END) AS learned FROM ("
            "  SELECT c.id, c.unit_id, "
            "  SUM(rs.due_at IS NOT NULL) AS intro, "
            f"  SUM(rs.interval_days >= {LEARNED_INTERVAL_DAYS}) AS learned "
            "  FROM cards c LEFT JOIN review_state rs ON rs.card_id = c.id "
            "  WHERE c.retired = 0 GROUP BY c.id) c GROUP BY c.unit_id"
        ).fetchall()
        stats = {r["unit_id"]: (r["total"], r["introduced"], r["learned"]) for r in rows}
        return [UnitProgress(u, *stats.get(u.id, (0, 0, 0))) for u in self.units_in_order()]

    def cards_in_order(self, unit_id: str) -> list[Card]:
        """A unit's cards in dataset order, retired ones left out (for a daily-content pass)."""
        rows = self.conn.execute(
            f"SELECT {_CARD_COLS} FROM cards c WHERE c.unit_id = ? AND c.retired = 0 ORDER BY c.position",
            (unit_id,),
        ).fetchall()
        return [_card(r) for r in rows]

    def unit_cards(self, unit_id: str) -> list[tuple[Card, dict[str, CardState]]]:
        rows = self.conn.execute(
            f"SELECT {_CARD_COLS}, {_STATE_COLS} FROM cards c "
            "JOIN review_state rs ON rs.card_id = c.id WHERE c.unit_id = ? AND c.retired = 0 "
            "ORDER BY c.position, rs.direction",
            (unit_id,),
        ).fetchall()
        out: dict[str, tuple[Card, dict[str, CardState]]] = {}
        for r in rows:
            entry = out.setdefault(r["id"], (_card(r), {}))
            entry[1][r["direction"]] = _state(r)
        return list(out.values())

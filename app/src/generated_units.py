"""Version 1 generated lesson validation and atomic storage."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import contextmanager, suppress

from .db import DIRECTIONS
from .loader import CARD_TYPES, LEVEL_ORDER

SCHEMA_VERSION = 1
MAX_INPUT = 1800
MIN_CARDS, MAX_CARDS = 4, 6


class UnitError(ValueError):
    """Invalid generation input or unit payload."""


def object_fields(value, fields) -> dict:
    if not isinstance(value, dict) or set(value) != set(fields):
        raise UnitError(f"Expected an object with fields: {', '.join(fields)}.")
    return value


def line(value, limit: int, field: str) -> str:
    if not isinstance(value, str) or any(unicodedata.category(c).startswith("C") for c in value):
        raise UnitError(f"{field} must be plain, single-line text.")
    value = " ".join(unicodedata.normalize("NFC", value).split())
    if not value or len(value) > limit:
        raise UnitError(f"{field} must contain 1–{limit} characters.")
    return value


def choice(value, options, field: str) -> str:
    if value not in options:
        raise UnitError(f"{field} must be one of: {', '.join(options)}.")
    return value


def items(value, lowest: int, highest: int, field: str) -> list:
    if not isinstance(value, list) or not lowest <= len(value) <= highest:
        raise UnitError(f"{field} must contain {lowest}–{highest} items.")
    return value


def validate_input(mode: str, submitted: str, level: str) -> str:
    choice(mode, ("topic", "source"), "Input type")
    choice(level, LEVEL_ORDER, "Level")
    submitted = submitted.strip()
    if not 1 <= len(submitted) <= MAX_INPUT:
        raise UnitError(f"Enter a topic or excerpt of up to {MAX_INPUT:,} characters.")
    return submitted


def validate_objective(value, level: str) -> dict:
    value = object_fields(value, ("title", "level", "objective"))
    if value["level"] != level:
        raise UnitError("The objective level does not match the selected level.")
    return {
        "title": line(value["title"], 70, "Title"),
        "level": choice(value["level"], LEVEL_ORDER, "Level"),
        "objective": line(value["objective"], 200, "Objective"),
    }


def validate_card(value) -> dict:
    value = object_fields(value, ("id", "type", "dutch", "english", "example_nl", "example_en", "forms"))
    card_id = line(value["id"], 3, "Card ID")
    if not re.fullmatch(r"v[1-6]", card_id):
        raise UnitError("Card IDs must be v1 through v6.")
    card = {
        "id": card_id,
        "type": choice(value["type"], CARD_TYPES, "Card type"),
        "dutch": line(value["dutch"], 85, "Dutch answer"),
        "english": line(value["english"], 85, "English answer"),
        "example_nl": line(value["example_nl"], 220, "Dutch example"),
        "example_en": line(value["example_en"], 220, "English example"),
        "forms": None if value["forms"] is None else line(value["forms"], 85, "Forms"),
    }
    if any(re.search(r"[\[\]{}<>]", card[key]) for key in ("dutch", "english")):
        raise UnitError("Vocabulary answers must be literal words or phrases, not fill-in templates.")
    return card


def validate_cards(value) -> list[dict]:
    cards = [validate_card(card) for card in items(value, MIN_CARDS, MAX_CARDS, "Vocabulary")]
    if {card["id"] for card in cards} != {f"v{n}" for n in range(1, len(cards) + 1)}:
        raise UnitError("Vocabulary IDs must be unique and consecutive starting at v1.")
    for key in ("dutch", "english"):
        answers = [part.strip().casefold() for card in cards for part in card[key].split("/")]
        if not all(answers) or len(set(answers)) != len(answers):
            raise UnitError(f"Each {key} answer must be distinct and nonempty.")
    return sorted(cards, key=lambda card: card["id"])


def validate_task(value, card_ids: set[str]) -> dict:
    value = object_fields(value, ("id", "mode", "prompt", "uses", "criteria", "sample_nl"))
    if value["id"] != "task":
        raise UnitError("The production task ID must be task.")
    uses = [line(card_id, 3, "Task vocabulary ID") for card_id in items(value["uses"], 2, 4, "Task vocabulary")]
    if len(set(uses)) != len(uses) or not set(uses) <= card_ids:
        raise UnitError("The task must use distinct vocabulary IDs from the unit.")
    criteria = [line(item, 140, "Success criterion") for item in items(value["criteria"], 2, 4, "Success criteria")]
    if len({item.casefold() for item in criteria}) != len(criteria):
        raise UnitError("Success criteria must be distinct.")
    return {
        "id": "task",
        "mode": choice(value["mode"], ("speaking", "writing"), "Task mode"),
        "prompt": line(value["prompt"], 330, "Task prompt"),
        "uses": sorted(uses),
        "criteria": criteria,
        "sample_nl": line(value["sample_nl"], 440, "Sample answer"),
    }


def validate_unit(value) -> dict:
    value = object_fields(value, ("version", "title", "level", "objective", "cards", "task"))
    if type(value["version"]) is not int or value["version"] != SCHEMA_VERSION:
        raise UnitError("Unsupported generated unit version.")
    objective = validate_objective({k: value[k] for k in ("title", "level", "objective")}, value["level"])
    cards = validate_cards(value["cards"])
    task = validate_task(value["task"], {card["id"] for card in cards})
    return {"version": SCHEMA_VERSION, **objective, "cards": cards, "task": task}


@contextmanager
def _unit_transaction(conn: sqlite3.Connection):
    conn.execute("SAVEPOINT import_generated_unit")
    try:
        yield
        conn.execute("RELEASE import_generated_unit")
    except BaseException:
        # Some SQLite I/O errors already roll back the transaction.
        with suppress(sqlite3.Error):
            conn.execute("ROLLBACK TO import_generated_unit")
            conn.execute("RELEASE import_generated_unit")
        raise


def import_unit(conn: sqlite3.Connection, payload) -> tuple[str, bool]:
    """Return (unit ID, created); exact reimports never write to cards or progress."""
    unit = validate_unit(payload)
    canonical = json.dumps(unit, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    unit_id = "ai-" + hashlib.sha256(canonical.encode()).hexdigest()
    with _unit_transaction(conn):
        # Start with a write, not a read, so concurrent imports serialize in SQLite.
        inserted = conn.execute(
            "INSERT INTO units(id, language, level, title, position) "
            "SELECT ?, 'nl', ?, ?, COALESCE(MAX(position) + 1, 0) FROM units WHERE language='nl' AND level=? "
            "ON CONFLICT(id) DO NOTHING",
            (unit_id, unit["level"], unit["title"], unit["level"]),
        ).rowcount
        if not inserted:
            row = conn.execute("SELECT payload FROM generated_units WHERE unit_id=?", (unit_id,)).fetchone()
            if row is None or row["payload"] != canonical:
                raise UnitError("This unit ID is already in use by different content.")
            return unit_id, False
        conn.execute("INSERT INTO generated_units(unit_id, payload) VALUES (?, ?)", (unit_id, canonical))
        for position, card in enumerate(unit["cards"]):
            card_id = f"{unit_id}:{card['id']}"
            conn.execute(
                "INSERT INTO cards(id, unit_id, position, english, dutch, type, example_nl, example_en, forms) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (card_id, unit_id, position, card["english"], card["dutch"], card["type"],
                 card["example_nl"], card["example_en"], card["forms"]),
            )
            conn.executemany("INSERT INTO review_state(card_id, direction) VALUES (?, ?)",
                             [(card_id, direction) for direction in DIRECTIONS])
    return unit_id, True


def load_unit(conn: sqlite3.Connection, unit_id: str) -> dict | None:
    row = conn.execute("SELECT payload FROM generated_units WHERE unit_id=?", (unit_id,)).fetchone()
    return json.loads(row["payload"]) if row else None

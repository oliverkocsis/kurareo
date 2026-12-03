"""Load the read-only curriculum (``curriculum/*/*/dataset.yaml``) into the database.

The first start imports every dataset. Later starts re-import a dataset only when
its file hash changed: new cards are added and text is updated by id, while review
state and history stay untouched. Cards that disappear from a dataset are marked
retired instead of being deleted, so their history survives.
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .db import DIRECTIONS

log = logging.getLogger(__name__)

LEVEL_ORDER = ("A1", "A2", "B1", "B2", "C1", "C2")
CARD_TYPES = ("word", "phrase", "vocab", "comprehension", "cloze")

try:  # libyaml is several times faster when available
    _YamlLoader = yaml.CSafeLoader
except AttributeError:  # pragma: no cover
    _YamlLoader = yaml.SafeLoader


class DatasetError(ValueError):
    pass


@dataclass
class LoadReport:
    datasets_imported: list[str] = field(default_factory=list)
    datasets_unchanged: list[str] = field(default_factory=list)
    cards_added: int = 0
    cards_updated: int = 0
    cards_retired: int = 0
    warnings: list[str] = field(default_factory=list)


def level_index(level: str) -> int:
    try:
        return LEVEL_ORDER.index(level.upper())
    except ValueError:
        return len(LEVEL_ORDER)


def _stable_id(*parts: str) -> str:
    raw = "\x1f".join(p.strip() for p in parts)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def unit_id(language: str, level: str, title: str) -> str:
    return _stable_id("unit", language, level.upper(), title)


def card_id(language: str, level: str, unit_title: str, dutch: str, english: str) -> str:
    return _stable_id("card", language, level.upper(), unit_title, dutch, english)


def find_datasets(curriculum_dir: Path) -> list[Path]:
    return sorted(Path(curriculum_dir).glob("**/dataset.yaml"))


def file_hash(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _opt_str(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def parse_dataset(path: Path) -> dict:
    """Read and validate one dataset file. Returns a normalised dict."""
    with open(path, encoding="utf-8") as fh:
        data = yaml.load(fh, Loader=_YamlLoader)
    if not isinstance(data, dict):
        raise DatasetError(f"{path}: top level must be a mapping")
    level = str(data.get("level", "")).strip().upper()
    language = str(data.get("language", "")).strip().lower()
    if not level or not language:
        raise DatasetError(f"{path}: 'level' and 'language' are required")
    units_in = data.get("units") or []
    if not isinstance(units_in, list):
        raise DatasetError(f"{path}: 'units' must be a list")
    units = []
    for u_idx, unit in enumerate(units_in):
        title = str((unit or {}).get("title", "")).strip()
        if not title:
            raise DatasetError(f"{path}: unit #{u_idx + 1} has no title")
        source = _parse_source(path, title, unit.get("source"))
        reading = _opt_str(unit.get("reading"))
        cards = []
        for c_idx, card in enumerate(unit.get("cards") or []):
            english = str(card.get("english", "")).strip()
            dutch = str(card.get("dutch", "")).strip()
            if not english or not dutch:
                raise DatasetError(f"{path}: {title!r} card #{c_idx + 1} needs english and dutch")
            ctype = str(card.get("type", "word")).strip().lower()
            if ctype not in CARD_TYPES:
                raise DatasetError(f"{path}: {title!r} card {dutch!r} has unknown type {ctype!r}")
            cards.append(
                {
                    "english": english,
                    "dutch": dutch,
                    "type": ctype,
                    "example_nl": _opt_str(card.get("example_nl")),
                    "example_en": _opt_str(card.get("example_en")),
                    "forms": _opt_str(card.get("forms")),
                }
            )
        units.append({"title": title, "cards": cards, "source": source, "reading": reading})
    return {"level": level, "language": language, "units": units}


def _parse_source(path: Path, unit_title: str, raw) -> dict | None:
    """Validate a unit's optional ``source`` block (daily-content units only).

    A ``source`` is all-or-nothing: once present it must have every field, so a
    partially-fabricated or truncated source block fails the import instead of
    silently loading with a blank attribution.
    """
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise DatasetError(f"{path}: {unit_title!r} 'source' must be a mapping")
    title = _opt_str(raw.get("title"))
    url = _opt_str(raw.get("url"))
    published_at = _opt_str(raw.get("published_at"))
    if not (title and url and published_at):
        raise DatasetError(
            f"{path}: {unit_title!r} 'source' needs title, url and published_at"
        )
    return {"title": title, "url": url, "published_at": published_at}


def sync_curriculum(
    conn: sqlite3.Connection, curriculum_dir: Path, *, force: bool = False
) -> LoadReport:
    """Import every dataset whose file hash differs from the stored one."""
    report = LoadReport()
    curriculum_dir = Path(curriculum_dir)
    stored = {row["path"]: row["sha256"] for row in conn.execute("SELECT path, sha256 FROM datasets")}
    for path in find_datasets(curriculum_dir):
        rel = path.relative_to(curriculum_dir).as_posix()
        digest = file_hash(path)
        if not force and stored.get(rel) == digest:
            report.datasets_unchanged.append(rel)
            continue
        try:
            data = parse_dataset(path)
        except (DatasetError, yaml.YAMLError) as exc:
            report.warnings.append(str(exc))
            log.warning("Skipping dataset: %s", exc)
            continue
        with conn:  # one transaction per dataset
            _import_dataset(conn, data, report)
            conn.execute(
                "INSERT INTO datasets(path, language, level, sha256, imported_at) VALUES (?,?,?,?,?) "
                "ON CONFLICT(path) DO UPDATE SET language=excluded.language, level=excluded.level, "
                "sha256=excluded.sha256, imported_at=excluded.imported_at",
                (rel, data["language"], data["level"], digest, time.time()),
            )
        report.datasets_imported.append(rel)
    return report


def _import_dataset(conn: sqlite3.Connection, data: dict, report: LoadReport) -> None:
    language, level = data["language"], data["level"]
    existing_cards = {
        row["id"]
        for row in conn.execute(
            "SELECT c.id FROM cards c JOIN units u ON u.id = c.unit_id WHERE u.language=? AND u.level=?",
            (language, level),
        )
    }
    seen_units: set[str] = set()
    seen_cards: set[str] = set()
    for u_pos, unit in enumerate(data["units"]):
        uid = unit_id(language, level, unit["title"])
        if uid in seen_units:
            report.warnings.append(f"{language}/{level}: duplicate unit title {unit['title']!r} skipped")
            continue
        seen_units.add(uid)
        source = unit.get("source") or {}
        conn.execute(
            "INSERT INTO units(id, language, level, title, position, retired, "
            "source_title, source_url, source_published_at, reading) VALUES (?,?,?,?,?,0,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET title=excluded.title, position=excluded.position, retired=0, "
            "source_title=excluded.source_title, source_url=excluded.source_url, "
            "source_published_at=excluded.source_published_at, reading=excluded.reading",
            (uid, language, level, unit["title"], u_pos,
             source.get("title"), source.get("url"), source.get("published_at"), unit.get("reading")),
        )
        for c_pos, card in enumerate(unit["cards"]):
            cid = card_id(language, level, unit["title"], card["dutch"], card["english"])
            if cid in seen_cards:
                report.warnings.append(
                    f"{language}/{level}: duplicate card {card['dutch']!r} in {unit['title']!r} skipped"
                )
                continue
            seen_cards.add(cid)
            conn.execute(
                "INSERT INTO cards(id, unit_id, position, english, dutch, type, example_nl, example_en, forms, retired) "
                "VALUES (?,?,?,?,?,?,?,?,?,0) "
                "ON CONFLICT(id) DO UPDATE SET unit_id=excluded.unit_id, position=excluded.position, "
                "english=excluded.english, dutch=excluded.dutch, type=excluded.type, "
                "example_nl=excluded.example_nl, example_en=excluded.example_en, forms=excluded.forms, retired=0",
                (cid, uid, c_pos, card["english"], card["dutch"], card["type"], card["example_nl"],
                 card["example_en"], card["forms"]),
            )
            if cid in existing_cards:
                report.cards_updated += 1
            else:
                report.cards_added += 1
            conn.executemany(
                "INSERT OR IGNORE INTO review_state(card_id, direction) VALUES (?, ?)",
                [(cid, d) for d in DIRECTIONS],
            )
    gone = existing_cards - seen_cards
    if gone:
        conn.executemany("UPDATE cards SET retired=1 WHERE id=? AND retired=0", [(c,) for c in gone])
        report.cards_retired += len(gone)
    placeholders = ",".join("?" * len(seen_units)) or "''"
    conn.execute(
        f"UPDATE units SET retired=1 WHERE language=? AND level=? AND id NOT IN ({placeholders})",
        (language, level, *seen_units),
    )

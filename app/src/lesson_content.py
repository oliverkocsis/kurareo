"""Validate authored lessons and register trusted, immutable versions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .db import connect
from .loader import _YamlLoader, card_id, sync_curriculum

SCHEMA_VERSION = 1
STATUSES = ("draft", "reviewed", "approved", "rejected", "retired")
PHASE_TYPES = {"understand": "choice", "practice": "cloze", "apply": "free_response"}
ID_PATTERN = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


class LessonError(ValueError):
    pass


class LessonLoader(_YamlLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            raise yaml.constructor.ConstructorError(
                None, None, "duplicate mapping key", node.start_mark
            )
        return mapping


@dataclass(frozen=True)
class Lesson:
    id: str
    version: int
    status: str
    fingerprint: str
    body: dict

    @property
    def title(self) -> str:
        return self.body["title"]

    @property
    def objective(self) -> str:
        return self.body["competencies"][self.body["competency_ids"][0]]["can_do_nl"]


@dataclass
class LessonCatalog:
    current: list[Lesson] = field(default_factory=list)
    versions: dict[tuple[str, int], Lesson] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Record:
    data: dict
    path: str

    def fail(self, field: str, message: str):
        raise LessonError(f"{self.path}.{field}: {message}")

    def get(self, field: str, kind: type):
        value = self.data.get(field)
        if type(value) is not kind or (kind in (str, list) and not value):
            self.fail(field, f"expected non-empty {kind.__name__}" if kind in (str, list)
                      else f"expected {kind.__name__}")
        if kind is str and not value.strip():
            self.fail(field, "expected text")
        return value

    def choice(self, field: str, options):
        value = self.get(field, str)
        if value not in options:
            self.fail(field, f"expected one of {', '.join(options)}")
        return value

    def positive(self, field: str) -> int:
        value = self.get(field, int)
        if value <= 0:
            self.fail(field, "must be positive")
        return value

    def texts(self, field: str) -> list[str]:
        values = self.get(field, list)
        if any(not isinstance(value, str) or not value.strip() for value in values):
            self.fail(field, "expected a list of non-empty strings")
        if len(set(values)) != len(values):
            self.fail(field, "duplicate value")
        return values

    def refs(self, field: str, allowed) -> list[str]:
        values = self.texts(field)
        for value in values:
            if value not in allowed:
                self.fail(field, f"unknown reference {value!r}")
        return values

    def child(self, field: str) -> Record:
        return Record(self.get(field, dict), f"{self.path}.{field}")

    def records(self, field: str, seen: set[str]) -> dict[str, Record]:
        result = {}
        for index, value in enumerate(self.get(field, list), 1):
            path = f"{self.path}.{field}[{index}]"
            if not isinstance(value, dict):
                raise LessonError(f"{path}: expected a mapping")
            row = Record(value, path)
            key = row.register_id(seen)
            result[key] = Record(value, f"{path} ({key})")
        return result

    def register_id(self, seen: set[str]) -> str:
        value = self.get("id", str)
        if not ID_PATTERN.fullmatch(value):
            self.fail("id", f"invalid ID {value!r}")
        if value in seen:
            self.fail("id", f"duplicate ID {value!r}")
        seen.add(value)
        return value

    def fields(self, required: str, optional: str = "") -> None:
        unknown = self.data.keys() - set(f"{required} {optional}".split())
        if unknown:
            self.fail(str(min(unknown, key=str)), "unexpected field")


def fingerprint(body: dict) -> str:
    payload = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def _validate_item(row: Record, language: str, level: str, cards: set[str]) -> dict:
    kind = row.choice("type", ("lexical", "phrase", "grammar"))
    row.choice("priority", ("core", "support"))
    row.choice("role", ("introduce", "recycle"))
    row.texts("examples_nl")
    if "gloss_en" in row.data:
        row.get("gloss_en", str)
    if kind == "grammar":
        row.fields("id type priority role examples_nl rule_nl common_error_nl", "gloss_en review_variants_nl")
        row.get("rule_nl", str)
        row.get("common_error_nl", str)
        if "review_variants_nl" in row.data:
            row.texts("review_variants_nl")
        return row.data
    row.fields("id type priority role examples_nl text_nl legacy_ref", "gloss_en")
    text = row.get("text_nl", str)
    legacy = row.child("legacy_ref")
    legacy.fields("unit dutch english")
    dutch = legacy.get("dutch", str)
    if text != dutch:
        row.fail("text_nl", "must match the original Dutch card text")
    cid = card_id(language, level, legacy.get("unit", str), dutch, legacy.get("english", str))
    if cid not in cards:
        row.fail("legacy_ref", f"no matching active legacy card for {dutch!r}")
    return {**row.data, "card_id": cid}


def _validate_content(row: Record, path: Path, version: int, seen: set[str]) -> str:
    row.fields("id genre modality text_nl", "translation_en audio")
    key = row.register_id(seen)
    row.choice("genre", ("message", "dialogue", "monologue", "article"))
    row.choice("modality", ("reading_first", "listening_first"))
    text = row.get("text_nl", str)
    if "translation_en" in row.data:
        row.get("translation_en", str)
    if "audio" in row.data:
        audio = row.child("audio")
        audio.fields("path sha256 transcript_sha256 lesson_version")
        if audio.positive("lesson_version") != version:
            audio.fail("lesson_version", "must match the lesson version")
        if audio.get("transcript_sha256", str) != hashlib.sha256(text.encode()).hexdigest():
            audio.fail("transcript_sha256", "must match text_nl")
        relative = Path(audio.get("path", str))
        asset = (path.parent / relative).resolve()
        if relative.is_absolute() or not asset.is_relative_to(path.parent.resolve()) or not asset.is_file():
            audio.fail("path", "expected an existing file inside the lesson directory")
        if audio.get("sha256", str) != hashlib.sha256(asset.read_bytes()).hexdigest():
            audio.fail("sha256", "does not match the audio file")
    return key


def _validate_exercise(row: Record, lesson_id: str, content_id: str,
                       items: list[str], competencies: list[str]) -> str:
    phase = row.choice("phase", PHASE_TYPES)
    if not row.get("id", str).startswith(f"{lesson_id}.{phase}."):
        row.fail("id", f"must start with {lesson_id}.{phase}.")
    engine = row.choice("type", (PHASE_TYPES[phase],))
    row.get("prompt_nl", str)
    if "hint_en" in row.data:
        row.get("hint_en", str)
    row.positive("estimated_seconds")
    row.refs("item_ids", items)
    row.refs("competency_ids", competencies)
    if row.get("scheduled_review", bool):
        row.fail("scheduled_review", "only due legacy cards are scheduled in this increment")
    base = "id phase type prompt_nl estimated_seconds item_ids competency_ids scheduled_review"
    if engine == "free_response":
        row.fields(base + " model_nl rubric_nl", "hint_en")
        row.get("model_nl", str)
        row.texts("rubric_nl")
        return phase
    row.fields(base + " content_id feedback_nl " +
               ("options_nl correct_option" if engine == "choice" else "accepted_answers"), "hint_en")
    if row.get("content_id", str) != content_id:
        row.fail("content_id", "must reference this lesson's content")
    row.get("feedback_nl", str)
    if engine == "choice":
        options = row.texts("options_nl")
        if len(options) < 2:
            row.fail("options_nl", "expected at least two options")
        if not 1 <= row.get("correct_option", int) <= len(options):
            row.fail("correct_option", "must be a one-based option index")
    else:
        row.texts("accepted_answers")
        if row.get("prompt_nl", str).count("___") != 1:
            row.fail("prompt_nl", "expected one blank (___)")
    return phase


def parse_lessons(path: Path, cards: set[str], seen: set[str], sequences: set[int]) -> list[Lesson]:
    """Parse one authoring file, with path and field information on any error."""
    data = yaml.load(path.read_text(encoding="utf-8"), Loader=LessonLoader)
    if not isinstance(data, dict):
        raise LessonError(f"{path}: expected a mapping")
    root = Record(data, str(path))
    root.fields("schema_version language level band competencies learning_items lessons")
    if root.positive("schema_version") != SCHEMA_VERSION:
        root.fail("schema_version", f"supported version is {SCHEMA_VERSION}")
    language = root.choice("language", ("nl",))
    level = root.choice("level", ("B1",))
    root.choice("band", ("mid",))
    competencies = root.records("competencies", seen)
    for row in competencies.values():
        row.fields("id can_do_nl activity cefr_mapping evidence_nl")
        row.get("can_do_nl", str)
        row.choice("activity", ("reception", "production", "interaction", "mediation"))
        row.get("cefr_mapping", str)
        row.texts("evidence_nl")
    items = {
        key: _validate_item(row, language, level, cards)
        for key, row in root.records("learning_items", seen).items()
    }
    lessons = []
    for key, row in root.records("lessons", seen).items():
        row.fields("id version status sequence title tags register competency_ids item_ids "
                   "primary_grammar_id content exercises")
        version = row.positive("version")
        status = row.choice("status", STATUSES)
        seq = row.positive("sequence")
        if seq in sequences:
            row.fail("sequence", f"duplicate sequence {seq}")
        sequences.add(seq)
        row.get("title", str)
        row.texts("tags")
        row.choice("register", ("je", "u"))
        goals = row.refs("competency_ids", competencies)
        if len(goals) > 2:
            row.fail("competency_ids", "expected a primary competency and at most one secondary competency")
        targets = row.refs("item_ids", items)
        grammar = row.get("primary_grammar_id", str)
        if grammar not in targets or items[grammar]["type"] != "grammar":
            row.fail("primary_grammar_id", "expected a lesson grammar item")
        words = sum(items[target]["type"] != "grammar" for target in targets)
        if not 3 <= words <= 5:
            row.fail("item_ids", "expected three to five lexical or phrase targets")
        content_id = _validate_content(row.child("content"), path, version, seen)
        phases = [
            _validate_exercise(exercise, key, content_id, targets, goals)
            for exercise in row.records("exercises", seen).values()
        ]
        for phase, lo, hi in (("understand", 2, 3), ("practice", 2, 4), ("apply", 1, 1)):
            if not lo <= phases.count(phase) <= hi:
                row.fail("exercises", f"expected {lo}–{hi} {phase} exercises")
        if phases != sorted(phases, key=list(PHASE_TYPES).index):
            row.fail("exercises", "expected understand, practice, then apply")
        body = {k: v for k, v in row.data.items() if k != "status"}
        body["competencies"] = {goal: competencies[goal].data for goal in goals}
        body["items"] = {target: items[target] for target in targets}
        lessons.append(Lesson(key, version, status, fingerprint(body), body))
    return lessons


def load_lessons(conn: sqlite3.Connection, curriculum: Path, *, drafts: bool = False) -> LessonCatalog:
    catalog = LessonCatalog()
    cards = {row[0] for row in conn.execute(
        "SELECT c.id FROM cards c JOIN units u ON u.id=c.unit_id WHERE c.retired=0 AND u.retired=0"
    )}
    statuses = ("approved", "draft", "reviewed") if drafts else ("approved",)
    seen: set[str] = set()
    sequences: set[int] = set()
    for path in sorted(curriculum.glob("*/*/lessons.yaml")):
        source = path.relative_to(curriculum).as_posix()
        file_ids, file_sequences = set(seen), set(sequences)
        try:
            lessons = parse_lessons(path, cards, file_ids, file_sequences)
            with conn:
                conn.execute("BEGIN IMMEDIATE")
                for lesson in lessons:
                    previous = conn.execute(
                        "SELECT source, fingerprint FROM guided_versions WHERE lesson_id=? AND version=?",
                        (lesson.id, lesson.version),
                    ).fetchone()
                    if previous and tuple(previous) != (source, lesson.fingerprint):
                        raise LessonError(f"{path}: {lesson.id} v{lesson.version} changed without a new version")
                    for item_id, item in lesson.body["items"].items():
                        if "card_id" not in item:
                            continue
                        conn.execute(
                            "INSERT OR IGNORE INTO guided_legacy_refs(item_id, card_id) VALUES (?,?)",
                            (item_id, item["card_id"]),
                        )
                        mapped = conn.execute(
                            "SELECT card_id FROM guided_legacy_refs WHERE item_id=?", (item_id,)
                        ).fetchone()[0]
                        if mapped != item["card_id"]:
                            raise LessonError(f"{path}: learning_items ({item_id}).legacy_ref: "
                                              "relinking requires a reviewed card migration")
                    conn.execute(
                        "INSERT INTO guided_versions(lesson_id, version, source, status, fingerprint, body) "
                        "VALUES (?,?,?,?,?,?) ON CONFLICT(lesson_id, version) DO UPDATE SET status=excluded.status",
                        (lesson.id, lesson.version, source, lesson.status, lesson.fingerprint,
                         json.dumps(lesson.body, ensure_ascii=False)),
                    )
        except (LessonError, OSError, UnicodeError, yaml.YAMLError) as exc:
            catalog.warnings.append(str(exc))
            continue
        seen, sequences = file_ids, file_sequences
        for lesson in lessons:
            if lesson.status in statuses:
                catalog.current.append(lesson)
            if lesson.status in ("retired", "rejected"):
                continue
            for row in conn.execute(
                "SELECT version, status, fingerprint, body FROM guided_versions WHERE source=? AND lesson_id=?",
                (source, lesson.id),
            ):
                if row["status"] in statuses:
                    catalog.versions[lesson.id, row["version"]] = Lesson(
                        lesson.id, row["version"], row["status"], row["fingerprint"], json.loads(row["body"])
                    )
    catalog.current.sort(key=lambda lesson: lesson.body["sequence"])
    return catalog


def main() -> int:
    from .paths import default_curriculum_dir

    parser = argparse.ArgumentParser(description="Validate Daily Dutch lesson authoring files")
    parser.add_argument("curriculum", type=Path, nargs="?", default=default_curriculum_dir())
    args = parser.parse_args()
    with closing(connect(":memory:")) as conn:
        datasets = sync_curriculum(conn, args.curriculum)
        lessons = load_lessons(conn, args.curriculum, drafts=True)
    for issue in (*datasets.warnings, *lessons.warnings):
        print(issue)
    for lesson in lessons.current:
        print(f"{lesson.id} v{lesson.version} ({lesson.status}) — {lesson.title}")
    if not lessons.current:
        print("No approved or draft lessons found.")
    return int(bool(datasets.warnings or lessons.warnings or not lessons.current))


if __name__ == "__main__":
    raise SystemExit(main())

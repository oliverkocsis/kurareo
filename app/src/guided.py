"""Resumable guided lessons with a bounded, shared vocabulary recall phase."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field

from .checker import check_answer, normalize
from .lesson_content import Lesson, LessonCatalog
from .scheduler import schedule
from .session import STRICTNESS, Item, ItemKind, rating_for
from .store import Store

GUIDED_MINUTES = 15
RECALL_LIMIT = 2
PHASES = {
    "recall": "Ophalen",
    "understand": "Begrijpen",
    "practice": "Oefenen",
    "apply": "Toepassen",
    "feedback": "Terugkijken",
}


@dataclass(frozen=True)
class Step:
    id: str
    phase: str
    kind: str
    data: dict = field(default_factory=dict)

    @property
    def answerable(self) -> bool:
        return self.kind in ("recall", "choice", "cloze", "free_response")


@dataclass(frozen=True)
class LessonProgress:
    lesson: Lesson | None
    status: str
    phase: str | None = None


def _steps(lesson: Lesson, recall: list[dict]) -> list[Step]:
    steps = [
        Step(f"recall.{item['card_id']}.{item['direction']}", "recall", "recall", item)
        for item in recall
    ]
    if not steps:
        steps.append(Step("recall.empty", "recall", "read"))
    steps.append(Step("understand.read", "understand", "read"))
    for exercise in lesson.body["exercises"]:
        steps.append(Step(exercise["id"], exercise["phase"], exercise["type"], exercise))
    steps.append(Step("feedback.show", "feedback", "feedback"))
    return steps


def next_lesson(store: Store, catalog: LessonCatalog) -> LessonProgress:
    sessions = {
        row["lesson_id"]: row for row in store.conn.execute(
            "SELECT * FROM guided_sessions ORDER BY started_at, lesson_id"
        )
    }
    for row in sessions.values():
        if row["completed_at"] is not None:
            continue
        lesson = catalog.versions.get((row["lesson_id"], row["version"]))
        if lesson is None or lesson.fingerprint != row["fingerprint"]:
            return LessonProgress(None, "missing")
        steps = _steps(lesson, json.loads(row["recall"]))
        if row["position"] >= len(steps):
            return LessonProgress(None, "missing")
        return LessonProgress(lesson, "resume", steps[row["position"]].phase)
    for lesson in catalog.current:
        if lesson.id not in sessions:
            return LessonProgress(lesson, "new", "recall")
    return LessonProgress(None, "complete" if catalog.current else "empty")


def lesson_progress(store: Store, catalog: LessonCatalog) -> list[LessonProgress]:
    rows = {r["lesson_id"]: r for r in store.conn.execute(
        "SELECT lesson_id, completed_at FROM guided_sessions"
    )}
    apply_skipped = {row[0] for row in store.conn.execute(
        "SELECT lesson_id FROM guided_attempts WHERE modality='typed' AND result='skipped' "
        "AND step_id LIKE '%.apply.%'"
    )}
    progress = []
    for lesson in catalog.current:
        row = rows.get(lesson.id)
        status = "new"
        if row:
            status = "resume" if row["completed_at"] is None else "complete"
            if status == "complete" and lesson.id in apply_skipped:
                status = "apply_skipped"
        progress.append(LessonProgress(lesson, status))
    return progress


def _recall_plan(store: Store, now: float) -> list[dict]:
    items = {}
    for entry in store.due_entries(now, limit=2 * RECALL_LIMIT):
        if entry.card.id not in items:
            items[entry.card.id] = {
                "card_id": entry.card.id,
                "direction": entry.direction,
                "due_at": entry.state.due_at,
                "reps": entry.state.reps,
                "last_reviewed_at": entry.state.last_reviewed_at,
            }
            if len(items) == RECALL_LIMIT:
                break
    return list(items.values())


class GuidedSession:
    def __init__(self, store: Store, lesson: Lesson, recall: list[dict]):
        self.store = store
        self.lesson = lesson
        self.steps = _steps(lesson, recall)

    @classmethod
    def start(cls, store: Store, catalog: LessonCatalog) -> GuidedSession | None:
        conn = store.conn
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            selection = next_lesson(store, catalog)
            lesson = selection.lesson
            if lesson is None:
                return None
            if selection.status == "new":
                now = store.clock()
                recall = _recall_plan(store, now)
                conn.execute(
                    "INSERT INTO guided_sessions(lesson_id, version, fingerprint, recall, started_at) "
                    "VALUES (?,?,?,?,?)",
                    (lesson.id, lesson.version, lesson.fingerprint, json.dumps(recall), now),
                )
            else:
                record = conn.execute(
                    "SELECT recall FROM guided_sessions WHERE lesson_id=?", (lesson.id,)
                ).fetchone()
                recall = json.loads(record["recall"])
        return cls(store, lesson, recall)

    def state(self) -> sqlite3.Row | None:
        return self.store.conn.execute(
            "SELECT * FROM guided_sessions WHERE lesson_id=? AND version=? AND fingerprint=?",
            (self.lesson.id, self.lesson.version, self.lesson.fingerprint),
        ).fetchone()

    def step(self, state: sqlite3.Row | None) -> Step | None:
        if state is None or state["completed_at"] is not None or state["position"] >= len(self.steps):
            return None
        return self.steps[state["position"]]

    def attempt(self, step: Step) -> sqlite3.Row | None:
        return self.store.conn.execute(
            "SELECT * FROM guided_attempts WHERE lesson_id=? AND step_id=?",
            (self.lesson.id, step.id),
        ).fetchone()

    def recall_item(self, step: Step) -> Item | None:
        card = self.store.card(step.data["card_id"])
        return Item(ItemKind.REVIEW, card, step.data["direction"]) if card else None

    def _active(self, expected: Step) -> sqlite3.Row | None:
        row = self.state()
        return row if self.step(row) == expected and self.attempt(expected) is None else None

    def save_input(self, step: Step, draft: str) -> None:
        if not step.answerable:
            return
        conn = self.store.conn
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if self._active(step) is not None:
                conn.execute("UPDATE guided_sessions SET draft=? WHERE lesson_id=?", (draft, self.lesson.id))

    def reveal_hint(self, step: Step) -> None:
        if not step.data.get("hint_en"):
            return
        conn = self.store.conn
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if self._active(step) is not None:
                conn.execute("UPDATE guided_sessions SET hint_used=1 WHERE lesson_id=?", (self.lesson.id,))

    def submit(self, step: Step, answer: str = "", *, skip_reason: str = "", response_ms: int = 0) -> bool:
        """Save the outcome and any shared FSRS review together, once per step."""
        if not step.answerable:
            return False
        answer, skip_reason = answer.strip(), skip_reason.strip()
        if not (answer or skip_reason):
            return False
        conn = self.store.conn
        now = self.store.clock()
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            row = self._active(step)
            if row is None:
                return False
            if skip_reason:
                result, answer = "skipped", None
            else:
                result = self._check(step, answer, now, response_ms)
                if result is None:
                    return False
            modality = "choice" if step.kind == "choice" else "typed"
            conn.execute(
                "INSERT INTO guided_attempts(lesson_id, step_id, result, answer, skip_reason, hint_used, "
                "source_visible, modality, timestamp, response_ms) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (self.lesson.id, step.id, result, answer, skip_reason or None, row["hint_used"],
                 int(step.phase == "understand"), modality, now, response_ms),
            )
            if step.kind == "free_response":
                self._advance(row["position"])
            else:
                conn.execute("UPDATE guided_sessions SET draft='' WHERE lesson_id=?", (self.lesson.id,))
        return True

    def _check(self, step: Step, answer: str, now: float, response_ms: int) -> str | None:
        if step.kind == "free_response":
            return "submitted"
        if step.kind == "choice":
            options = step.data["options_nl"]
            if answer not in {str(index) for index in range(1, len(options) + 1)}:
                return None
            return "correct" if answer == str(step.data["correct_option"]) else "wrong"
        if step.kind == "cloze":
            correct = {normalize(value) for value in step.data["accepted_answers"]}
            return "correct" if normalize(answer) in correct else "wrong"
        item = self.recall_item(step)
        if item is None:
            return None
        result = check_answer(answer, item.answer, item.answer_lang, STRICTNESS)
        entry = self.store.due_entry(item.card.id, item.direction, now)
        if entry and (entry.state.due_at, entry.state.reps, entry.state.last_reviewed_at) == (
            step.data["due_at"], step.data["reps"], step.data["last_reviewed_at"],
        ):
            rating = rating_for(result)
            state = schedule(entry.state, rating, now)
            self.store.write_review(
                item.card.id, item.direction, state, rating, result.status.value,
                response_ms, now, self.store.today(now),
            )
        return result.status.value

    def advance(self, step: Step) -> bool:
        conn = self.store.conn
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            row = self.state()
            if self.step(row) != step or (step.answerable and self.attempt(step) is None):
                return False
            if step.kind == "feedback":
                conn.execute(
                    "UPDATE guided_sessions SET completed_at=? WHERE lesson_id=?",
                    (self.store.clock(), self.lesson.id),
                )
            else:
                self._advance(row["position"])
        return True

    def _advance(self, position: int) -> None:
        self.store.conn.execute(
            "UPDATE guided_sessions SET position=?, draft='', hint_used=0 WHERE lesson_id=?",
            (position + 1, self.lesson.id),
        )

    def explanation(self, step: Step) -> str:
        if step.kind == "recall":
            item = self.recall_item(step)
            return f"Antwoord: {item.answer}" if item else "Deze kaart is niet meer beschikbaar."
        if step.kind == "choice":
            expected = step.data["options_nl"][step.data["correct_option"] - 1]
        else:
            expected = " / ".join(step.data["accepted_answers"])
        return f"Antwoord: {expected}\n{step.data['feedback_nl']}"

    def feedback(self) -> tuple[Step, sqlite3.Row | None, list[str], int]:
        corrections = []
        skips = 0
        for step in self.steps:
            attempt = self.attempt(step) if step.answerable else None
            if attempt and attempt["result"] in ("wrong", "almost") and len(corrections) < 2:
                prompt = step.data.get("prompt_nl")
                if step.kind == "recall":
                    item = self.recall_item(step)
                    prompt = item.prompt if item else None
                if prompt:
                    corrections.append(f"{prompt}\n{self.explanation(step)}")
            if attempt and attempt["result"] == "skipped":
                skips += 1
            if step.kind == "free_response":
                apply_step, apply_attempt = step, attempt
        return apply_step, apply_attempt, corrections, skips

"""Generate a teacher-facing Markdown packet from validated curriculum only."""

from __future__ import annotations

import argparse
from contextlib import closing
from pathlib import Path

from .db import connect
from .lesson_content import Lesson, load_lessons
from .loader import sync_curriculum
from .paths import default_curriculum_dir

GLOBAL_SCALE = (
    "https://www.coe.int/en/web/common-european-framework-reference-languages/"
    "table-1-%20cefr-3.3-common-reference-levels-global-scale"
)
DESCRIPTORS = (
    "https://www.coe.int/en/web/common-european-framework-reference-languages/cefr-descriptors-search"
)


def _paragraph(lines: list[str], text: str) -> None:
    lines.extend(["", text, ""])


def _lesson_section(lines: list[str], lesson: Lesson) -> None:
    body = lesson.body
    content = body["content"]
    _paragraph(lines, f"## {lesson.id} v{lesson.version} — {lesson.title}")
    _paragraph(lines, f"Status **{lesson.status}** · Register **{body['register']}** · "
               f"Genre **{content['genre']}** · Modality planned **{content['modality']}**")
    if "audio" in content:
        _paragraph(lines, f"Audio asset `{content['audio']['path']}`. The Increment 1 app uses the transcript.")
    else:
        _paragraph(lines, "Audio is pending. The app presents this input as written text.")
    for key in body["competency_ids"]:
        goal = body["competencies"][key]
        _paragraph(lines, f"### {goal['can_do_nl']}")
        _paragraph(lines, f"`{key}` · {goal['activity']} · {goal['cefr_mapping']}")
        lines.extend(f"- {criterion}" for criterion in goal["evidence_nl"])

    _paragraph(lines, "### Focus and planned review")
    for key in body["item_ids"]:
        item = body["items"][key]
        heading = item.get("text_nl", "Primary grammar" if key == body["primary_grammar_id"] else "Grammar")
        _paragraph(lines, f"**{heading}** · `{key}` · {item['priority']} · {item['role']}")
        if item.get("gloss_en"):
            lines.append(f"- English support — {item['gloss_en']}")
        if item.get("legacy_ref"):
            legacy = item["legacy_ref"]
            lines.append(f"- Card `{item['card_id']}` in *{legacy['unit']}* — {legacy['dutch']} / {legacy['english']}")
        if item.get("rule_nl"):
            lines.append(f"- Rule — {item['rule_nl']}")
            lines.append(f"- Common error — {item['common_error_nl']}")
        lines.extend(f"- Example — {example}" for example in item["examples_nl"])
        lines.extend(f"- Planned review — {variant}" for variant in item.get("review_variants_nl", []))

    _paragraph(lines, f"### Source text · `{content['id']}`")
    lines.append(content["text_nl"])
    if content.get("translation_en"):
        _paragraph(lines, "### English translation")
        lines.append(content["translation_en"])

    _paragraph(lines, "### Exercises")
    for exercise in body["exercises"]:
        _paragraph(lines, f"#### `{exercise['id']}` · {exercise['estimated_seconds']} sec")
        _paragraph(lines, exercise["prompt_nl"])
        kind = exercise["type"]
        if kind == "choice":
            for index, option in enumerate(exercise["options_nl"], 1):
                key = " **(key)**" if exercise["correct_option"] == index else ""
                lines.append(f"{index}. {option}{key}")
        if kind == "cloze":
            _paragraph(lines, "**Accepted** — " + " / ".join(exercise["accepted_answers"]))
        if exercise.get("hint_en"):
            _paragraph(lines, f"**English hint** — {exercise['hint_en']}")
        if kind == "free_response":
            _paragraph(lines, "**Model response**")
            lines.append(exercise["model_nl"])
            _paragraph(lines, "**Self-comparison rubric**")
            lines.extend(f"- {criterion}" for criterion in exercise["rubric_nl"])
        else:
            _paragraph(lines, f"**Feedback** — {exercise['feedback_nl']}")


def packet(lessons: list[Lesson]) -> str:
    lines = ["# Mid-B1, Increment 1 — NT2 teacher review packet"]
    _paragraph(lines, "Review the three text-based lesson versions below. The intended learner is an adult "
               "with a strong A2 or emerging B1 foundation. The sequence moves from rescheduling with a "
               "friend, through a formal request for help, to giving a reasoned preference.")
    _paragraph(lines, f"[CEFR global scale]({GLOBAL_SCALE}) · [CEFR descriptor collection]({DESCRIPTORS})")
    _paragraph(lines, "### Timing and conditions")
    lines.extend([
        "- Recall, up to 3 min. The app picks at most two due vocabulary cards on opening the lesson.",
        "- Understand, about 4 min. Read the text first. It stays visible for three questions.",
        "- Practice, about 3 min. Complete two short cloze tasks with the grammar rule available.",
        "- Apply, about 4 min. Write in a new situation. An English hint is optional where provided.",
        "- Feedback, about 1 min. Compare with a model and rubric after writing.",
    ])
    _paragraph(lines, "### Review record")
    _paragraph(lines, "Check level and lexical load, natural Netherlands Dutch, grammar and examples, "
               "keys and accepted variants, realism, scaffolding, timing, and how well the rubric measures "
               "the task. Also check progression and the authoring template before the next batch.")
    _paragraph(lines, "| Lesson version | Text review | Audio review |\n| --- | --- | --- |\n" + "\n".join(
        f"| `{lesson.id}` v{lesson.version} | {lesson.status} | Pending |" for lesson in lessons
    ))
    _paragraph(lines, "Return one result per lesson — **approved**, **approved_with_minor_notes**, or "
               "**changes_required**. For each issue, record its ID, lesson and exercise IDs, version, "
               "category, severity (blocker, major, minor, suggestion), evidence, proposed fix, owner, "
               "disposition, resulting version, and retest status. Audio review belongs to Increment 2.")
    for lesson in lessons:
        _lesson_section(lines, lesson)
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Export validated lessons as a Markdown review packet")
    parser.add_argument("curriculum", type=Path, nargs="?", default=default_curriculum_dir())
    args = parser.parse_args()
    with closing(connect(":memory:")) as conn:
        datasets = sync_curriculum(conn, args.curriculum)
        catalog = load_lessons(conn, args.curriculum, drafts=True)
    warnings = datasets.warnings + catalog.warnings
    if warnings or not catalog.current:
        parser.exit(1, "\n".join(warnings or ["No lessons found."]) + "\n")
    print(packet(catalog.current), end="")


if __name__ == "__main__":
    main()

"""Check a typed answer against the expected text.

* Case, surrounding whitespace and punctuation are ignored.
* Diacritics are optional (``cafe`` matches ``café``), except in strict mode
  where a missing accent makes the answer "almost correct".
* Small typos are tolerated as "almost correct"; how many depends on strictness.
* ``a / b`` lists alternatives; parentheses mark optional words or hints, so both
  ``Daar ben ik het eens`` and ``Daar ben ik het niet mee eens`` match
  ``Daar ben ik het (niet) mee eens``.
* Sentences (:func:`check_sentence`) are compared the same way, and additionally ignore
  hyphens versus spaces and apostrophes, and allow one typo per ten characters.
* English: a leading ``to``/``the``/``a``/``an`` is optional.
* Dutch: a missing or wrong ``de``/``het`` makes an otherwise right noun "almost".
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from enum import Enum

STRICTNESS_LEVELS = ("lenient", "normal", "strict")


class Status(str, Enum):
    CORRECT = "correct"
    ALMOST = "almost"
    WRONG = "wrong"

    @property
    def label(self) -> str:
        return {"correct": "Correct", "almost": "Almost correct", "wrong": "Not quite"}[self.value]


_RANK = {Status.CORRECT: 0, Status.ALMOST: 1, Status.WRONG: 2}


@dataclass
class CheckResult:
    status: Status
    expected: str  # the accepted form closest to what was typed
    typed: str
    note: str = ""
    # (op, text) with op in equal | missing | extra, for rendering a diff
    diff: list[tuple[str, str]] = field(default_factory=list)


_QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"', "–": "-", "—": "-"})
_PUNCT = re.compile(r"[.,!?;:\"()\[\]…¿¡]")
_SPACES = re.compile(r"\s+")
_PAREN = re.compile(r"\s*\(([^()]*)\)\s*")
EN_OPTIONAL_PREFIXES = ("to ", "the ", "a ", "an ")
NL_ARTICLES = ("de", "het")


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", "".join(c for c in decomposed if not unicodedata.combining(c)))


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).casefold()
    text = _PUNCT.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def _expand_parens(text: str) -> list[str]:
    """``A (b) c`` -> [``A c``, ``A b c``]; handles several groups."""
    match = _PAREN.search(text)
    if not match:
        return [text.strip()]
    before, inner, after = text[: match.start()], match.group(1), text[match.end():]
    joiner_without = " " if before.strip() and after.strip() else ""
    without = f"{before.rstrip()}{joiner_without}{after.lstrip()}"
    with_inner = f"{before.rstrip()} {inner} {after.lstrip()}"
    out: list[str] = []
    for variant in _expand_parens(without) + _expand_parens(with_inner):
        variant = _SPACES.sub(" ", variant).strip()
        if variant and variant not in out:
            out.append(variant)
    return out


def acceptable_answers(expected: str) -> list[str]:
    """All forms that count as the expected answer, display form, best first."""
    out: list[str] = []
    for alt in re.split(r"\s+/\s+", expected.strip()):
        for variant in _expand_parens(alt):
            if variant not in out:
                out.append(variant)
    return out or [expected.strip()]


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1]


def typo_allowance(length: int, strictness: str = "normal") -> int:
    if strictness == "strict":
        return 0
    if strictness == "lenient":
        return 0 if length < 3 else max(1, length // 5)
    return 0 if length < 4 else max(1, length // 8)


def _strip_prefix(text: str, prefixes: tuple[str, ...]) -> str:
    for prefix in prefixes:
        if text.startswith(prefix) and len(text) > len(prefix):
            return text[len(prefix):]
    return text


def _split_article(text: str) -> tuple[str | None, str]:
    head, _, rest = text.partition(" ")
    if head in NL_ARTICLES and rest:
        return head, rest
    return None, text


def _judge(typed: str, expected: str, lang: str, strictness: str) -> tuple[Status, str, int]:
    """Compare normalised strings. Returns (status, note, distance)."""
    if lang == "en":
        typed = _strip_prefix(typed, EN_OPTIONAL_PREFIXES)
        expected = _strip_prefix(expected, EN_OPTIONAL_PREFIXES)
    if typed == expected:
        return Status.CORRECT, "", 0
    t_plain, e_plain = strip_diacritics(typed), strip_diacritics(expected)
    if t_plain == e_plain:  # only the accents differ
        if strictness == "strict":
            return Status.ALMOST, "Mind the accents.", 0
        return Status.CORRECT, "Accents are optional, but note the spelling.", 0

    if lang == "nl":
        e_article, e_rest = _split_article(e_plain)
        if e_article:
            t_article, t_rest = _split_article(t_plain)
            if t_article != e_article:
                rest_distance = levenshtein(t_rest, e_rest)
                if rest_distance <= typo_allowance(len(e_rest), strictness):
                    typo = " And watch the spelling." if rest_distance else ""
                    if t_article is None:
                        return Status.ALMOST, f"Don't forget the article: {e_article}.{typo}", rest_distance + 1
                    return (Status.ALMOST, f"Wrong article: it's {e_article}, not {t_article}.{typo}",
                            rest_distance + 1)

    distance = levenshtein(t_plain, e_plain)
    if distance <= typo_allowance(len(e_plain), strictness):
        return Status.ALMOST, "Small typo.", distance
    return Status.WRONG, "", distance


def char_diff(typed: str, expected: str) -> list[tuple[str, str]]:
    """Character diff, case-insensitive, keeping the expected text's spelling."""
    matcher = difflib.SequenceMatcher(None, typed.casefold(), expected.casefold(), autojunk=False)
    ops: list[tuple[str, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            ops.append(("equal", expected[j1:j2]))
        else:
            if i2 > i1:
                ops.append(("extra", typed[i1:i2]))
            if j2 > j1:
                ops.append(("missing", expected[j1:j2]))
    return ops


SENTENCE_CHARS_PER_TYPO = 10


def normalize_sentence(text: str) -> str:
    """Case, punctuation, quote and dash styles, apostrophes and spacing don't matter."""
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).casefold()
    text = text.replace("-", " ").replace("'", "")
    text = _PUNCT.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def check_sentence(typed: str, expected: str) -> CheckResult:
    """Check a whole sentence typed from memory. Word order and missing words still count."""
    typed_clean = typed.strip()
    t, e = normalize_sentence(typed_clean), normalize_sentence(expected)
    if not t:
        return CheckResult(Status.WRONG, expected, typed_clean, "No answer given.", [("missing", expected)])
    if t == e:
        return CheckResult(Status.CORRECT, expected, typed_clean)
    t_plain, e_plain = strip_diacritics(t), strip_diacritics(e)
    if t_plain == e_plain:
        return CheckResult(Status.CORRECT, expected, typed_clean,
                           "Accents are optional, but note the spelling.",
                           char_diff(typed_clean, expected))
    distance = levenshtein(t_plain, e_plain)
    diff = char_diff(typed_clean, expected)
    if distance <= len(e_plain) // SENTENCE_CHARS_PER_TYPO:
        return CheckResult(Status.ALMOST, expected, typed_clean, "Small typo.", diff)
    return CheckResult(Status.WRONG, expected, typed_clean, "", diff)


def check_answer(typed: str, expected: str, lang: str, strictness: str = "normal") -> CheckResult:
    """Check ``typed`` against ``expected`` written in ``lang`` ('nl' or 'en')."""
    typed_clean = typed.strip()
    variants = acceptable_answers(expected)
    if not normalize(typed_clean):
        return CheckResult(Status.WRONG, variants[0], typed_clean, "No answer given.",
                           [("missing", variants[0])])
    t_norm = normalize(typed_clean)
    best: tuple[int, int, int] | None = None
    best_result: tuple[Status, str, str] | None = None
    for index, variant in enumerate(variants):
        status, note, distance = _judge(t_norm, normalize(variant), lang, strictness)
        key = (_RANK[status], distance, index)
        if best is None or key < best:
            best, best_result = key, (status, note, variant)
    status, note, variant = best_result  # type: ignore[misc]
    diff = [] if status == Status.CORRECT and not note else char_diff(typed_clean, variant)
    return CheckResult(status, variant, typed_clean, note, diff)

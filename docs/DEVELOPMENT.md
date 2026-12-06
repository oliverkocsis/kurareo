# Development

For what the app does, see [PRODUCT.md](PRODUCT.md). For installation and quick start, see the [README](../README.md).

## Technology Stack

- Python 3.10+ desktop app.
- PySide6 (Qt) for the UI.
- SQLite through the standard `sqlite3` module for storage. No ORM, no network dependency.
- PyInstaller (or `pyside6-deploy`) for packaging.

## Architecture

- Local-first and single-user. All data lives in one SQLite database file and can be exported and imported as JSON.
- The curriculum is read-only to the learner; only dataset files change cards.
- Every answer is saved immediately, so quitting mid-session loses nothing and the next session resumes from the saved state.
- Scheduling is isolated in `scheduler.py` as pure functions, independent of the UI and storage. See [Scheduling](#scheduling) under Components.
- The learner never grades themselves; the rating comes from the answer check (see [Scheduling](#scheduling)).
- Launch should take under 2 seconds. The review screen must work without a mouse and support light and dark themes.
- Sync, multiple users, gamification, reminders and AI-generated cards are outside the desktop app's scope. The first three guided Mid-B1 lessons combine vocabulary recall, reading, grammar practice and writing.

## Components

```text
app/
  src/
    app.py           entry point and startup
    db.py            SQLite schema
    loader.py        dataset import, stable card ids, change detection by file hash
    lesson_content.py  validation and registration of versioned guided lessons
    lesson_review.py   Markdown teacher packets from validated lesson files
    scheduler.py     FSRS (pure functions)
    checker.py       answer and sentence checking, diff
    focus.py         daily focus unit rotation
    session.py       practice queue: fixed 5-word batch, Learn and Recall, review mix, extra practice
    guided.py        five-phase guided session, local attempts and shared reviews
    store.py         data access
    settings.py      learner settings
    transfer.py      JSON export and import
    ui/              PySide6 screens: home, vocabulary review, guided lesson, curriculum, settings
  tests/             pytest suite for domain logic and Qt smoke tests
curriculum/          read-only datasets and level guides (see curriculum/README.md)
```

### Curriculum import

The first start creates the database and imports every `curriculum/*/*/dataset.yaml` from the repository root. Later starts re-import a dataset only when its file hash has changed. New cards are added and text is updated by card id without touching review state or history. The loader derives a stable card id from level, unit title, `dutch` and `english`, so changing any of those creates a new card. Datasets for levels other than B1 don't exist yet and are added in the same format.

### Scheduling

`scheduler.py` implements [FSRS-5](https://github.com/open-spaced-repetition/fsrs4anki/wiki/The-Algorithm) with its published default parameters, in pure Python with no dependencies. Each card and direction is its own memory.

**State.** *Stability* `S` is the number of days after which the chance of recall falls to 90%. *Difficulty* `D` runs from 1 (easy) to 10 (hard). The chance of recall `t` days after the last review is `R = (1 + 19/81 · t/S)^-0.5`. The next interval is the time at which `R` falls to the desired retention (`DEFAULT_RETENTION`, 90%, fixed in code), rounded to whole days with at least 1.

**Rating comes from the answer.** `session.rating_for` maps the check result: correct → Good, almost → Hard, wrong → Again. There are no rating buttons and no setting for it. Hard and Easy exist in the maths; Easy is currently never produced.

| Situation | Result |
|---|---|
| New card | Shown, then tested after 1 minute (the learning step). |
| First answer on a new card | Good: stability 3.2 days, so the next review is in 3 days. Hard: about 1 day. Again: back in 1 minute. |
| Success on a graduated card | Stability grows by an amount that depends on difficulty, current stability and how forgotten the card was (a late success earns more). Hard grows less. |
| Failure on a graduated card | Stability drops sharply (never rises), `lapses` +1, back in 1 minute. The next success graduates it again at the reduced stability. |
| Failure during a learning step | Back in 1 minute, no lapse counted. |
| 8 lapses (`LEECH_LAPSES`) | The card is a leech. The feedback line suggests a mnemonic or a sentence. |
| Extra practice (not due yet) | A failure reschedules. A success changes nothing. |

Intervals of 3 days or more get a deterministic spread of up to ±5%, derived from the card state so the same answer always gives the same interval. Intervals are capped at 2 years. `interval_days` is stored as the scheduled interval and drives "learned" (at least 21 days in both directions) and the learning-queue queries.

**Learn, then Recall.** `session.mark_introduced` queues two unscheduled items that `next_item` serves before anything else: `ItemKind.RECALL` (English → Dutch, the word) and `ItemKind.EXAMPLE` (translate `example_en` into Dutch, checked against `example_nl` by `checker.check_sentence`). `Item.scheduled` is false for both: `PracticeSession.answer` doesn't touch `review_state` or `review_log`, and a wrong word recall is re-queued once (`retried`), a wrong sentence is not (other translations can be right). The scheduled tests are the learning steps from `introduce_card` (due after 1 and 2 minutes). They come up between the following new words through the normal mix, and the first success on them graduates the card. The queue itself is in memory, but `batch_cards.recalled` records when a word's recalls are finished, so `PracticeSession._resume` rebuilds the unfinished ones after a restart.

**Sentence check.** `check_sentence` normalises both sides (case, punctuation, quote and dash styles, apostrophes removed, hyphens as spaces, spacing), treats accents as optional, and calls the answer almost correct when the edit distance is at most one per ten characters. It does no article or `/` handling. Word order and missing words are wrong. Only `example_nl` is accepted, so a valid alternative translation counts as wrong, which is harmless because the step is practice only. Cards need both `example_nl` and `example_en` for the sentence step, and otherwise skip it.

**Batches and resuming.** The batch is fixed: `BATCH_SIZE = 5` in `session.py`. `PracticeSession._ensure_batch` keeps the stored batch while any member is unverified (a card is verified when both directions have `interval_days >= 1`, which a lapse undoes). Only then does it clear the table and fill it again, taking cards from the daily focus unit and letting the next unit take over when one runs dry. Cards reserved in `batch_cards` are excluded from `Store.next_new_card` and `unintroduced_counts`. The batch survives restarts and day changes, and batch members from inactive levels or retired cards are ignored. `next_item` serves a waiting batch card as a new word only when nothing is due or `MAX_REVIEWS_BETWEEN_NEW` (4) reviews have just been served, so due reviews, including the learning steps of earlier batch words, come between new words.

**Fixed, not configurable.** Batch size, reviews between new words, typing strictness (`STRICTNESS = "normal"`) and target retention are constants. `Settings` holds only active levels, daily goal and theme. The goal is an int in `GOAL_STEP` (5) minute steps from 5 to `GOAL_MAX` (600). A stored `null` or other value is coerced on load. Old keys in a database or export are ignored.

**Time.** `daily_session.seconds_active` stores the active seconds per date. The review screen counts one second per tick while there was input in the last 30 seconds and writes every 15 seconds, on every answer, and on stop or close. Home and the review screen read it back, so the total survives closing and reopening. The per-day rows are kept for statistics.

## Data Models

The schema is in `app/src/db.py`. The main tables:

| Table | Holds |
|---|---|
| `units` | `id`, language, level, `title`, `position`, `retired` |
| `cards` | `id`, `unit_id`, `position`, `english`, `dutch`, `type`, `example_nl`, `example_en`, `forms`, `retired` |
| `review_state` | One row per card and direction: `stability`, `difficulty`, `interval_days`, `due_at` (null until introduced), `reps`, `lapses`, `last_reviewed_at` (`ease` is an unused SM-2 leftover) |
| `review_log` | One row per answer: `card_id`, `timestamp`, `direction`, `result` (rating derived from the answer), `answer` (check outcome), `response_ms` |
| `daily_session` | One row per day: `focus_unit_id`, `seconds_active`, `cards_reviewed`, `new_cards_added` (statistics only; nothing limits new cards per day) |
| `datasets` | File hash per imported dataset, used for change detection |
| `batch_cards` | The current batch of 5 new cards: `card_id`, `position`, `recalled` (the recalls right after learning are done) |
| `settings`, `meta` | Learner settings (JSON values: active levels, daily goal, theme) and internal values |

Cards and units that disappear from a dataset are marked `retired`, not deleted, so progress and history survive.

### Dataset format

One YAML file per level at `curriculum/<language>/<level>/dataset.yaml`, for example `curriculum/dutch/b1/dataset.yaml`:

```yaml
level: B1
language: nl
units:
  - title: "Connectors and grammar words"
    cards:
      - english: "because"
        dutch: "omdat"
        type: "word"            # word | phrase
        example_nl: "Ik blijf thuis, omdat ik ziek ben."   # optional
        example_en: "I stay at home because I am ill."      # optional: English translation of example_nl
        forms: "wachtte, heeft gewacht"                    # optional: noun plural, or verb imperfect + perfect
```

Datasets have no ids. Unit order and card order in the file become `position`.

### Export format

Export/import is versioned JSON (see `transfer.py`). Version 2 added FSRS fields (`stability`, `difficulty`). Version 3 adds the current vocabulary batch, retired card and unit references, and guided sessions and attempts, including drafts and typed answers. Import replaces learner data and settings in a single transaction. Retired references use canonical IDs and can restore retained history to a clean database. The importer skips unresolved vocabulary references in older exports. Version 1 converts SM-2 state to FSRS. Version 1 and 2 files lack batch or guided progress, so a restore clears those records and the next vocabulary session builds a batch from restored progress. App versions up to 0.2.0 cannot read v3 files. Settings keys that no longer exist are ignored.

## Guided Mid-B1 lessons

The guided entry uses the next unfinished lesson in sequence. Recall selects at most two distinct due vocabulary cards. An unaided answer changes shared FSRS state only while the same review is still due. The lesson then presents the source as text, two or three keyed comprehension questions, two to four cloze exercises, one typed transfer task, and a model response with a self-comparison rubric. Guided closed answers use exact normalized alternatives with case, spacing and ordinary punctuation tolerance. The legacy checker handles vocabulary recall. Comprehension with the text visible, cloze practice, skips, and open responses never schedule reviews.

The 15-minute guided target is approximate. Both modes count toward the Home practice clock and guided mode uses the existing 30-second idle threshold. The configured vocabulary goal, including its 30-minute default, is separate. Apply keeps the source and model out of view. The optional English hint is recorded when opened. Enter continues or submits most screens. In the multiline response Enter inserts a line break and Ctrl+Enter (Cmd+Enter on macOS) submits. Escape returns Home.

### Lesson authoring

`lesson_content.py` discovers `curriculum/*/*/lessons.yaml` independently of vocabulary datasets. Schema 1 serves the Dutch Mid-B1 band. The [authoring template](../curriculum/dutch/b1/lesson.template.yaml) shows the required fields and optional English and audio fields. The [NT2 teacher packet](mid-b1-increment-1-teacher-packet.md) renders the three current text versions.

| Entity | Contract |
|---|---|
| Competency | Stable ID, Dutch can-do and evidence criteria, CEFR mapping, activity from reception, production, interaction or mediation |
| Learning item | Stable ID, lexical, phrase or grammar type, examples, priority and introduction or recycling role. Lexical items and phrases carry exact legacy unit, Dutch and English strings. Grammar items carry a rule and common error and can describe planned review variants. |
| Content | Stable ID, genre, planned modality and Dutch source text, with optional English translation. Dialogue turns are written in order in the transcript. Optional audio requires a path under the lesson directory, a file digest, UTF-8 transcript digest, and matching lesson version. Increment 1 renders the transcript for both modalities. |
| Exercise | ID prefixed by lesson ID and phase, Dutch prompt, estimated seconds, competency and item references, and optional English hint. Understanding uses a one-based keyed choice and feedback. Practice uses one blank, an array of accepted strings, and feedback. These closed exercises refer to the central content. Apply uses a model and rubric. Authored exercises set `scheduled_review: false`. |
| Lesson | Stable ID, positive version, unique sequence, title, tags, register, one primary and optional secondary competency, three to five lexical or phrase targets and a primary grammar item. The content and the exercises are nested. |

IDs use lowercase ASCII letters, digits and internal periods, hyphens or underscores. IDs are unique across the current curriculum. Keep IDs stable, and increment the lesson version when changing its payload, a referenced target or an asset. Changing only status does not require a version bump. Files are validated before registration, with field locations in warnings. Canonical card IDs are stored per item and a relink requires an explicit reviewed migration. The app enrolls only `approved` lessons by default. `--lesson-drafts` also enables `draft` and `reviewed` for development. `rejected` and `retired` remain unavailable. Set `approved` only after recording the NT2 teacher's approval for the specific version.

From `app/`, use:

```sh
.venv/bin/python -m src.lesson_content
.venv/bin/python -m src.lesson_review > ../docs/mid-b1-increment-1-teacher-packet.md
.venv/bin/daily-dutch --lesson-drafts --db "$(mktemp -d)/preview.sqlite3"
```

### Persistence and migration

SQLite schema 4 adds `guided_versions` (validated lesson payloads and fingerprints), `guided_legacy_refs` (learning item to legacy card IDs), `guided_sessions` (pinned version, recall plan, current step, draft, hint use and timestamps) and `guided_attempts` (unique lesson and step, result or skip reason, optional local answer, assistance, modality, timestamp and response time for the submission visit). Existing schema migrations and the new table definitions execute in one transaction. A guided recall attempt, review state, legacy review log and counters update together. Only the current unanswered step accepts a submission. Completion records participation and keeps a skipped Apply visible in Curriculum.

The app resumes a saved version from trusted content registered on that machine. A newer current version does not replace an in-progress payload. If the matching version is missing, rejected, retired or invalid, Home reports that it is unavailable and progress remains stored. Exports carry the version and fingerprint with learner data. Restoring to a clean machine requires the corresponding trusted curriculum to resume, since an import cannot grant lesson approval or install content. To recover a missing revision, restore the matching authoring files and restart. Keep a database or JSON backup before changing curriculum versions.

The reading-based slice runs offline. Playback, detailed time budgeting, recording, and automated open-response feedback belong to later increments. The Mid-B1 Increment 1 approval and acceptance record is in the [changelog](changelog/).

## Integrations

None. The app has no external services, APIs, or network dependencies at runtime.

## Development Standards

- For foreign-language tutoring, conversation practice, learner feedback, or language lesson and assessment design, read and follow the [teacher skill](../.agents/skills/teacher/SKILL.md). Use the same skill when the user asks for `$teacher`.
- Keep changes focused: one purpose per commit or pull request.
- Put scheduling, checking and session logic in the non-UI modules and cover it with tests. Keep the `ui/` code thin.
- Update the documentation in the same change as the code (see [Documentation](#documentation) below).

## Testing and Validation

```sh
.venv/bin/pytest
```

The suite in `app/tests/` covers domain logic and the Qt entry points.

- `tests/test_scheduler.py`: the FSRS maths, learning steps, lapses, leeches, retention, determinism, the rating mapping and the migration.
- `tests/test_session.py`: the batch, resuming, the Learn and Recall flow, the review cap and time tracking.
- `tests/test_checker.py`: answer and sentence checking.
- `tests/test_guided.py`: draft gating, schema validation, lesson version pinning, phase resumption, duplicate-review protection, copied schema-3 migration, and v1–v3 transfer.
- `tests/test_guided_ui.py`: offscreen Qt keyboard flow through all three approved lessons in standard mode and through vocabulary practice.

## Security

- No network access is required or performed at runtime; there is no attack surface from remote services.
- Learner data (progress, history, settings) stays in the local per-user data directory unless explicitly exported by the learner.
- Never store credentials or secrets in this repository.

## Configuration

Setup requires Python 3.10 or newer. All commands run from the `app/` folder.

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/daily-dutch          # or: .venv/bin/python main.py
```

Runtime options:

- `--db PATH` uses a different database file. You can also set `DAILY_DUTCH_DB`. The default is the per-user data directory (see [PRODUCT.md](PRODUCT.md#where-data-is-stored)).
- `--curriculum DIR` loads datasets from another folder. You can also set `DAILY_DUTCH_CURRICULUM`.
- `--lesson-drafts` enables the development preview for draft and reviewed lessons.
- `--version` prints the app version.

## Deployment and Release

### Packaging

```sh
.venv/bin/pyinstaller daily-dutch.spec    # builds dist/Daily Dutch.app (macOS) or dist/Daily Dutch/
```

The curriculum is bundled read-only, and learner data stays in the per-user data directory. `pyside6-deploy main.py` works as well. To bundle the datasets, add `--include-data-dir=../curriculum=curriculum` to the Nuitka options in the generated `pysidedeploy.spec`.

### Releasing

1. Follow the completion and release procedure in [AGENTS.md](../AGENTS.md): accepted change requests, release authorization, and documentation sync come before any release step below.
2. Bump `version` in `app/pyproject.toml`, `__version__` in `app/src/__init__.py`, and the version in the README status line. The macOS package uses the runtime version.
3. Check [PRODUCT.md](PRODUCT.md) against the running app, run the tests, and build the package. Verify the package version and commit the release candidate with its active change request records.
4. Tag the release commit `vX.Y.Z`. Verify that the tag resolves to the commit with the corresponding `app/pyproject.toml` version.
5. After verification, replace `[Unreleased]` with the version and date in each included change request's Release section. Archive the requests and remove their released backlog entries as described in [AGENTS.md](../AGENTS.md).

### Recovery

If a release step fails, retain the active change request records and backlog items, record the failure in the change request's Validation section, and retry from the failed step. Do not archive a change request or remove its backlog item until the release is confirmed successful.

## Operations

This is a desktop app with no backend service to operate. Each learner runs their own local instance; there is no server-side monitoring, logging aggregation, or on-call process. Learner-reported issues are diagnosed from the exported JSON (see [PRODUCT.md](PRODUCT.md#data-ownership-export-and-import)) and the steps in [PRODUCT.md's Troubleshooting](PRODUCT.md#troubleshooting).

## Documentation

Each fact has one home. Link to it from elsewhere instead of copying it.

| Document | Answers | Contains | Leave out |
|---|---|---|---|
| [README](../README.md) | What is this and how do I start? | One-paragraph pitch, quick start, links. Keep it under one screen. | Feature details, architecture, history |
| [PRODUCT.md](PRODUCT.md) | What does the app do, for whom, and how does it behave? | Product definition, features, business rules, non-functional requirements, end-user instructions | Internals, implementation detail |
| [DEVELOPMENT.md](DEVELOPMENT.md) (this document) | How does it work and how do I change it? | Architecture, data model, dataset format, tests, code layout, packaging, release, this policy | End-user instructions, per-release history |
| [BACKLOG.md](BACKLOG.md) | What is planned next? | Prioritised change requests with context and requirements | Shipped work (remove it when released), design of shipped features |
| [Changelog](changelog/) | What changed, and when, per release? | One file per change request: original request, plan, updates, decisions, validation, release record | Routine code edits, full conversations |

### What to update

| If the change is… | Update |
|---|---|
| Visible to the user (feature, behaviour, UI, fix) | The active change request, then PRODUCT.md during release preparation |
| Architecture, build, packaging, tests or conventions | DEVELOPMENT.md |
| Data model, dataset format or design decisions | DEVELOPMENT.md |
| Install steps, scope or what the app is | README |

A change is not done until the matching documents are updated. If none apply, say so when reporting the change.

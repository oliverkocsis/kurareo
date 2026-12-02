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
- Content generation (the [daily content pipeline](#daily-content-pipeline)) is a separate, explicit, offline step the learner runs between sessions; the app itself never calls out to a model or the network at runtime. See [PRODUCT.md](PRODUCT.md#scope) for what's in and out of scope.
- Out of scope: sync across devices, multi-user support, gamification, reminders, grammar lessons, any network access during a practice session.

## Components

```text
app/
  src/
    app.py           entry point and startup
    db.py            SQLite schema
    loader.py        dataset import, stable card ids, change detection by file hash
    scheduler.py     FSRS (pure functions)
    checker.py       answer and sentence checking, diff
    focus.py         daily focus unit rotation
    session.py       practice queue: fixed 5-word batch, Learn and Recall, review mix, extra practice
    store.py         data access
    settings.py      learner settings
    transfer.py      JSON export and import
    ui/              PySide6 screens: home, review, curriculum, settings
  tests/             pytest suite for the non-UI logic
curriculum/          read-only datasets and level guides (see curriculum/README.md)
  daily/             generated daily-content datasets, one folder per date (see Daily content pipeline below)
pipeline/            daily content generation pipeline, run manually and separately from the app (see below)
```

### Curriculum import

The first start creates the database and imports every `curriculum/**/dataset.yaml` from the repository root, both the fixed hand-written datasets and any generated `curriculum/daily/<date>/dataset.yaml` files. Later starts re-import a dataset only when its file hash has changed. New cards are added and text is updated by card id without touching review state or history. The loader derives a stable card id from level, unit title, `dutch` and `english`, so changing any of those creates a new card. Datasets for levels other than B1 don't exist yet and are added in the same format.

### Daily content pipeline

`pipeline/daily.sh` generates one day's daily-content dataset from a real news article, independent of and run separately from the app itself (the app only ever reads the `curriculum/daily/<date>/dataset.yaml` it produces; it never shells out or calls a model at runtime). Run manually, typically once a day:

```sh
pipeline/daily.sh                      # today
pipeline/daily.sh 2026-12-01           # a specific date, regenerating it if it already exists
pipeline/daily.sh --articles 2         # more than one source article for the day
```

Three stages, each a separate step so a later stage can't silently compensate for an earlier one's mistakes:

1. **Download** (`pipeline/lib/download.py`, stdlib only) fetches article(s) from the NOS.nl general-news RSS feed, skipping URLs already recorded in `curriculum/daily/.used-urls` so a regeneration doesn't repeat an earlier day's source.
2. **Generate** (`codex exec` against `pipeline/lib/generate.md`) turns the raw article plus the B1 vocabulary/level reference into a draft `dataset.yaml`: an adapted reading passage and `vocab`-type cards.
3. **Verify** (`codex exec` against `pipeline/lib/verify.md`, a separate Codex invocation from generation) checks Dutch correctness, translation accuracy, B1 level fit, and that the source and reading are grounded in the real article rather than fabricated; it corrects what it can and removes what it can't verify.

All three stages run in a `mktemp` directory outside the repository's git root — the Codex `workspace-write` sandbox grants write access to the whole enclosing git repository when its working directory sits inside one (not just the directory passed to `-C`), so keeping that scratch directory outside the repo keeps each stage's blast radius to its own files. Only `curriculum/daily/<date>/dataset.yaml` is ever copied back into the repository, and only after it has been re-parsed with the app's own `loader.parse_dataset` (not just the verify stage's self-report) — a dataset that fails to load is never published. The scratch directory's path is printed at the end of a run and is safe to delete.

The exercise-type set is deliberately minimal for now (`vocab` only, matching the existing `word`/`phrase` card shape). More types (comprehension questions, cloze, etc.) are proposed as candidates and added one at a time in later increments, each its own small addition to `CARD_TYPES` and this dataset format — not committed to a full set up front.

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
        type: "word"            # word | phrase | vocab
        example_nl: "Ik blijf thuis, omdat ik ziek ben."   # optional
        example_en: "I stay at home because I am ill."      # optional: English translation of example_nl
        forms: "wachtte, heeft gewacht"                    # optional: noun plural, or verb imperfect + perfect
```

Datasets have no ids. Unit order and card order in the file become `position`.

**Daily-content units** (generated by `pipeline/daily.sh`, see [Daily content pipeline](#daily-content-pipeline) below) live in separate files at `curriculum/daily/<date>/dataset.yaml`, picked up by the same loader (`find_datasets` globs `curriculum/**/dataset.yaml`). A daily unit adds two unit-level fields, both required together:

```yaml
level: B1
language: nl
units:
  - title: "Daily: 2026-12-01 — Short Dutch title"
    source:                                       # required on a daily unit; omit entirely on a hand-written one
      title: "Original article title"
      url: "https://nos.nl/l/..."
      published_at: "Tue, 1 Dec 2026 21:56:09 +0100"
    reading: |                                     # required alongside source: the adapted B1 passage
      Een aangepaste, leesbare tekst op B1-niveau...
    cards:
      - english: "request"
        dutch: "het verzoek"
        type: "vocab"                              # first of the generated exercise types; more follow incrementally
        example_nl: "De advocaten dienen het verzoek in bij de rechter."
        example_en: "The lawyers file the request with the judge."
```

`source` is all-or-nothing: `loader.parse_dataset` rejects a unit whose `source` block is present but missing `title`, `url`, or `published_at`, rather than loading it with a blank or partial attribution. `source` and `reading` are both `None` on every existing hand-written unit; they only exist on pipeline-generated ones. The `units.source_title`, `units.source_url`, `units.source_published_at`, and `units.reading` columns hold them (nullable, added by a `_migrate` step for pre-existing databases).

### Export format

Export/import is versioned JSON (see `transfer.py`). Version 2 stores the FSRS fields (`stability`, `difficulty`); version 1 files are converted on import. Settings keys that no longer exist are ignored on import.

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

The suite in `app/tests/` covers the non-UI logic:

- `tests/test_scheduler.py`: the FSRS maths, learning steps, lapses, leeches, retention, determinism, the rating mapping and the migration.
- `tests/test_session.py`: the batch, resuming, the Learn and Recall flow, the review cap and time tracking.
- `tests/test_checker.py`: answer and sentence checking.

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

## Deployment and Release

### Packaging

```sh
.venv/bin/pyinstaller daily-dutch.spec    # builds dist/Daily Dutch.app (macOS) or dist/Daily Dutch/
```

The curriculum is bundled read-only, and learner data stays in the per-user data directory. `pyside6-deploy main.py` works as well. To bundle the datasets, add `--include-data-dir=../curriculum=curriculum` to the Nuitka options in the generated `pysidedeploy.spec`.

### Releasing

1. Follow the completion and release procedure in [AGENTS.md](../AGENTS.md): accepted change requests, release authorization, and documentation sync come before any release step below.
2. Rename `[Unreleased]` to the new version and date in each archived change request's Release section, or create the release entry as described in [Documentation](#documentation).
3. Bump `version` in `app/pyproject.toml`, and the version in the README status line.
4. Read [PRODUCT.md](PRODUCT.md) against the running app and fix anything that no longer matches.
5. Run the tests, build the package (see Packaging above), and tag the release.
6. A successful release is traceable to its Git tag (`vX.Y.Z`) and the corresponding `version` in `app/pyproject.toml`.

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

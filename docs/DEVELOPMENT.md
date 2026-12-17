# Development

For what the app does, see [PRODUCT.md](PRODUCT.md). For installation and quick start, see the [README](../README.md).

## Technology Stack

- Python 3.10+ desktop app.
- PySide6 (Qt) for the UI.
- SQLite through the standard `sqlite3` module for storage. No ORM or external runtime service is required for practice.
- PyInstaller (or `pyside6-deploy`) for packaging.

## Architecture

- Local-first and single-user. All data lives in one SQLite database file and can be exported and imported as JSON.
- The built-in curriculum is read-only to the learner. Generated units are imported into a separate ID namespace and use the same practice and scheduling tables.
- Every submitted answer is saved immediately. A checkpoint per unit identifies the next unanswered prompt.
- Scheduling is isolated in `scheduler.py` as pure functions, independent of the UI and storage. See [Scheduling](#scheduling) under Components.
- The learner never grades themselves; the rating comes from the answer check (see [Scheduling](#scheduling)).
- Launch should take under 2 seconds. The review screen must work without a mouse and support light and dark themes.
- Out of scope: Daily Dutch accounts or billing, sync across devices, multi-user support, gamification, reminders, grammar lessons.

## Components

```text
app/
  src/
    app.py           entry point and startup
    db.py            SQLite schema
    loader.py        dataset import, stable card ids, change detection by file hash
    scheduler.py     FSRS (pure functions)
    checker.py       answer and sentence checking, diff
    catalog.py       themed shelves, in-progress units and due recommendations
    focus.py         legacy daily rotation for unscoped session callers
    session.py       practice queue: fixed 5-word batch, Learn and Recall, review mix, extra practice
    store.py         data access
    settings.py      learner settings
    transfer.py      JSON export and import
    generated_units.py   versioned lesson validation and atomic SQLite import
    unit_generation.py   structured drafting, separate review and targeted repair
    codex_cli.py         subscription-only CLI transport for topic generation
    ollama.py            bounded loopback-only transport for historical benchmarks
    ui/              PySide6 screens and dialogs
  tests/             pytest suite for core logic and Qt user flows
curriculum/          read-only datasets and level guides (see curriculum/README.md)
```

### Curriculum import

The first start creates the database and imports every `curriculum/*/*/dataset.yaml` from the repository root. Later starts re-import a dataset only when its file hash has changed. New cards are added and text is updated by card id without touching review state or history. The loader derives a stable card id from level, unit title, `dutch` and `english`, so changing any of those creates a new card. Datasets for levels other than B1 don't exist yet and are added in the same format.

### Home catalog

`catalog.py` combines unit progress, first due time, and local navigation state. Active-level settings filter the Recommended Next shelf, not explicit unit selection. Home wraps the cards into a scrollable grid and opens unit-scoped practice from any shelf. Hiding changes a navigation flag only.

### Generated unit import

A version 1 lesson includes a title, CEFR level, communicative objective, 4–6 bilingual cards with paired examples, and one independent task with card references, success criteria, and a Dutch sample response. The generator assigns stable lesson-local IDs and uses the same answer-checking and scheduling path as built-in vocabulary. The independent task does not write reviews or alter scheduling. The learner submission is not part of the stored format.

Validation precedes writes. A content hash of the canonical unit determines its ID, so reimporting identical content leaves its cards and progress untouched. One SQLite savepoint inserts the unit, its definition and cards, and both initial review directions. Dataset refresh does not retire generated units.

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

**Learn, then Recall.** `session.mark_introduced` queues two unscheduled items that `next_item` serves before anything else: `ItemKind.RECALL` (English → Dutch, the word) and `ItemKind.EXAMPLE` (translate `example_en` into Dutch, checked against `example_nl` by `checker.check_sentence`). `Item.scheduled` is false for both: `PracticeSession.answer` doesn't touch `review_state` or `review_log`, and a wrong word recall is re-queued once (`retried`), a wrong sentence is not (other translations can be right). The scheduled tests are the learning steps from `introduce_card` (due after 1 and 2 minutes). They come up between the following new words through the normal mix, and the first success on them graduates the card. The queue is rebuilt from the stored batch and per-unit prompt checkpoint. Progress through the word retry and sentence recall is saved without changing the schedule.

**Sentence check.** `check_sentence` normalises both sides (case, punctuation, quote and dash styles, apostrophes removed, hyphens as spaces, spacing), treats accents as optional, and calls the answer almost correct when the edit distance is at most one per ten characters. It does no article or `/` handling. Word order and missing words are wrong. Only `example_nl` is accepted, so a valid alternative translation counts as wrong, which is harmless because the step is practice only. Cards need both `example_nl` and `example_en` for the sentence step, and otherwise skip it.

**Batches and resuming.** Unit-scoped practice keeps up to `BATCH_SIZE` (5) cards for the selected unit until their recalls are complete and both directions are verified (`interval_days >= 1`). A unit never draws new cards from a different unit. Cards reserved in `batch_cards` are excluded from new-card selection. The oldest legacy daily batch can contain cards from multiple units; each unit finishes its own portion first. A waiting new card is served when nothing is due or `MAX_REVIEWS_BETWEEN_NEW` (4) reviews have just been served. Active unit checkpoints survive restarts and are updated with introduction, recall completion and answer writes. A successful answer is saved when submitted, not when the learner dismisses feedback.

**Fixed, not configurable.** Batch size, reviews between new words, typing strictness (`STRICTNESS = "normal"`) and target retention are constants. `Settings` holds only active levels, daily goal and theme. The goal is an int in `GOAL_STEP` (5) minute steps from 5 to `GOAL_MAX` (600). A stored `null` or other value is coerced on load. Old keys in a database or export are ignored.

**Time.** `daily_session.seconds_active` stores the active seconds per date. The review screen counts one second per tick while there was input in the last 30 seconds and writes every 15 seconds, on every answer, and on stop or close. Home and the review screen read it back, so the total survives closing and reopening. The per-day rows are kept for statistics.

## Data Models

The schema is in `app/src/db.py`. The main tables:

| Table | Holds |
|---|---|
| `units` | `id`, language, level, `title`, `position`, `retired` |
| `generated_units` | Versioned canonical lesson JSON by generated unit ID, including its task |
| `cards` | `id`, `unit_id`, `position`, `english`, `dutch`, `type`, `example_nl`, `example_en`, `forms`, `retired` |
| `review_state` | One row per card and direction: `stability`, `difficulty`, `interval_days`, `due_at` (null until introduced), `reps`, `lapses`, `last_reviewed_at` (`ease` is an unused SM-2 leftover) |
| `review_log` | One row per answer: `card_id`, `timestamp`, `direction`, `result` (rating derived from the answer), `answer` (check outcome), `response_ms` |
| `daily_session` | One row per day: `focus_unit_id`, `seconds_active`, `cards_reviewed`, `new_cards_added` (statistics only; nothing limits new cards per day) |
| `datasets` | File hash per imported dataset, used for change detection |
| `batch_cards` | New-card batches by the card's unit: `card_id`, `position`, `recalled` (whether the recalls after learning are done) |
| `unit_navigation` | Last opened time, Continue Learning visibility, and any unanswered card, prompt kind, direction and recall retry |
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

Export/import is versioned JSON (see `transfer.py`). Version 4 includes generated lesson definitions so they can be restored before their review state and history. Version 3 includes batches and unit navigation. Version 1 (SM-2) and version 2 (FSRS) are still accepted; they restore without a prompt or batch checkpoint. Settings keys that no longer exist are ignored on import.

## Integrations

Experimental generation finds a separately installed Codex executable on PATH (with common macOS install locations as fallbacks) and checks that it is signed in with ChatGPT. The app supplies no API credentials and does not fall back to another provider. Codex CLI 0.175.0 was verified for this release.

The app invokes `codex exec` separately for a structured draft and review with `gpt-6.1-terra` at medium reasoning effort. A substantive finding can trigger one targeted repair and one recheck. Each invocation uses an empty working directory and an ephemeral, read-only session with tools disabled; prompts go through stdin. Calls are bounded by deadlines and output size. The worker handles generation and review; only the UI thread can commit a validated unit. Ollama remains available to the historical evaluation script, not as an app fallback.

## Development Standards

- For foreign-language tutoring, conversation practice, learner feedback, or language lesson and assessment design, read and follow the [teacher skill](../.agents/skills/teacher/SKILL.md). Use the same skill when the user asks for `$teacher`.
- Keep changes focused: one purpose per commit or pull request.
- Put scheduling, checking and session logic in the non-UI modules and cover it with tests. Keep the `ui/` code thin.
- Update the documentation in the same change as the code (see [Documentation](#documentation) below).

## Testing and Validation

```sh
.venv/bin/pytest
```

The suite in `app/tests/` covers core logic and the Qt entry points:

- `tests/test_scheduler.py`: the FSRS maths, learning steps, lapses, leeches, retention, determinism, the rating mapping and the migration.
- `tests/test_session.py`: the batch, resuming, the Learn and Recall flow, the review cap and time tracking.
- `tests/test_checker.py`: answer and sentence checking.
- `tests/test_catalog.py` and `tests/test_catalog_ui.py`: shelves, review ordering, isolation, resume and keyboard walkthroughs (Qt offscreen).
- `tests/test_transfer.py`: backup and restore, including earlier formats.
- `tests/test_generated_units.py`, `tests/test_unit_generation.py` and `tests/test_codex_cli.py`: generation validation, CLI authentication and cancellation, atomic import, and generated-unit practice. `scripts/evaluate_units.py` runs synthetic Ollama benchmarks; `scripts/verify_generated_ui.py` checks live Codex generation or replays a validated unit on a disposable snapshot.

See the [AI unit generation benchmark summary](ai-unit-generation-benchmarks.md) for the model comparison and evaluation criteria.

## Security

- Practice and backups do not require a network connection. Generation sends the submitted topic, chosen level, and necessary lesson artifacts to OpenAI through the learner's ChatGPT-signed-in Codex CLI. It does not send the local database, settings, history or progress.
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

1. Follow [AGENTS.md](../AGENTS.md): present the verified implementation and wait for explicit acceptance for release. That acceptance covers documentation updates, commits, pushes, any required merges, release, and closeout.
2. Synchronize the product and technical documentation with the accepted behavior. Set the same version in [pyproject.toml](../app/pyproject.toml), the [runtime version](../app/src/__init__.py), and the [README status line](../README.md). Check that neither a local nor a published tag already uses the version. Keep the change request active and leave its Release fields blank.
3. Run the tests, build the package, and verify its version and launch without touching the learner's database (use `--db` with a temporary path). Record the results in the active request and commit the release candidate with the synchronized documentation.
4. Integrate the candidate into `origin/main`. For a candidate on local `main`, push a normal fast-forward with `git push origin main`. If work is on a branch or GitHub requires a pull request, push the branch, merge the approved candidate into `main`, and verify the resulting integrated commit before tagging. Never force-push to release.
5. Create an annotated tag `vX.Y.Z` at the verified candidate commit on `main` and push it explicitly with `git push origin refs/tags/vX.Y.Z`. Verify with `git ls-remote origin 'refs/tags/vX.Y.Z^{}'` that the published tag resolves to the same candidate commit and that the tagged source and tested package report the same version. The verified Git tag is the release reference; a separate GitHub Release is not required.
6. Only after verification, fill in the active request's Release fields and move it to `docs/changelog/YYYYMMDD_change-request-title.md`, using the actual release date and original title. Do not edit prior archives. Remove the released backlog item (or the file if it is now empty), commit the archive and backlog together, and integrate that commit into `origin/main` using the same workflow as the candidate. Confirm the closeout commit is on the remote. Do not move the release tag to the closeout commit.

### Recovery

If a release step fails, retain the active change request records and backlog items, record the failure in the change request's Validation section, and retry from the failed step. Do not archive a change request or remove its backlog item until the release is confirmed successful.

To roll back an installed version, use the package from the previous verified tag and restore a compatible backup or a copy of the pre-upgrade database if necessary. Do not overwrite the current learner data without preserving a copy. To restore previous behavior on published `main`, use a reviewed revert or follow-up commit, verify it, and release it under a new version. Do not rewrite published history or move an existing release tag.

## Operations

This is a desktop app with no backend service to operate. Each learner runs their own local instance; there is no server-side monitoring, logging aggregation, or on-call process. Learner-reported issues are diagnosed from the exported JSON (see [PRODUCT.md](PRODUCT.md#data-ownership-export-and-import)) and the steps in [PRODUCT.md's Troubleshooting](PRODUCT.md#troubleshooting).

## Documentation

Each fact has one home. Link to it from elsewhere instead of copying it.

| Document | Answers | Contains | Leave out |
|---|---|---|---|
| [README](../README.md) | What is this and how do I start? | One-paragraph pitch, quick start, links. Keep it under one screen. | Feature details, architecture, history |
| [PRODUCT.md](PRODUCT.md) | What does the app do, for whom, and how does it behave? | Product definition, features, business rules, non-functional requirements, end-user instructions | Internals, implementation detail |
| [DEVELOPMENT.md](DEVELOPMENT.md) (this document) | How does it work and how do I change it? | Architecture, data model, dataset format, tests, code layout, packaging, release, this policy | End-user instructions, per-release history |
| [Backlog](backlog/) | What is planned next? | Related change requests grouped in `NNNN-title.md` files, ordered by four-digit priority prefix | Shipped work (remove it when released), design of shipped features |
| [Changelog](changelog/) | What changed, and when, per release? | One file per change request: original request, plan, updates, decisions, validation, release record | Routine code edits, full conversations |

Use multiples of 100 for new backlog files, and insert between existing prefixes when needed. Within each file, list requests in priority order with one level-two heading per request and **Context** and **Requirements** sections. Use the [change request template](../AGENTS.md#change-request-template) when development starts. Review archived records newest first; if a date/title filename collides, append the next unused numeric suffix before `.md`.

### What to update

| If the change is… | Update |
|---|---|
| Visible to the user (feature, behaviour, UI, fix) | The active change request, then PRODUCT.md during release preparation |
| Architecture, build, packaging, tests or conventions | DEVELOPMENT.md |
| Data model, dataset format or design decisions | DEVELOPMENT.md |
| Install steps, scope or what the app is | README |

A change is not done until the matching documents are updated. If none apply, say so when reporting the change.

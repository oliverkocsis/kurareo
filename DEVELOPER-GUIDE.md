# Daily Dutch developer guide

For what the app does, see the [README](README.md). For how to use it, see the [user guide](USER-GUIDE.md).

## Design

- Python 3 desktop app with PySide6 (Qt) and SQLite through the standard `sqlite3` module. No network is needed after setup.
- Local-first and single-user. Data lives in one database file and can be exported and imported as JSON.
- The curriculum is read-only to the learner. Only dataset files change cards.
- Every answer is saved immediately, so quitting mid-session loses nothing and the next session resumes from the saved state.
- Launch should take under 2 seconds. The review screen must work without a mouse and support light and dark themes.
- Scheduling is isolated in `scheduler.py` (pure functions), so SM-2 can be replaced by FSRS without touching sessions or storage.
- Out of scope: sync across devices, multi-user support, gamification, reminders, grammar lessons and AI-generated cards.

## Setup

Requires Python 3.10 or newer. All commands run from the `app/` folder.

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/daily-dutch          # or: .venv/bin/python main.py
```

Options:

- `--db PATH` uses a different database file. You can also set `DAILY_DUTCH_DB`. The default is the per-user data directory (see the [user guide](USER-GUIDE.md#your-data)).
- `--curriculum DIR` loads datasets from another folder. You can also set `DAILY_DUTCH_CURRICULUM`.

## Tests

```sh
.venv/bin/pytest
```

The suite in `app/tests/` covers the non-UI logic.

## Code layout

```text
app/
  src/
    app.py           entry point and startup
    db.py            SQLite schema
    loader.py        dataset import, stable card ids, change detection by file hash
    scheduler.py     SM-2 (pure functions)
    checker.py       answer checking and diff
    focus.py         daily focus unit rotation
    session.py       practice queue: new/review mix, relearning, extra practice
    store.py         data access
    settings.py      learner settings
    transfer.py      JSON export and import
    ui/              PySide6 screens: home, review, curriculum, settings
  tests/             pytest suite for the non-UI logic
curriculum/          read-only datasets and level guides (see curriculum/README.md)
```

## Curriculum import

The first start creates the database and imports every `curriculum/*/*/dataset.yaml` from the repository root. Later starts re-import a dataset only when its file hash has changed. New cards are added and text is updated by card id without touching review state or history. The loader derives a stable card id from level, unit title, `dutch` and `english`, so changing any of those creates a new card. Datasets for levels other than B1 don't exist yet and are added in the same format.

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
        forms: "wachtte, heeft gewacht"                    # optional: noun plural, or verb imperfect + perfect
```

Datasets have no ids. Unit order and card order in the file become `position`.

## Data model

The schema is in `app/src/db.py`. The main tables:

| Table | Holds |
|---|---|
| `units` | `id`, language, level, `title`, `position`, `retired` |
| `cards` | `id`, `unit_id`, `position`, `english`, `dutch`, `type`, `example_nl`, `forms`, `retired` |
| `review_state` | One row per card and direction: `ease`, `interval_days`, `due_at` (null until introduced), `reps`, `lapses` |
| `review_log` | One row per answer: `card_id`, `timestamp`, `direction`, `result` (rating), `answer` (check outcome), `response_ms` |
| `daily_session` | One row per day: `focus_unit_id`, `seconds_active`, `cards_reviewed`, `new_cards_added` |
| `datasets` | File hash per imported dataset, used for change detection |
| `settings`, `meta` | Learner settings (JSON values) and internal values |

Cards and units that disappear from a dataset are marked `retired`, not deleted, so progress and history survive.

## Packaging

```sh
.venv/bin/pyinstaller daily-dutch.spec    # builds dist/Daily Dutch.app (macOS) or dist/Daily Dutch/
```

The curriculum is bundled read-only, and learner data stays in the per-user data directory. `pyside6-deploy main.py` works as well. To bundle the datasets, add `--include-data-dir=../curriculum=curriculum` to the Nuitka options in the generated `pysidedeploy.spec`.

## Contributing

- Keep changes focused: one purpose per commit or pull request.
- Run the tests before you push.
- Put scheduling, checking and session logic in the non-UI modules and cover it with tests. Keep the `ui/` code thin.
- Update the documentation in the same change as the code (see below).

## Documentation

Each fact has one home. Link to it from elsewhere instead of copying it.

| Document | Answers | Contains | Leave out |
|---|---|---|---|
| [README](README.md) | What is this and how do I start? | One-paragraph pitch, quick start, links. Keep it under one screen. | Feature details, architecture, history |
| [User guide](USER-GUIDE.md) | How do I do X? | Workflows, shortcuts, settings, data and backups, troubleshooting, in user terms | Code structure, internals |
| [Developer guide](DEVELOPER-GUIDE.md) | How does it work and how do I change it? | Setup, design, data model, dataset format, tests, code layout, packaging, contributing, this policy | End-user instructions, per-release history |
| [Changelog](CHANGELOG.md) | What changed in each version? | One line per user-visible change | Refactors, internal changes, explanations |

### What to update

| If the change is… | Update |
|---|---|
| Visible to the user (feature, behaviour, UI, fix) | Changelog and user guide |
| Architecture, build, packaging, tests or conventions | Developer guide |
| Data model, dataset format or design decisions | Developer guide |
| Install steps, scope or what the app is | README |

A change is not done until the matching documents are updated. If none apply, say so in the pull request.

### Changelog rules

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

1. Add the entry when you merge the change, under `## [Unreleased]`. Don't reconstruct entries at release time.
2. Write one line per change, starting with a verb, from the user's point of view: "Added dark mode", not "Refactored ThemeProvider".
3. Group entries under Added, Changed, Deprecated, Removed, Fixed and Security.
4. Skip refactors, typo fixes and dependency bumps unless users notice them.
5. Mark breaking changes with **Breaking:** and add a one-line migration hint.
6. Link an issue or pull request instead of explaining.

### Releasing

1. Rename `[Unreleased]` to the new version and date (`## [1.2.0] - 2026-01-31`) and add a fresh empty `[Unreleased]` above it.
2. Bump `version` in `app/pyproject.toml`, and the version in the README status line.
3. Read the user guide against the running app and fix anything that no longer matches.
4. Run the tests, build the package and tag the release.

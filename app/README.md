# Daily Dutch

A local-first desktop app for practising English→Dutch vocabulary and phrases every day with spaced repetition. It is built from [SPEC.md](../SPEC.md) and uses the curriculum in [`../curriculum/`](../curriculum/README.md).

All commands below run from this `app/` folder.

## Run it

Requires Python 3.10 or newer.

```sh
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/daily-dutch          # or: .venv/bin/python main.py
```

Options:

- `--db PATH` uses a different database file. The default is the per-user data directory: `~/Library/Application Support/Daily Dutch/` on macOS, `%APPDATA%\Daily Dutch\` on Windows and `~/.local/share/daily-dutch/` on Linux. You can also set `DAILY_DUTCH_DB`.
- `--curriculum DIR` loads datasets from another folder. You can also set `DAILY_DUTCH_CURRICULUM`.

The first start creates the database and imports every `curriculum/*/*/dataset.yaml` from the repository root. Later starts re-import a dataset only when its file hash has changed. New cards are added and text is updated without touching your progress.

## How to practise

1. **Home** shows today's focus unit, how many cards are due, the new cards learned today and the minutes practised against your daily goal. Press **Enter** (or click **Practice**) to start.
2. A **new card** shows the English, the Dutch, the forms and an example. Press **Enter** when you've got it. You are tested on it a minute or so later, in both directions.
3. For a **review**, type the answer and press **Enter**. The app ignores case and punctuation, accents are optional, and small typos count as *almost correct*. A diff shows what was missing (green) and what was extra (red).
4. **Rate** the card with **1** Again, **2** Hard, **3** Good or **4** Easy. **Enter** takes the highlighted suggestion. Each button shows when the card comes back.
5. Press **Esc** to stop at any time. Every answer is saved straight away.

Shortcuts outside a session: **Ctrl+1** Home, **Ctrl+2** Curriculum, **Ctrl+,** Settings (Cmd on macOS).

## How it works

| Topic | Behaviour |
|---|---|
| Directions | Each card is scheduled separately for EN→NL and NL→EN. |
| Scheduling | SM-2 with four ratings. *Again* brings the card back in a minute. The first successful intervals are 1 day and then 6 days (Hard is shorter, Easy longer), and after that the interval grows by the card's ease factor. |
| Daily focus unit | One unit per day, rotating in curriculum order (level, then unit) and wrapping around. It always differs from the previous day's unit and skips units with nothing left to introduce. If today's unit runs out, the next unit takes over. |
| Session mix | After each new card the app serves up to 2 due reviews (configurable). In-session relearning comes first, then the oldest due cards, then the weakest (lowest ease). New cards never wait for a backlog. |
| Daily limit | 15 new cards per day by default (configurable, or off). When the limit is reached and nothing is due, the app offers **extra practice** on the cards due soonest. A success there doesn't change the schedule, and a miss brings the card back. |
| Timer | Counts active time only and pauses after 30 seconds without a key press or click. The daily goal (30 minutes by default, or off) only fills a progress bar. |
| Answer checking | `a / b` lists alternatives, and `(…)` marks optional words or hints. A leading English *to*, *the* or *a* is optional. A missing or wrong Dutch *de* or *het* makes the answer almost correct. **Strictness** can be lenient, normal or strict (strict means no typos and accents must be right). |
| Learned | A card counts as learned when both directions have an interval of at least 21 days (shown on the Curriculum screen). |
| Data | SQLite, saved after every review. **Settings → Export/Import** (or the File menu) writes your progress, history and settings to JSON and restores them. Import replaces the current progress. |
| Themes | Light, dark or follow the system. |

## Code layout

```text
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
```

Run the tests with `.venv/bin/pytest`.

## Package it

```sh
.venv/bin/pyinstaller daily-dutch.spec    # builds dist/Daily Dutch.app (macOS) or dist/Daily Dutch/
```

The curriculum is bundled read-only, and learner data stays in the per-user data directory. `pyside6-deploy main.py` works as well. To bundle the datasets, add `--include-data-dir=../curriculum=curriculum` to the Nuitka options in the generated `pysidedeploy.spec`.

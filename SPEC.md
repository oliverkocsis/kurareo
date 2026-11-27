# Dutch Trainer: Desktop App Spec

## Goal
Help one learner practice English→Dutch vocabulary and phrases every day, using continuous spaced repetition over a fixed curriculum. Session length is up to the learner (minutes or hours). A daily time goal, 30 minutes by default, is only a configurable target.

## Platform and stack
- Cross-platform desktop app in Python 3 with PySide6 (Qt), local-first design.
- SQLite storage via the standard `sqlite3` module, no account, and no network needed after setup.
- Packaging with `pyside6-deploy` or PyInstaller.
- Single user, with data in a local file that can be exported and imported as JSON.

## Content model
- **Dataset file**: one YAML file per level at `curriculum/<language>/<level>/dataset.yaml` (e.g. `curriculum/dutch/b1/dataset.yaml`) with this shape:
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
  The B1 file has 13 units and about 770 cards. Datasets for A1, A2 and B2–C2 don't exist yet and are added later in the same format.
- **Unit**: `id`, `level`, `title`, `position` (order of the unit in the dataset).
- **Card**: `id`, `unit_id`, `position`, `english`, `dutch`, `type`, `example_nl` (optional), `forms` (optional). The dataset has no ids, so the loader derives a stable `id` from level, unit title, `dutch` and `english`.
- **Review state** per card and direction: `ease`, `interval_days`, `due_at`, `reps`, `lapses`.
- **Review log**: `card_id`, `timestamp`, `direction`, `result`, `response_ms`.
- **Daily session**: `date`, `focus_unit_id`, `seconds_active`, `cards_reviewed`, `new_cards_added`.

## Core features
1. **Curriculum loading**
   - The curriculum is fixed and read-only in the app. There is no card creation, editing or import by the learner.
   - On first start, with no database present (a clean slate), the app creates the database and loads every `curriculum/*/*/dataset.yaml` into it: units, cards, and empty review state.
   - On later starts the app doesn't reload. It re-imports only when a dataset file has changed (file hash), adding new cards and updating text by `id` without touching review state or history.
   - The active levels are a setting. The default is every level that has a dataset, in level order.
2. **Review (spaced repetition)**
   - Each card is practiced in both directions (EN→NL and NL→EN), and each direction is scheduled separately.
   - The learner types the answer. The app checks it, ignoring case and showing a diff.
   - Typos are tolerated with an "almost correct" status, and diacritics are optional.
   - The learner then rates the card: Again, Hard, Good or Easy.
   - Scheduling uses SM-2, with FSRS as a later option.
   - Failed cards re-enter the same session within minutes.
3. **Daily focus unit**
   - Each day the app picks one focus unit and teaches that day's new cards only from it.
   - The focus unit differs from the previous day. Units rotate in curriculum order (level, then unit position) and wrap around after the last one.
   - Units with no unintroduced cards are skipped. Each unit continues from its next unintroduced card, so a unit is spread over several days.
   - If the focus unit runs out of new cards during the day, the app continues with the next unit in the rotation.
   - The learner can't pick the unit, since the curriculum drives the order.
4. **Continuous practice session**
   - A "Practice" button starts an open-ended session with no fixed length. The learner stops whenever they want.
   - The queue is built on the fly and interleaves two sources: new cards from today's focus unit, and spaced-repetition reviews of cards from earlier days and other units. Reviews are the due cards, oldest and weakest first.
   - Mix: after each new card, the app serves up to 2 due reviews (configurable ratio). New cards are never blocked by a backlog. When no reviews are due, new cards continue, and when no new cards remain, reviews continue.
   - A new card is shown with its answer, `forms` and `example_nl` first, then tested later in the session like any other card.
   - When the daily new-card limit is reached and nothing is due, the app offers extra practice from the cards due soonest, until the curriculum is exhausted.
   - A visible timer counts active time only. It pauses when idle for more than 30 seconds.
   - The daily time goal (default 30 minutes, configurable, can be turned off) only drives a progress indicator. Reaching it doesn't end the session or change scheduling.
   - New cards are capped per day (default 15, configurable, can be turned off) so the backlog doesn't snowball.
   - Quitting mid-session loses nothing and the next session resumes from the saved state.

## Screens
- **Home**: today's focus unit, due count, "Practice", minutes practiced today (against the daily goal, if set).
- **Review**: prompt, input box, feedback (with `forms` and `example_nl`), rating buttons, timer, progress bar.
- **Curriculum**: read-only list of levels, units and cards, with introduced and learned progress per unit.
- **Settings**: active levels, daily time goal (minutes or off), new-cards/day limit (number or off), new-to-review mix ratio, typing strictness.

## Keyboard flow
Enter submits an answer

## Non-functional
- Launches in under 2s, with fully offline use.
- Data is auto-saved after every review, so quitting mid-session loses nothing.
- The review UI needs no mouse, and it supports light and dark themes.

## Out of scope
Sync across devices, multi-user support, gamification (streaks, badges, points), reminders, grammar lessons, and AI-generated cards.
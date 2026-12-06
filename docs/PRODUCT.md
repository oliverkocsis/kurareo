# Product

## Product Definition

### Problem

Learning vocabulary in a new language requires frequent, well-timed review. Generic flashcard tools require learners to build and maintain their own decks, and most apps add accounts, sync, gamification or social features that add friction without improving retention.

### Target Users

A single learner who wants a ready-made Dutch curriculum for daily practice. The first guided lessons are for adults with a strong A2 or emerging B1 foundation.

### Existing Alternatives

General-purpose spaced-repetition tools (e.g. Anki) that require the learner to source or build their own deck and configure scheduling. Gamified language apps that optimise for engagement (streaks, badges, points) over retention.

### Value Proposition

A ready-made, leveled Dutch curriculum with spaced repetition that runs entirely offline, requires no account, and keeps all progress on the learner's own computer.

### Solution

A local-first desktop app with two practice modes. Guided lessons use written Dutch, comprehension and grammar exercises, and independent writing. Vocabulary practice presents one focus unit per day, introduces new cards in small batches, and uses FSRS to schedule typed recall in both directions.

### Success Criteria

The learner can practise daily with no setup beyond installing the app, never loses progress, and the app surfaces the right cards at the right time without requiring the learner to manage the schedule themselves.

### Scope

The app includes daily vocabulary practice, three guided Mid-B1 lessons with reading and grammar practice, a fixed leveled curriculum, spaced repetition, typed-answer checking, and local progress with export and import. Desktop packaging targets macOS, Windows and Linux.

Accounts, device sync, multi-user support, gamification, reminders and AI-generated cards are outside the product scope. Audio playback, speaking practice and automated feedback on open responses are planned for later increments.

Only the B1 Dutch dataset exists so far. Other CEFR levels (A1, A2, B2, C1, C2) have curriculum guides in [curriculum/README.md](../curriculum/README.md) and get datasets later.

## Features

### Guided lessons

- **Start de les** on Home opens the next lesson in sequence. Home shows its objective and an approximate 15-minute target. After a pause, **Hervat de les** resumes the saved phase and any unfinished response. Lessons stay in order across days and restarts.
- Each lesson follows five phases. **Ophalen** recalls up to two due vocabulary cards. **Begrijpen** presents the source as text and asks comprehension questions. **Oefenen** practises the grammar in context. **Toepassen** asks the learner to write a response in a new situation. **Terugkijken** shows a model and a rubric for self-comparison.
- Prompts are in Dutch, with optional English support where provided. Comprehension and grammar exercises give immediate feedback. Closed grammar answers accept the authored variants with case, spacing and ordinary punctuation tolerance.
- An unaided vocabulary recall answer can update the same due review used by vocabulary practice. The remaining phases are unscheduled. Apply responses are saved locally for self-comparison.
- Curriculum lists lesson progress, including when a completed lesson's writing task was skipped. Home shows when all available lessons are complete or a saved lesson version is unavailable.

### Vocabulary practice

- **Home** shows today's focus unit, how many cards are due, the new cards introduced today, and minutes practised against the daily goal. The learner starts the session from here.
- A session has no fixed length and ends whenever the learner stops; every answer is saved immediately, so quitting mid-session loses nothing and the next session resumes exactly where it left off.
- The app decides the mix: due reviews come between new words a few at a time, so a backlog never blocks new words and new words never starve reviews.
- When nothing is due and no new cards remain, the app offers **extra practice** on the cards due soonest. A success there doesn't change the schedule; a miss reschedules the card.

### Daily focus unit

- One curriculum unit is active per day, rotating in curriculum order (level, then unit). It always differs from yesterday's unit and skips units with nothing left to introduce. If the day's unit runs out of new cards, the next unit takes over automatically. The learner cannot choose the unit.

### New-card batches, Learn and Recall

- New cards are introduced in a fixed batch of 5. The same 5 stay active, across restarts and days, until every card in the batch is verified (answered correctly in both directions); then the next 5 start automatically. A card answered wrong again holds the batch back until it is answered right.
- **Learn:** a new card shows the English, the Dutch, any word forms, and an example sentence.
- **Recall:** immediately after learning, the card is tested twice, unscheduled: first the Dutch word itself, then a translation of the example sentence from English into Dutch. Neither affects the schedule. A missed word recall is retried once; a missed sentence recall is not. The scheduled, real test of the card happens a minute or two later, interleaved with the following new words.

### Two-directional scheduling with FSRS

- Each card is scheduled independently for EN→NL and NL→EN, using FSRS (Free Spaced Repetition Scheduler), which models each card's memory stability and difficulty and schedules the next review for roughly a 90% chance of recall.
- The learner never rates their own answer. The rating is derived automatically from the answer check: correct → Good, almost correct (e.g. a small typo, a missing *de*/*het*) → Hard, wrong → Again.
- A new card is tested about a minute after it's shown (the learning step). A correct answer first brings it back in about 3 days, then at longer and longer gaps on further successes. A wrong answer brings it back in a minute and shortens the next gap.
- A card forgotten 8 times is flagged as a leech, with a tip to try a mnemonic or use it in a sentence.
- A card counts as learned when both directions have an interval of at least 21 days; the Curriculum screen shows this per unit.

### Answer and sentence checking

- Typed answers tolerate case, punctuation, and missing accents, and small typos count as *almost correct* rather than wrong. A diff shows what was missing (green) and what was extra (red).
- `a / b` in a dataset answer lists acceptable alternatives, and `(…)` marks optional words or hints. A leading English *to*, *the* or *a* is optional. A missing or wrong Dutch *de* or *het* makes the answer almost correct rather than wrong.
- Translated example sentences also ignore extra spaces, curly vs. straight quotes, dashes, apostrophes, and hyphens vs. spaces (e.g. *zonne-energie* vs. *zonne energie*), and tolerate about one typo per ten characters. Word order and missing words still count as wrong. Only the dataset's own translation is accepted, so a correct but different translation is marked *not quite* — harmless, since this step is practice only and doesn't affect scheduling.

### Curriculum

- The curriculum is read-only to the learner: cards, units and levels come only from dataset files, never from in-app editing. See [curriculum/README.md](../curriculum/README.md) for the CEFR level structure.
- The Curriculum screen shows introduced and learned cards per unit.

### Settings

- **Active levels:** which CEFR levels to learn from. Defaults to every level that has a dataset.
- **Daily time goal:** target practice minutes per day, 30 by default, always on, adjustable in 5-minute steps from 5 to 600.
- **Theme:** light, dark, or follow the system.

### Data ownership, export and import

- All progress is stored locally in a per-user database file and saved after every review; no account and no network access is required.
- JSON backups include vocabulary progress and the active batch, lesson progress and typed responses, review history, and settings. Import replaces the current progress and settings. An imported lesson in progress requires the matching trusted curriculum version to resume.
- Backups from earlier releases can be imported. Backups made by 0.3.0 require 0.3.0 or later.

### Time tracking

- Both modes contribute to the daily practice total on Home. Time tracking pauses after 30 seconds without a key press or click. The configurable daily time goal and the guided lesson's approximate 15-minute target remain separate and neither limits practice.

## Business Rules

- A card is "learned" when both directions (EN→NL and NL→EN) have a scheduled interval of at least 21 days.
- FSRS ratings are derived from the vocabulary answer check. Guided writing uses a model and rubric for self-comparison.
- The new-card batch size is fixed at 5 and is not configurable by the learner.
- Only the exact translation stored in the dataset is accepted for sentence recall and sentence practice; this is a deliberate simplification since these steps don't affect scheduling.

## Non-functional Requirements

- Works fully offline; no account or network access required after installation.
- Launch takes under 2 seconds.
- Both practice modes work without a mouse and support light and dark themes.
- Runs on macOS, Windows and Linux.
- No learner data leaves the local machine except through explicit export.

## Miscellaneous

### Keyboard shortcuts

Use **Ctrl+1** for Home, **Ctrl+2** for Curriculum, and **Ctrl+,** for Settings (Cmd on macOS). In a session, press **Enter** to continue or **Esc** to pause. In the guided writing task, **Enter** inserts a line break and **Ctrl+Enter** (Cmd+Enter on macOS) submits the response.

### Where data is stored

| System | Location |
|---|---|
| macOS | `~/Library/Application Support/Daily Dutch/` |
| Windows | `%APPDATA%\Daily Dutch\` |
| Linux | `~/.local/share/daily-dutch/` |

### Troubleshooting

- A typo is marked *almost correct* (scheduled as Hard, not a miss); anything further off, such as a different word, is wrong. Typing strictness is fixed and not configurable.
- To start over, close the app and delete the data folder above; the next start creates a fresh database.

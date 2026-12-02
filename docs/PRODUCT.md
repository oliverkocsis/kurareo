# Product

## Product Definition

### Problem

Learning vocabulary in a new language requires frequent, well-timed review. Generic flashcard tools require learners to build and maintain their own decks, and most apps add accounts, sync, gamification or social features that add friction without improving retention.

### Target Users

A single learner practising English→Dutch vocabulary and phrases daily, who wants a ready-made curriculum that keeps growing from real, current content rather than a tool for building their own deck by hand.

### Existing Alternatives

General-purpose spaced-repetition tools (e.g. Anki) that require the learner to source or build their own deck and configure scheduling. Gamified language apps that optimise for engagement (streaks, badges, points) over retention.

### Value Proposition

A ready-made, leveled Dutch curriculum with spaced repetition that runs entirely offline, requires no account, and keeps all progress on the learner's own computer.

### Solution

A local-first desktop app that presents one focus unit per day from a growing curriculum, introduces new cards in small batches, tests each card in both directions, checks typed answers, and reschedules reviews with FSRS based on how well the learner actually recalls each card.

### Success Criteria

The learner can practise daily with no setup beyond installing the app, never loses progress, and the app surfaces the right cards at the right time without requiring the learner to manage the schedule themselves.

### Scope

In scope: daily practice sessions, a leveled curriculum that combines a fixed hand-written dataset with AI-generated daily content, spaced repetition scheduling, typed-answer checking, local data storage with export/import, and desktop packaging for macOS, Windows and Linux.

Out of scope: accounts, sync across devices, multi-user support, gamification (streaks, badges, points), reminders, and grammar lessons.

Only the B1 Dutch dataset exists so far. Other CEFR levels (A1, A2, B2, C1, C2) have curriculum guides in [curriculum/README.md](../curriculum/README.md) and get datasets later.

### Daily content pipeline

Alongside the fixed B1 dataset, a separate offline pipeline (run manually by the learner, typically once a day, outside the app) downloads a real Dutch news article, adapts it into a B1-level reading passage, generates vocabulary/expression cards from it, and verifies the result with AI before it's added as its own curriculum unit. This is how the deck grows past the fixed curriculum over time, grounded in real current content rather than only a pre-written list. See [DEVELOPMENT.md](DEVELOPMENT.md#daily-content-pipeline) for how it works.

## Features

### Daily practice session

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
- The learner can export progress, history and settings to a JSON file, and import a JSON file to restore it, replacing current progress. This is the supported way to back up or move progress to another computer.

### Time tracking

- The app counts only active practice time (pausing after 30 seconds with no key press or click) against the daily goal, shown on Home and the practice screen. The daily goal only fills a progress bar; it doesn't gate practice.

## Business Rules

- A card is "learned" when both directions (EN→NL and NL→EN) have a scheduled interval of at least 21 days.
- The rating for every answer is derived from the answer check; the learner never self-rates.
- The new-card batch size is fixed at 5 and is not configurable by the learner.
- Only the exact translation stored in the dataset is accepted for sentence recall and sentence practice; this is a deliberate simplification since these steps don't affect scheduling.

## Non-functional Requirements

- Practice sessions work fully offline; no account or network access required to use the app day to day. The separate [daily content pipeline](#daily-content-pipeline) is an explicit, manually-run step between sessions and does need network access to download an article and generate content; the app itself never calls out to a model or the network while the learner is practising.
- Launch takes under 2 seconds.
- The review screen works without a mouse and supports light and dark themes.
- Runs on macOS, Windows and Linux.
- No learner data leaves the local machine except through explicit export.

## Miscellaneous

### Keyboard shortcuts

Outside a session: **Ctrl+1** Home, **Ctrl+2** Curriculum, **Ctrl+,** Settings (Cmd on macOS). In a session: **Enter** continue, **Esc** stop.

### Where data is stored

| System | Location |
|---|---|
| macOS | `~/Library/Application Support/Daily Dutch/` |
| Windows | `%APPDATA%\Daily Dutch\` |
| Linux | `~/.local/share/daily-dutch/` |

### Troubleshooting

- A typo is marked *almost correct* (scheduled as Hard, not a miss); anything further off, such as a different word, is wrong. Typing strictness is fixed and not configurable.
- To start over, close the app and delete the data folder above; the next start creates a fresh database.

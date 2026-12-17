# Product

## Product Definition

### Problem

Learning vocabulary in a new language requires frequent, well-timed review. Generic flashcard tools require learners to build and maintain their own decks, and most apps add accounts, sync, gamification or social features that add friction without improving retention.

### Target Users

A single learner practising English→Dutch vocabulary and phrases daily, who wants a fixed, well-sequenced curriculum rather than a tool for building their own.

### Existing Alternatives

General-purpose spaced-repetition tools (e.g. Anki) that require the learner to source or build their own deck and configure scheduling. Gamified language apps that optimise for engagement (streaks, badges, points) over retention.

### Value Proposition

A ready-made, leveled Dutch curriculum with spaced repetition that can be practised offline without an account. Progress stays on the learner's own computer.

### Solution

A local-first desktop app that offers a built-in curriculum and optional topic-based units created with Codex. It introduces new cards in small batches, tests each card in both directions, checks typed answers, and reschedules reviews with FSRS based on how well the learner actually recalls each card.

### Success Criteria

The learner can practise daily with no setup beyond installing the app, never loses progress, and the app surfaces the right cards at the right time without requiring the learner to manage the schedule themselves.

### Scope

In scope: daily practice sessions, a leveled built-in curriculum, experimental topic-based unit generation via Codex, spaced repetition scheduling, typed-answer checking, local data storage with export/import, and desktop packaging for macOS, Windows and Linux.

Out of scope: Daily Dutch accounts or billing, sync across devices, multi-user support, gamification (streaks, badges, points), reminders, and grammar lessons.

Only the B1 Dutch dataset exists so far. Other CEFR levels (A1, A2, B2, C1, C2) have curriculum guides in [curriculum/README.md](../curriculum/README.md) and get datasets later.

## Features

### Daily practice session

- Start practice by opening a unit on Home. Cards, scheduled reviews and extra practice are scoped to that unit.
- A session has no fixed length. Submitted answers are saved immediately. Leaving or quitting preserves the current unanswered prompt per unit, but not text typed without submitting.
- The app decides the mix: due reviews come between new words a few at a time, so a backlog never blocks new words and new words never starve reviews.
- When nothing is due and no new cards remain, the app offers **extra practice** on the cards due soonest. A success there doesn't change the schedule; a miss reschedules the card.

### Home catalog

- **Continue Learning** shows in-progress units. **Hide from this row** changes only that row; restore hidden units there at any time. Hiding doesn't change progress or reviews.
- **Recommended Next** lists units in active levels that have reviews due, sorted by each unit's oldest due review. If a unit already has an unanswered prompt, opening it preserves that prompt.
- **Browse by Theme** lets learners open any unit directly, even if it is not in an active level. Home also shows today's practice time against the daily goal.

### Create a Unit (experimental)

- From Home, choose **Create a Unit**, describe something you want to do in Dutch, and select A1–C2 (default B1). Generation accepts topics, not pasted excerpts. The form explains that the topic, level, and necessary lesson drafts are sent to OpenAI; settings, progress, history, and the database stay local.
- Generation requires internet access and the separately installed Codex CLI, signed in with ChatGPT via `codex login`. It uses the learner's existing Codex access and limits, without Daily Dutch billing, separate enrollment, or an API-key fallback. GPT-6.1 Terra at medium reasoning effort drafts and reviews the unit in separate turns. Built-in and saved practice still work offline without Codex.
- A saved unit appears in the catalog with a learning objective, vocabulary and bilingual examples for normal Learn, Recall and FSRS, and one independent speaking or writing task. That task reveals success criteria and one possible response; it is not graded or scheduled.
- Cancelling or failing the checks saves nothing; importing an identical unit does not duplicate it or reset progress. Generated lessons can still contain mistakes. Use **Report a mistake** in **Independent practice** to open the issue form; nothing is sent automatically.

### New-card batches, Learn and Recall

- Each unit introduces new cards in batches of up to 5. The batch stays active across restarts and days until its cards are verified (answered correctly in both directions); then the next batch starts automatically. A card answered wrong again holds the batch back until it is answered right.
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

- The built-in curriculum is read-only; generated units are added separately. See [curriculum/README.md](../curriculum/README.md) for the CEFR level structure.
- The Curriculum screen shows introduced and learned cards per unit.

### Settings

- **Active levels:** which CEFR levels to recommend on Home. Defaults to every level that has a dataset. It doesn't restrict direct selection.
- **Daily time goal:** target practice minutes per day, 30 by default, always on, adjustable in 5-minute steps from 5 to 600.
- **Theme:** light, dark, or follow the system.

### Data ownership, export and import

- All progress is stored locally in a per-user database file and saved after every review; no account and no network access is required.
- The learner can export generated units, progress, history, settings, and unit navigation to a JSON file, and import a JSON file to restore them, replacing current progress. This is the supported way to back up or move progress to another computer.

### Time tracking

- The app counts only active practice time (pausing after 30 seconds with no key press or click) against the daily goal, shown on Home and the practice screen. The daily goal only fills a progress bar; it doesn't gate practice.

## Business Rules

- A card is "learned" when both directions (EN→NL and NL→EN) have a scheduled interval of at least 21 days.
- The rating for every answer is derived from the answer check; the learner never self-rates.
- The new-card batch size is fixed at 5 and is not configurable by the learner.
- Only the exact translation stored in the dataset is accepted for sentence recall and sentence practice; this is a deliberate simplification since these steps don't affect scheduling.

## Non-functional Requirements

- Practice and backup work offline without an account. Only experimental generation requires the installed, ChatGPT-signed-in Codex CLI and access to OpenAI.
- Launch takes under 2 seconds.
- Home and the review screen work without a mouse and support light and dark themes.
- Runs on macOS, Windows and Linux.
- Progress, history and settings stay on the local machine unless explicitly exported. Create a Unit sends only the topic, level and necessary lesson drafts and review details.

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
- If generation cannot find Codex, install or update the CLI and make the executable available on your PATH. If sign-in fails, run `codex login` and choose ChatGPT rather than an API key.
- To start over, close the app and delete the data folder above; the next start creates a fresh database.

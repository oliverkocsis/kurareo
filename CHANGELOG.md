# Changelog

All notable user-facing changes to Daily Dutch are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-11-27

### Added
- Recalled each new word straight after learning it: first the word, then its example sentence, which you translate from English into Dutch. Sentences ignore case, punctuation, spacing, quote and dash styles, apostrophes and hyphens versus spaces, and allow small typos.
- Added English translations for all 499 B1 example sentences, shown next to the Dutch example.
- Resumed exactly where you left off after quitting, including recalls you hadn't finished.
- Flagged words you have forgotten 8 times and suggested a mnemonic or a sentence.

### Changed
- Replaced SM-2 with FSRS, which spaces reviews by how well you remember each word and aims for 90% recall. Existing progress carries over.
- Rated each answer automatically (correct, almost correct or wrong) instead of asking you to rate it.
- Replaced the daily new-card limit with a fixed batch of 5 new words. The same 5 stay, across restarts and days, until every word is verified, and then the next 5 start automatically.
- Let the app decide how many reviews come between new words.
- Made the daily time goal always on, adjustable in 5-minute steps.

### Removed
- Removed the Again, Hard, Good and Easy buttons.
- **Breaking:** Removed the settings for new cards per day, reviews per new card and typing strictness. Saved values are ignored. Typing strictness is now fixed at normal.
- Removed the option to turn off the daily goal.
- Removed the Reviewed, New and Due counters from the practice screen.

### Fixed
- Corrected the B1 meaning of "namelijk" to "you see / as it happens (gives the reason)" and gave it a clearer example sentence.
- Gave "zich zorgen maken over", "verklaren" and "scheiden" B1 example sentences that show the word as the card teaches it.

## [0.1.0] - 2026-11-27

First release.

### Added
- Daily practice with spaced repetition (SM-2). Each card is scheduled separately for EN→NL and NL→EN.
- Daily focus unit that rotates through the curriculum, with new cards mixed into reviews of earlier ones.
- Typed answers with typo tolerance, optional accents, a diff of what was missing or extra, and a choice of lenient, normal or strict checking.
- Rating with Again, Hard, Good or Easy, with the next interval shown on each button.
- Extra practice on the cards due soonest when the daily new-card limit is reached.
- Configurable daily new-card limit and daily time goal, both of which can be turned off. The timer counts active time only.
- Curriculum screen showing introduced and learned cards per unit.
- Settings for active levels, new-card mix, typing strictness and theme (light, dark or system).
- Export and import of progress, history and settings as JSON.
- B1 Dutch vocabulary dataset, with 13 units.
- Runs on macOS, Windows and Linux. Works offline, with all data stored locally and saved after every review.
- Packaging as a macOS app or a Windows/Linux folder with PyInstaller.

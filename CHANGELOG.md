# Changelog

All notable user-facing changes to Daily Dutch are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

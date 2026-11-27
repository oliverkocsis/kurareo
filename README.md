# Daily Dutch

A local-first desktop app for practising English→Dutch vocabulary and phrases every day with spaced repetition. No account and no network needed. Your progress stays on your computer.

Status: early development (0.1.0). Runs on macOS, Windows and Linux.

## What it does

- Teaches a fixed curriculum, one focus unit per day, with new cards mixed into reviews of earlier ones.
- Practises every card in both directions (EN→NL and NL→EN), scheduled separately with SM-2.
- Checks typed answers, tolerating typos and missing accents.
- Sessions have no fixed length. A daily time goal and a daily new-card limit are configurable targets.
- Works fully offline and starts fast. Everything is saved after each review.
- Designed for one learner. Sync, multi-user support, gamification (streaks, badges, points), reminders, grammar lessons and AI-generated cards are out of scope.

Only the B1 dataset exists so far. The other levels have guides in the [curriculum](curriculum/README.md) and get datasets later.

## Quick start

Requires Python 3.10 or newer.

```sh
cd app
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/daily-dutch
```

## Documentation

- [User guide](USER-GUIDE.md): how to practise, what the settings do, how your data is stored.
- [Developer guide](DEVELOPER-GUIDE.md): setup, code layout, tests, packaging, contributing and documentation rules.
- [Changelog](CHANGELOG.md): what changed in each release.
- [Curriculum](curriculum/README.md): the CEFR levels and the vocabulary the app teaches.

## License

See [LICENSE](LICENSE).

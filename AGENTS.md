# Project instructions

For foreign-language tutoring, conversation practice, learner feedback, or language lesson and assessment design, read and follow the [teacher skill](.agents/skills/teacher/SKILL.md). Use the same skill when the user asks for `$teacher`.

## Daily Dutch app

The desktop app lives in `app/`. Setup, design, data model, tests, code layout and packaging are in the [developer guide](DEVELOPER-GUIDE.md).

## Documentation

Follow the documentation policy in the [developer guide](DEVELOPER-GUIDE.md#documentation). In short:

- User-visible change: add one line under `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) (verb first, user's point of view, no refactor noise) and update [USER-GUIDE.md](USER-GUIDE.md).
- Architecture, data model, dataset format, build, packaging, tests or conventions: update [DEVELOPER-GUIDE.md](DEVELOPER-GUIDE.md).
- Install steps, scope or what the app is: update [README.md](README.md). Keep it under one screen.
- Update the docs in the same change as the code. Link to the single home of a fact instead of copying it.

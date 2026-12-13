# Netflix-style home screen

## Original Request

Development starts on main's vocabulary-only baseline; the separate Mid-B1 pilot is not included.

```md
## Netflix-style home screen

**Context**

Home currently directs learners to a single daily focus unit. Replace that entry point with a browsable catalog of learning units. Recommendations should help learners decide what to practise, not restrict what they can open.

**Requirements**

- Show learning units as selectable cards. Learners can open any unit directly from the catalog, whether or not it is recommended.
- **Continue Learning** is the first row. It shows in-progress units and lets learners resume where they left off. Each card offers **Hide from this row**. Hiding removes the unit from this row only: it remains available elsewhere in the catalog, with its progress and review schedule unchanged.
- **Recommended Next** is the second row. Include units with reviews due according to the existing spaced-repetition schedule. Sort by each unit's oldest due review, most overdue first. Hiding a unit from Continue Learning does not affect its eligibility here.
- **Browse by Theme** shows two or three themed rows below the personalized rows, for example **Everyday Life & Family**, **Work & Professional Dutch**, and **Sports, Media & Culture**. Every catalog unit is discoverable in the themed rows, and a unit may appear in both a themed row and a personalized row.

```

## Implementation Plan

Build a catalog with the existing curriculum and unit-scoped practice. Add personalized rows and durable resume, then walk through both new and returning learner scenarios in Qt.

## Validation

- Baseline on main (a8b4c13): 71 tests passed before edits.

## Development Updates

### Slice 1 — Browse and open real units

- Replaced the daily entry point with three themed shelves of real mainline vocabulary units. Direct practice scopes batch selection, reviews and extra practice to the chosen unit, without changing Settings or FSRS. The old daily queue remains callable for compatibility and baseline tests.
- Qt at 720×560: tabbed to a unit below the fold, opened it with Space, verified the first card belongs to it, and returned with Esc. 72 tests passed.
- The initial card with a separate “Open unit” action gave good affordance but wasted vertical space. After resizing, Qt lays out focus scrolling on the next event cycle; the test now waits for those events and verifies actual scroll movement. Next: compact cards, personalized shelves, and precise persisted resume.

### Slice 2 — Personalized rows and exact resume

- A unit gets its own batch and current prompt. A pending question, including an example or the one allowed word retry, survives leaving a unit and reopening the app. A submitted answer is committed as soon as its feedback appears. Unsubmitted text is not restored.
- Only Continue Learning consults the persisted hide flag. The row provides an explicit restore action; due reviews and themed cards remain discoverable. Recommended Next sorts by the oldest due directional review in each active-level unit. A direct selection can override the active-level preference without changing Settings.
- Compared Qt captures and walked through resume, due review and direct access at 720×560. Both treatments made resume and due counts readable. The taller visual prototype added 300 pixels of vertical scrolling and put themed cards below the fold. The compact treatment kept the first theme in reach and fit two personalized shelves above it. Crowded personalized shelves still push browsing down, so the final layout adds keyboard-accessible jumps to due reviews and browsing. It does not imitate Netflix branding or require horizontal scrolling.
- New learner: 13 real units available with empty personalized shelves. Returning learner: tested crowded shelves, a long title, keyboard opening and jumps, switching, hiding and review submission in Qt, at 720×560; inspected both light and dark screenshots.
- A read-only SQLite backup of the existing learner database contained 13 units. Upgrade, open the oldest-due unit, exit and restart on the backup kept all 1,376 directional schedule rows, 118 log entries and six daily-session rows byte-for-value identical. The saved prompt reopened on its exact card and direction. The real database was not changed.
- Version 3 progress exports carry batches and unit navigation. Opening older backups clears navigation they did not store rather than resuming a stale prompt. On an in-place upgrade, existing batch cards are respected within their original unit; if the old daily batch straddled units, each unit first finishes its portion.
- 77 tests passed; the working diff passed `git diff --check`.

## Technical Decisions

- Each catalog entry opens the same unit-scoped practice flow; an unresolved prompt is not replaced by a newly due one, even when opened from Recommended Next. Within the unit, normal FSRS ordering and the existing review/new-card mix continue.
- Store navigation separately from FSRS and review history. Update checkpoints atomically with introduction, recall completion and scheduled answers; the legacy scheduler math and vocabulary dataset stay unchanged.

## Release Preparation

- The owner accepted publishing the catalog independently and deferred AI generation to another development thread. Use 0.4.0 because the 0.3.0 tag is already reserved by the separate Mid-B1 pilot.
- All 77 tests passed on the candidate. `git diff --check` passed, and the curriculum matched main's vocabulary-only baseline.
- PyInstaller built the arm64 macOS app. Its strict signature check passed, the bundle and command-line versions matched 0.4.0, and a packaged offscreen launch loaded 688 active cards across 13 units in a temporary database. Windows and Linux packages were not built or tested.

## Release

- Date: 2026-12-13
- Version or release reference: [v0.4.0](https://github.com/oliverkocsis/kurareo/tree/v0.4.0)
- Verified on GitHub at commit `c85023b06516c1d5871ec6517f27e9bb34017e7e`.

# Daily content sessions: Understand and Improve

**Depends on:** [01_daily-content-pipeline.md](01_daily-content-pipeline.md) — not yet implemented. Develop that one first; this one consumes the dataset format and generated content it produces (or fixture data in that same format, if started early for parallel work).

## Original Request

From [BACKLOG.md](../../BACKLOG.md), epic "AI-generated daily content and guided sessions" (increment 2 of 2; depends on the dataset format and generated content produced by "Daily content generation pipeline and dataset format"):

> **Requirements covered by this change request:**
> - App-side, the generated daily content becomes the primary daily session, replacing today's fixed-curriculum flow as the default. Scope for this epic covers three of the four stages from the trialled prompt:
>   - **Remember:** retrieval practice over due vocabulary/expressions/exercises, reusing the existing FSRS scheduling engine rather than replacing it.
>   - **Understand:** present the generated reading passage, ask the generated comprehension questions and explicit exercises with typed answers, and surface the day's new vocabulary/expressions in context.
>   - **Improve:** surface recurring errors from the session, ask the learner to produce a corrected sentence, and review/add new vocabulary and expressions into the spaced-repetition deck — this is the mechanism by which the deck actually grows from reading rather than from a fixed list.
>   - New vocabulary and expressions encountered during Understand must feed into the same FSRS-scheduled deck used today, not a separate untracked list.
>   - Incremental, later increment within this epic: use a fast model to evaluate the learner's free-text answers (beyond today's exact-match/typo-tolerant checking), to support more open exercise types and the written conversation below.
>   - Incremental, later increment within this epic: a written, chat-based conversation stage (**Communicate**, text only, via Codex CLI or similar), distinct from and simpler than real-time spoken conversation.
> - Out of scope for this epic, tracked as a separate future epic that may reference this one:
>   - Real-time spoken voice conversation practice — needs its own design spike for real-time voice/agent infrastructure and a network connection during the session, which conflicts with today's offline-during-practice principle.
>   - The long-term web app direction (frontier models for daily content generation, cheaper open-source models for conversation/practice).
>   - Any live network call *during* an app practice session; all AI generation happens in the separate offline pipeline step beforehand.

## Implementation Plan

### Scope of this change request

CR 01 is implemented and released: `curriculum/daily/<date>/dataset.yaml` exists, `units` has `source_title`/`source_url`/`source_published_at`/`reading`, and `cards.type` already allows `vocab` alongside `word`/`phrase`. This change request is app-side only (`app/src/`, `app/tests/`): it does not touch `pipeline/` and does not change the dataset format except adding the new card `type` values the Understand/Improve prompts need (comprehension question, cloze — see below), which are additive to the existing schema.

Covers the three in-scope stages from the backlog item: **Remember** (existing FSRS review, unchanged), **Understand** (reading + comprehension/vocab exercises), **Improve** (error review + deck growth). Explicitly excludes (left to later increments within the same epic, per the backlog item): free-text answer evaluation via a fast model, and the **Communicate** chat stage. Real-time voice and the web app direction are a separate future epic.

### Session structure: a daily unit becomes three stages, not just a batch of cards

Today `PracticeSession` is a flat queue (new/recall/review/extra) scoped to the whole active curriculum, with one daily focus unit supplying new cards. A daily-content unit (`units.source_title IS NOT NULL`) needs a different shape: Remember first (today's due reviews, unchanged), then Understand (this unit's reading passage once, then its exercise cards in order, un-interleaved with other units' reviews), then Improve (errors from this Understand pass, surfaced as corrections, plus new vocabulary captured into the FSRS deck).

- `focus.current_focus` already picks one unit per day; extend it (or add a sibling in `focus.py`) so that when the day's focus unit is a daily-content unit, the session recognizes a **daily session** rather than falling back to the generic batch-of-5 flow. Non-daily-content units (the fixed B1 curriculum) keep today's behaviour unchanged — this only changes what happens when the focus unit has a `reading`.
- New `session.py` concept: `SessionStage` (`REMEMBER`, `UNDERSTAND`, `IMPROVE`), tracked per day in `daily_session` (new nullable column `stage`, defaulting to `NULL`/legacy flow for non-daily units). `PracticeSession.next_item` consults the stage: Remember serves exactly today's existing due/extra logic; once exhausted (or skipped, if nothing is due) it advances to Understand; once that unit's cards are exhausted it advances to Improve; once Improve's queue is empty the stage clears and ordinary review/extra practice resumes. This keeps `rate`/`answer`/`record_review` and the scheduler untouched — Remember is literally today's code path, just given a name.
- `Item` gains `ItemKind.READING` (shows the unit's `reading` text once, Enter to continue, not scored) and reuses `ItemKind.REVIEW`-like typed-answer items for comprehension/vocab cards introduced for the first time that day (they still go through `schedule()`/FSRS once introduced, exactly like a `word` card — no parallel scheduling path).

### New card types for Understand (`loader.py`, `db.py`)

Two more types are added now (not the full 5-7 candidates — only what Understand and Improve need to function end-to-end), each a small, additive change to `CARD_TYPES`/`cards.type` CHECK and `parse_dataset`, following the exact pattern CR 01 used for `vocab`:

- `comprehension`: a question about the reading passage with a typed free-text expected answer (`english` holds the question, `dutch` holds the expected answer — reusing the existing english/dutch columns rather than adding new ones, consistent with how `vocab` reused `word`'s shape). Scored with today's `check_answer` (exact/typo-tolerant); the free-text-evaluation increment (explicitly deferred) later swaps this for a model-graded check without changing the dataset format.
- `cloze`: a sentence from the reading with one blank (`dutch` holds the full sentence with `___`; `english` holds the word that fills it, consistent with other types using `english` as "the answer prompt / supporting text" and `dutch` as "the Dutch-side content"). Checked like a word answer.

Both are scheduled and reviewed through FSRS exactly like `word`/`vocab` today — no new scheduling logic. `DEVELOPMENT.md`'s dataset format table and `pipeline/lib/generate.md`/`verify.md` prompts need `comprehension` and `cloze` documented as valid types so the pipeline (CR 01) can start producing them; the existing `vocab`-only output remains valid (no backfill required for already-generated daily datasets, since new types are additive and skip gracefully if absent from a given day's content).

### Remember (unchanged behaviour, new entry point)

No functional change: reuses `session.py`'s existing due-review queue and FSRS scheduling as-is. The only change is sequencing — Remember runs to completion (or is skipped if nothing is due) before Understand starts, instead of being interleaved with new-card introduction the way the generic flow interleaves reviews and new words.

### Understand

- Show `reading` once (`ItemKind.READING`), then the unit's `comprehension`/`cloze`/`vocab` cards in dataset order as typed-answer items, introduced via the existing `introduce_card`/FSRS path (first exposure schedules the learning step exactly like today's new-card flow) rather than a second, parallel "seen but not scheduled" mechanism.
- New vocabulary/expressions surfaced in the reading (the `vocab` cards) must land in the same FSRS deck used by Remember — this already happens today since `vocab` cards go through the normal `cards`/`review_state` tables; no separate storage.

### Improve

- Collects the session's own wrong/almost answers from the Understand stage (available in-memory from `PracticeSession`'s own answer history for the stages just run — no new table needed to detect "recurring" within a single Understand pass; cross-session recurring-error tracking, if wanted later, is additive), then asks the learner to retype a corrected version of each missed item; checked against the dataset's expected answer the same way as Understand, not scored into FSRS a second time (it's a review/correction of the same card, not a new graded attempt — avoids double-counting one mistake as two review events).
- "review/add new vocabulary and expressions into the spaced-repetition deck" — for v1 this is satisfied by Understand's `vocab` cards already being introduced into FSRS during that stage; Improve's job is surfacing and correcting errors, not a separate add-to-deck UI. If the user wants an explicit "add this new word I noticed" affordance beyond the generated `vocab` cards, that's a follow-up within this epic, not v1.

### UI (`app/src/ui/`)

- `review.py`'s `Phase` state machine gains a `READING` phase (full-text display, Enter to continue, no input field) and reuses `ASK`/`FEEDBACK` for comprehension/cloze/correction items — these already render as typed-answer + diff feedback, so no new phase for them.
- `home.py`: when today's focus unit is a daily-content unit, show its source title/date (already stored on `units`) so the learner knows which article today's session is about, alongside the existing due-count/new-cards/minutes summary.
- No new screens; the daily session runs inside the existing `ReviewScreen`, just with a different `next_item` sequence under the hood.

### What is explicitly deferred

- Fast-model grading of free-text answers (comprehension, corrections) — v1 uses `check_answer`'s existing exact/typo-tolerant matching, consistent with every other card type today.
- The **Communicate** chat-based conversation stage.
- The remaining candidate exercise types beyond `comprehension`/`cloze` (the backlog's 5-7 candidates) — added incrementally, following CR 01's established pattern (one `CARD_TYPES` addition + dataset doc update at a time).
- Any explicit "add a new word I noticed" UI beyond the generated `vocab` cards.

### Testing

- `app/tests/test_session.py`: new cases for stage sequencing (Remember → Understand → Improve → ordinary flow) on a daily-content unit, a `comprehension`/`cloze` card scheduled through FSRS like any other card, and Improve surfacing exactly the stage's missed items without double-scheduling them.
- `app/tests/test_loader.py`: `comprehension` and `cloze` round-trip like `vocab` today; a dataset using them without `reading` still loads (types are independent of the unit-level `source`/`reading` fields).
- Fixture data: since CR 01 is implemented, use its real `curriculum/daily/<date>/dataset.yaml` output (or a small hand-written fixture in the same shape) rather than a stub.
- Run `.venv/bin/pytest` from `app/` after loader/db/session changes.

## Development Updates

_To be filled in as development proceeds._

## Technical Decisions

_To be filled in as decisions are made._

## Validation

_To be filled in once checks are run._

## Release

_To be filled in at release time._

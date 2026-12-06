# Mid-B1 Increment 1 — First end-to-end lesson slice

Opened 2026-12-05. Development authorized for Increment 1.

## Original Request

## 1. Goal and boundaries

Daily Dutch currently teaches vocabulary and phrases through typed bilingual recall and FSRS. Extend it into a daily contextual language-learning application that helps an adult with a strong A2 or emerging B1 foundation understand and communicate in Dutch independently.

The new guided lesson should take approximately 15 minutes, require no preparation, and use the same five-phase structure every day. Competencies define the objectives; Dutch texts and dialogues provide the context; exercises develop the capabilities; spaced repetition supports retention; independent production provides evidence of application.

The pilot is a coherent sample of Mid-B1, not a complete B1 course or a certification instrument. Mid-B1 is our internal difficulty band within CEFR B1, not an official separate CEFR level. The learner is the initial pilot participant; do not infer general effectiveness from a single learner.

### Baseline from the existing repository documentation

- Python 3.10+, PySide6, SQLite (`sqlite3`), pytest and PyInstaller; single-user, local-first desktop application.
- `app/src/loader.py` imports `curriculum/*/*/dataset.yaml`, detects file changes using hashes, derives card IDs from level, unit title, Dutch and English text, and retires rather than deletes removed cards.
- `scheduler.py` implements FSRS-5 with two independent directions per card. Correct/almost/wrong map to Good/Hard/Again; a card is currently learned when both intervals reach 21 days.
- `session.py` implements fixed five-card batches, Learn and Recall, review interleaving and resumption. `focus.py` rotates the daily unit. `checker.py` implements typed-answer and single-reference sentence checking.
- `daily_session.seconds_active` records practice time. Existing goal defaults to 30 minutes and does not limit practice. Existing inactivity detection pauses after 30 seconds without input.
- `transfer.py` currently exports v2 JSON and reads v1 exports. Existing progress, settings, review history and batch state must not be lost.
- The supplied B1 dataset contains 13 units, 688 cards (478 word-type entries and 210 phrase-type entries), 499 example sentences, and 330 entries with a forms field. Multiword expressions are sometimes classified as words. These are counts of entries, not necessarily distinct lexemes or word senses.

Sources: supplied `PRODUCT.md`, `DEVELOPMENT.md`, `level.md`, `vocabulary.md`, and `dataset.yaml`. The implementation itself was not supplied; verify the documented behavior against the code before changing it.

### Product decisions for this pilot

1. Retain the existing vocabulary practice as a separate practice mode. Add a guided daily lesson mode, rather than rewriting the existing FSRS and flashcard application. Both modes share existing vocabulary review history.
2. Default the new guided lesson to a 15-minute budget. Preserve existing explicit time-goal preferences; do not silently reset them. A fresh install can default to 15 minutes. The lesson does not require the user to finish a review backlog before encountering new content or producing Dutch.
3. Keep the existing B1 `dataset.yaml` as the lexical source. Add an authored lesson layer with explicit IDs, competency references, grammar objectives, exercises, feedback and audio assets. Do not duplicate card state or regenerate legacy IDs.
4. Content, answers, assessment prompts, deterministic session assembly, review scheduling and feedback rules are prepared ahead of time. AI-assisted authoring is a development activity, not runtime generation.
5. Keep the entire core lesson usable offline. Bundle generated audio. Optional open-response evaluation may send text to a configured external OpenAI or Anthropic model only after explicit opt-in; disabled by default. This is a proposed change to the original no-network/no-data-egress requirements and requires owner approval. If rejected, retain offline recording, typed responses, model answers and self-comparison without automated open-answer evaluation.
6. Use Dutch as the default instructional language in the new mode, with optional English glosses and hints. Do not require English-to-Dutch translation as the primary exercise in every lesson.
7. Introduce speaking and listening without promising human-quality conversation, pronunciation scoring, or CEFR certification. A scripted exchange is a rehearsal for conversation; a transcription is not a pronunciation assessment.
8. Treat the four increments as the entire project plan. Tasks within an increment are work items, not additional increments. Do not add a fifth increment unless the owner explicitly changes scope.

### Out of scope

Full A1–C2 datasets; an exhaustive B1 word list; redesign of the legacy vocabulary mode; a rewrite of FSRS; user-created decks; gamification; accounts, sync, backend service, analytics service or subscription management; live conversational AI; automatic curriculum generation; personalized daily news ingestion; formal CEFR certification; automated pronunciation grading; mandatory cloud TTS or STT; mobile or web clients.

### Increment 1 — First end-to-end lesson slice (3 lessons)

**Outcome:** A learner can open the existing app, start a guided lesson, read coherent Dutch input, answer a small set of exercises, produce a typed response, compare it with a model answer, and resume after stopping. Existing vocabulary practice and progress remain intact. Three teacher-reviewed lessons are available. No network is needed.

#### I1-01 — Audit the repository and establish the implementation baseline

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 1–2 h. **Dependencies:** none.

- Inspect `AGENTS.md`, the actual app modules, UI flows, test suite, curriculum layout, importer, SQLite migrations, export/import, packaging and teacher skill. Check for work already completed since the supplied documentation.
- Run the existing test suite before making changes; record failures separately from new regressions. Create a synthetic legacy DB/export fixture with introduced, learned, retired and in-progress batch cards.
- Trace identity derivation, review scheduling, saved sessions and the meaning of existing state flags. Propose a small change map identifying which components can be reused.
- Confirm the new guided-mode scope, the 15-minute default, 30-lesson target and the optional cloud-evaluation decision with the owner. Establish how the existing change-request and release process applies.

**Acceptance:** The agent produces a repository-grounded implementation plan and a reproducible baseline; discrepancies with the documentation and blockers are recorded. Baseline tests and a recoverable legacy data fixture exist. No production behavior changes in this task.

#### I1-02 — Add the versioned lesson content model and persistence

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I1-01.

- Define a minimal schema for the five content entities in Section 4, explicit stable IDs, versions, lesson order, references, and approval state. Provide a schema validator and a command or test entry point for validating authoring files outside the app.
- Extend the importer to discover the additional lesson file independently from the existing `dataset.yaml`. Reuse canonical legacy IDs; reject unresolved references, duplicate IDs, invalid question/answer structures, unsupported exercise types and broken asset paths. Do not silently import malformed records.
- Add SQLite storage for guided lesson/session/attempt state and any necessary content records. Apply transactional, repeatable migrations; keep existing tables and review IDs unchanged. Persist selected lesson version and exercise identifiers.
- Extend versioned JSON export/import for new local state. Preserve v1/v2 import support, existing settings and review history. Test retirement, content updates, schema changes, and a failed import that leaves the original database intact.

**Acceptance:** A valid fixture loads idempotently; an invalid fixture fails with specific locations; existing vocabulary IDs and FSRS state remain identical after migration; old exports restore; new exports round-trip both practice modes; a stopped guided session references the correct version. The actual schema and migration policy are documented in `DEVELOPMENT.md`.

#### I1-03 — Implement the minimal guided session and UI flow

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 4–6 h. **Dependencies:** I1-02.

- Add a guided lesson entry on Home, separate from the existing vocabulary practice entry. Show the next lesson, its objective, phase progress and daily time. Extend the Curriculum screen minimally with lesson completion status.
- Implement the five phases as a deterministic state machine in non-UI code. Use existing due-card recall where available, a central reading text, keyed comprehension, simple cloze and a typed Apply response. Present pre-authored feedback and a model response after submission; no automated grading for free text yet.
- Save each submitted answer and phase transition immediately. Resume the next unanswered activity after an app restart or date change; do not skip lessons on missed days. Preserve an unfinished response when feasible and never duplicate attempts on a repeated submit.
- Introduce the 15-minute guided-session target. Initially display the target and use a simple bounded number of activities; detailed time budgeting and playback accounting are handled in I2-04. Keep existing goal preferences and the legacy review mode behavior.
- Provide clear empty states: no due reviews, no approved lessons, end of pilot, and missing content. Do not force a learner into a content-authoring workflow.

**Acceptance:** A fixture lesson is usable end to end using only the keyboard, with reading, recall, comprehension, practice, free response and feedback; no network calls; stopping/restarting at any phase preserves the state; attempts are not duplicated; legacy practice still resumes its own batch. Domain state-transition tests cover both modes.

#### I1-04 — Author the first three Mid-B1 lessons and establish the authoring template

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 2–3 h. **Dependencies:** I1-02 schema contract; may run alongside I1-03.

- Apply the repository's teacher skill and the authoring rules in Section 5. Produce lesson IDs `midb1.001`–`003` and a reusable authoring template with an example of every supported field.
- Select existing lexical items by relevance and link them to their original cards. Reuse common A1/A2 language in B1 constructions. Record the grammar targets, primary competencies, model answers, accepted variants and planned review variants.
- Write complete Dutch source material for each lesson, including a realistic dialogue and a monologue; initially use the transcripts in the reading-based vertical slice. Author listening questions and mark planned listening-first modality so I2 can activate it without rewriting content.
- Run the schema/content validator and a second-model linguistic review of the three drafts. Prepare the teacher packet. Keep the lessons marked draft until the required approval.

**Acceptance:** Three complete, structurally valid drafts plus an authoring template exist; each has the required input, exercises, production task, model answer and rubric; every legacy reference resolves; each can be completed in the minimal app flow. The packet clearly identifies intended but not-yet-active audio.

#### I1-05 — Dutch teacher verification of the first batch

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for preparing a review packet, never for sign-off). **Effort:** 1–2 h teacher. **Dependencies:** I1-04.

- Review all three lessons using Section 5's review protocol. Check actual learner difficulty, naturalness, answer keys, grammar explanations, target selection, timings and the template itself.
- Review the intended progression and flag structural problems before another batch is authored. Provide explicit revisions and approval status for each lesson. Audio review remains pending until I2.

**Acceptance:** A completed review record exists for all three lessons. Any template-level change is documented before scaling content production. A teacher request for changes is not treated as approval.

#### I1-06 — Apply teacher feedback and approve the initial lesson set

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 1–2 h. **Dependencies:** I1-05.

- Resolve teacher issues in the source files, including grammar rules, distractors, answer alternatives, model responses and template adjustments. Maintain stable IDs and increment affected content versions.
- Return the revised material to the teacher for targeted confirmation within the review budget; log dispositions and approvals. If an issue exposes a faulty checker or schema, create a focused engineering fix within the current increment rather than writing unnatural Dutch to satisfy the implementation.
- Run content validation again and mark approved text-based versions eligible for the initial development build. Do not mark ungenerated audio approved.

**Acceptance:** All three text-based lesson versions are approved; zero unresolved blocker/major linguistic or pedagogical issues; revised answer keys pass automated checks. The teacher-approved authoring template is ready for subsequent batches.

#### I1-07 — Verify the vertical slice and document the increment

**Owner:** QA/engineering agent. **Model:** M / medium. **Effort:** 1–2 h. **Dependencies:** I1-03, I1-06.

- Run full pytest, smoke-test the app in both modes, test a copied legacy database and a clean install, stop/resume at each guided phase, and export/import.
- Manually complete the three approved lessons using a development copy of the app. Record missing exercise support, confusing instructions and deviations from the target duration.
- Update the active change request, `DEVELOPMENT.md` and the relevant product documentation according to the repository policy. Note that listening and automatic open-answer assessment are not implemented yet.

**Increment gate:** All I1 acceptance criteria pass; the three text-based lessons are approved and usable offline; legacy progress is preserved. Owner authorizes proceeding to I2. No need to publish a public release.

## Implementation Plan

1. Capture the 0.2.0 baseline and generate a reproducible legacy database and backup in tests.
2. Add versioned lesson validation and persistence. Reuse canonical card IDs, due-card selection, answer checking, FSRS, and daily counters.
3. Add a separate Qt guided session with bounded recall, typed exercises, offline model comparison, and resumable progress.
4. Author and preflight draft lessons 001–003 and prepare the NT2 teacher packet. Preview drafts through an explicit development flag.
5. Verify the migration, backup compatibility, and both app flows. Submit drafts for human review when a reviewer is available.

## Development Updates

- I1-01: The baseline suite ran on macOS and all 71 tests passed. The checked-out 0.2.0 app uses SQLite schema 3 and JSON format 2. The database persists the vocabulary batch, but the v2 exporter omits it. The PyInstaller spec already bundles the curriculum tree.
- The 15-minute guided target applies independently of the stored vocabulary goal. The 30-lesson sequence provides planning context for the three lessons in scope. Optional cloud evaluation remains an owner decision for a later increment.
- I1-02: Added the authored lesson schema, schema-4 storage and v3 transfer. The schema-3 fixture preserves a learned card, introduced cards, retired data, an in-progress batch, review logs, recorded time and explicit settings.
- I1-03: Added Home and Curriculum lesson status and the five-phase offline flow. The learner can pause and return after a date change or restart. Comprehension keeps the source available. Apply shows the model after writing and Curriculum records a skipped writing task.
- I1-04: Authored `midb1.001`–`003`, the reusable [YAML template](../../../curriculum/dutch/b1/lesson.template.yaml), and the [NT2 teacher packet](../../mid-b1-increment-1-teacher-packet.md). The lesson sequence practises rescheduling, a formal request for help, and explaining a preference.
- Independent AI preflight of v1 flagged an oversimplified grammar explanation (`grammar.omdat_dat`), word-order practice that supplied the target order (`midb1.001.practice.hope`, `midb1.003.practice.main_clause`), one underconstrained planned recall variant (`grammar.indirect_of`), and smaller translation, spelling and rubric issues. The v2 drafts incorporate the fixes and pass automated validation. Human judgment of difficulty, naturalness and timings remains pending.
- 2026-12-06, independent AI preflight of v2 and owner-authorized revisions for v3. In 001, clarified the rescheduling feedback. In 002, replaced the underconstrained verb blank with an ordering task keyed to `nog lekt`, narrowed the indirect-question rule to its example, and clarified the callback, translation, and access scenario. In 003, taught finite-verb placement in both clauses, practised it in a full sentence, and aligned the contrast prompt and English support. All three now have anchors for complete, partial, and comprehensible writing. Planned ordering variants and the template use shuffled chunks and identify their prompts and keys in author notes. The template is v2. Stable lesson and exercise IDs were retained and the teacher packet was regenerated.
- The pre-approval build exposed the three v3 text drafts through development preview. Audio review and observed learner timing remain follow-up work. The timing trial should cover 002 with replay and the four-minute Apply task in 003.
- On 2026-12-06 the owner reported that the Dutch/NT2 teacher approved all three v3 text lessons as written and authorized release. The lesson statuses changed to `approved`, with the same v3 payloads and IDs. No revisions or minor notes were reported for these lesson versions.

| Lesson | Version | Teacher decision reported by the owner |
| --- | ---: | --- |
| `midb1.001` | 3 | Approved as written |
| `midb1.002` | 3 | Approved as written |
| `midb1.003` | 3 | Approved as written |

Approximate elapsed agent work on this development pass, with implementation and verification overlapping.

| Task | Elapsed work | Status |
| --- | ---: | --- |
| I1-01 | 2 min | Baseline run and change map. The reproducible fixture was verified with migration tests. |
| I1-02 | 6 min | Schema, persistence, migration and transfer verified locally. |
| I1-03 | 5 min | Guided and vocabulary entry points verified with Qt keyboard events. |
| I1-04 | 5 min | Drafts, template, packet and second-model preflight. |
| I1-05 | External | Owner confirmed approval of all three v3 text lessons. |
| I1-06 | Release preparation | Promoted all three reviewed text versions as written. |
| I1-07 | 7 min plus release QA | Initial checks used drafts. Final checks used the three approved lessons in standard mode. |

## Technical Decisions

- A separate schema and state machine preserve the vocabulary batch. The recall phase selects at most two distinct due cards, using existing FSRS state. A stale recall answer stays local to the lesson when the original review has already changed. A single transaction saves each guided answer and any shared FSRS review.
- Stop and restart use the persisted lesson fingerprint, recall plan, step, and draft. Current lesson files determine eligibility and require a version bump for changes to payloads and references. Historical versions registered locally can resume while their lesson remains available. A missing version on a restored machine requires the corresponding trusted curriculum.
- V3 backups add the vocabulary batch, retired references and guided state, including responses and drafts. Import still supports v1 and v2. Those formats lack guided and batch records. Keep an existing v1/v2 backup or a copy of the pre-migration database for rollback to an older app.
- The source and interface run locally. This slice uses text and authored model comparison. Playback, recording, and automated evaluation are deferred.

## Validation

- Baseline macOS run, `cd app && .venv/bin/pytest`: 71 passed before changes.
- Full macOS suite after implementation, `cd app && .venv/bin/pytest`: 84 passed.
- Verified the three drafts and the template via `python -m src.lesson_content`. The output from `python -m src.lesson_review` matches the committed teacher packet.
- Retested the v3 drafts and v2 template in memory. All 15 intended answers passed the checker, the incorrect word orders in the revised 002 and 003 exercises were rejected, and the regenerated packet matched the canonical content. The first pytest run surfaced an audio-validator fixture pinned to lesson v2. It now takes the version from the fixture, and the full macOS suite passed with 84 tests, including the offscreen Qt lesson walkthrough.
- Engineering QA used a copied synthetic 0.2.0 database and clean installs. It covered no approved lessons, retirement and changed revisions, version pinning, repeated submission, cross-mode duplicate review protection, v1/v2 restoration, a v3 round trip, and rollback on damaged input.
- The offscreen Qt test navigates both modes by keyboard, pauses and resumes every guided phase, restarts with a saved draft, completes all three draft lessons, and verifies a resumed vocabulary batch and Curriculum status. A visual review at 720 × 560 covered Home and a comprehension screen in light and dark themes. macOS only.
- An offscreen fresh source launch reached the first event-loop turn in 0.93 seconds on this Mac. The local PyInstaller macOS build succeeded and registered all three draft lessons from its bundled curriculum on a clean database. Windows and Linux remain unverified.
- Release candidate on macOS, `QT_QPA_PLATFORM=offscreen .venv/bin/pytest`: 84 passed. The domain and Qt workflows completed all three approved lessons with no preview flag. Draft approval gating, legacy migration and v1–v3 transfer remained covered. Curriculum validation and the regenerated review packet matched the three v3 approvals.
- Built and verified the Apple Silicon macOS bundle via PyInstaller. The app CLI and bundle metadata report 0.3.0, and the ad hoc signature passes `codesign --verify --deep --strict`. The package loaded the bundled curriculum with 688 active cards and all three approved lessons on a clean database. The packaged app also migrated a synthetic schema-3 database to schema 4 and preserved its review state, history, practice time, active batch and settings. The smoke check initially queried the unused SQLite `user_version` field. It passed when corrected to read the app's `meta.schema_version` value.
- The foreground launch initially failed in the shell sandbox and succeeded through Launch Services in the desktop session. Completed all three text lessons in the packaged UI on a temporary database, verified all 15 closed answers, submitted writing responses and checked model feedback. Paused and resumed a writing draft, practised vocabulary and verified all three completion statuses in Curriculum. The run did not measure learner pacing. Windows and Linux remain unverified for this release.

## Release

[Unreleased]

- The owner requested release on 2026-12-05. Release is pending NT2 approval of the three text lessons, final QA on the approved versions, and explicit owner acceptance.
- On 2026-12-06 the owner confirmed completion of human review, relayed the teacher's approval for all three v3 lessons and authorized the Increment 1 release. The candidate is 0.3.0.

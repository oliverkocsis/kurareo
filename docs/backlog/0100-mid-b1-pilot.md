# Mid-B1 pilot

The [shared pilot requirements](../mid-b1-pilot.md) apply to all four increments. Increment 1 remains on the [release/0.3.0 branch](https://github.com/oliverkocsis/kurareo/tree/release/0.3.0), separate from the vocabulary-only baseline on main. Its listing here does not authorize reintroducing it on main.

Execute the four increments in order. Within each increment, parallelize only independent tasks after shared contracts are agreed. Task identifiers are stable. Effort includes implementation or authoring, relevant tests and documentation; the human review estimates are not agent work. The suggested module names and file locations are starting points, not demands to refactor healthy code.

## Increment 1 — First end-to-end lesson slice (3 lessons)

**Context**

A learner can open the existing app, start a guided lesson, read coherent Dutch input, answer a small set of exercises, produce a typed response, compare it with a model answer, and resume after stopping. Existing vocabulary practice and progress remain intact. Three teacher-reviewed lessons are available. No network is needed. See the [shared pilot requirements](../mid-b1-pilot.md).

**Requirements**

### I1-01 — Audit the repository and establish the implementation baseline

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 1–2 h. **Dependencies:** none.

- Inspect `AGENTS.md`, the actual app modules, UI flows, test suite, curriculum layout, importer, SQLite migrations, export/import, packaging and teacher skill. Check for work already completed since the supplied documentation.
- Run the existing test suite before making changes; record failures separately from new regressions. Create a synthetic legacy DB/export fixture with introduced, learned, retired and in-progress batch cards.
- Trace identity derivation, review scheduling, saved sessions and the meaning of existing state flags. Propose a small change map identifying which components can be reused.
- Confirm the new guided-mode scope, the 15-minute default, 30-lesson target and the optional cloud-evaluation decision with the owner. Establish how the existing change-request and release process applies.

**Acceptance:** The agent produces a repository-grounded implementation plan and a reproducible baseline; discrepancies with the documentation and blockers are recorded. Baseline tests and a recoverable legacy data fixture exist. No production behavior changes in this task.

### I1-02 — Add the versioned lesson content model and persistence

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I1-01.

- Define a minimal schema for the five content entities in Section 4, explicit stable IDs, versions, lesson order, references, and approval state. Provide a schema validator and a command or test entry point for validating authoring files outside the app.
- Extend the importer to discover the additional lesson file independently from the existing `dataset.yaml`. Reuse canonical legacy IDs; reject unresolved references, duplicate IDs, invalid question/answer structures, unsupported exercise types and broken asset paths. Do not silently import malformed records.
- Add SQLite storage for guided lesson/session/attempt state and any necessary content records. Apply transactional, repeatable migrations; keep existing tables and review IDs unchanged. Persist selected lesson version and exercise identifiers.
- Extend versioned JSON export/import for new local state. Preserve v1/v2 import support, existing settings and review history. Test retirement, content updates, schema changes, and a failed import that leaves the original database intact.

**Acceptance:** A valid fixture loads idempotently; an invalid fixture fails with specific locations; existing vocabulary IDs and FSRS state remain identical after migration; old exports restore; new exports round-trip both practice modes; a stopped guided session references the correct version. The actual schema and migration policy are documented in `DEVELOPMENT.md`.

### I1-03 — Implement the minimal guided session and UI flow

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 4–6 h. **Dependencies:** I1-02.

- Add a guided lesson entry on Home, separate from the existing vocabulary practice entry. Show the next lesson, its objective, phase progress and daily time. Extend the Curriculum screen minimally with lesson completion status.
- Implement the five phases as a deterministic state machine in non-UI code. Use existing due-card recall where available, a central reading text, keyed comprehension, simple cloze and a typed Apply response. Present pre-authored feedback and a model response after submission; no automated grading for free text yet.
- Save each submitted answer and phase transition immediately. Resume the next unanswered activity after an app restart or date change; do not skip lessons on missed days. Preserve an unfinished response when feasible and never duplicate attempts on a repeated submit.
- Introduce the 15-minute guided-session target. Initially display the target and use a simple bounded number of activities; detailed time budgeting and playback accounting are handled in I2-04. Keep existing goal preferences and the legacy review mode behavior.
- Provide clear empty states: no due reviews, no approved lessons, end of pilot, and missing content. Do not force a learner into a content-authoring workflow.

**Acceptance:** A fixture lesson is usable end to end using only the keyboard, with reading, recall, comprehension, practice, free response and feedback; no network calls; stopping/restarting at any phase preserves the state; attempts are not duplicated; legacy practice still resumes its own batch. Domain state-transition tests cover both modes.

### I1-04 — Author the first three Mid-B1 lessons and establish the authoring template

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 2–3 h. **Dependencies:** I1-02 schema contract; may run alongside I1-03.

- Apply the repository's teacher skill and the authoring rules in Section 5. Produce lesson IDs `midb1.001`–`003` and a reusable authoring template with an example of every supported field.
- Select existing lexical items by relevance and link them to their original cards. Reuse common A1/A2 language in B1 constructions. Record the grammar targets, primary competencies, model answers, accepted variants and planned review variants.
- Write complete Dutch source material for each lesson, including a realistic dialogue and a monologue; initially use the transcripts in the reading-based vertical slice. Author listening questions and mark planned listening-first modality so I2 can activate it without rewriting content.
- Run the schema/content validator and a second-model linguistic review of the three drafts. Prepare the teacher packet. Keep the lessons marked draft until the required approval.

**Acceptance:** Three complete, structurally valid drafts plus an authoring template exist; each has the required input, exercises, production task, model answer and rubric; every legacy reference resolves; each can be completed in the minimal app flow. The packet clearly identifies intended but not-yet-active audio.

### I1-05 — Dutch teacher verification of the first batch

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for preparing a review packet, never for sign-off). **Effort:** 1–2 h teacher. **Dependencies:** I1-04.

- Review all three lessons using Section 5's review protocol. Check actual learner difficulty, naturalness, answer keys, grammar explanations, target selection, timings and the template itself.
- Review the intended progression and flag structural problems before another batch is authored. Provide explicit revisions and approval status for each lesson. Audio review remains pending until I2.

**Acceptance:** A completed review record exists for all three lessons. Any template-level change is documented before scaling content production. A teacher request for changes is not treated as approval.

### I1-06 — Apply teacher feedback and approve the initial lesson set

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 1–2 h. **Dependencies:** I1-05.

- Resolve teacher issues in the source files, including grammar rules, distractors, answer alternatives, model responses and template adjustments. Maintain stable IDs and increment affected content versions.
- Return the revised material to the teacher for targeted confirmation within the review budget; log dispositions and approvals. If an issue exposes a faulty checker or schema, create a focused engineering fix within the current increment rather than writing unnatural Dutch to satisfy the implementation.
- Run content validation again and mark approved text-based versions eligible for the initial development build. Do not mark ungenerated audio approved.

**Acceptance:** All three text-based lesson versions are approved; zero unresolved blocker/major linguistic or pedagogical issues; revised answer keys pass automated checks. The teacher-approved authoring template is ready for subsequent batches.

### I1-07 — Verify the vertical slice and document the increment

**Owner:** QA/engineering agent. **Model:** M / medium. **Effort:** 1–2 h. **Dependencies:** I1-03, I1-06.

- Run full pytest, smoke-test the app in both modes, test a copied legacy database and a clean install, stop/resume at each guided phase, and export/import.
- Manually complete the three approved lessons using a development copy of the app. Record missing exercise support, confusing instructions and deviations from the target duration.
- Update the active change request, `DEVELOPMENT.md` and the relevant product documentation according to the repository policy. Note that listening and automatic open-answer assessment are not implemented yet.

**Increment gate:** All I1 acceptance criteria pass; the three text-based lessons are approved and usable offline; legacy progress is preserved. Owner authorizes proceeding to I2. No need to publish a public release.

## Increment 2 — Complete offline learning loop (10 cumulative lessons)

**Context**

A learner can complete a repeatable, approximately 15-minute session incorporating audio, contextual exercises, grammar recall, and independent written or rehearsed spoken output. Ten cumulative lessons are reviewed and approved, with audio and review variants. The full core experience works offline. See the [shared pilot requirements](../mid-b1-pilot.md).

**Requirements**

### I2-01 — Complete deterministic exercise engines and answer handling

**Owner:** Engineering agent. **Model:** M / high. **Effort:** 3–5 h. **Dependencies:** I1 gate.

- Finish the six exercise engines described in Section 4. Add reusable presentation options for short answers, multiple choice, audio prompts, ordering chunks, transformations and optional hints. Keep instructions and feedback authored, not generated at runtime.
- Use explicit accepted alternatives. Define normalization per exercise: case, punctuation, accents, articles, spacing and typos must be appropriate to the tested feature. Preserve strictness when the feature itself is the article, word order, verb ending or spelling distinction.
- Display acceptable alternatives and a short explanation after a miss. For open transformations not covered by keys, label the response as not automatically verified and offer model comparison rather than presenting a potentially valid answer as conclusively wrong.
- Add fixtures for ambiguous blanks, separable verbs, word order variants, prepositions, misspellings, multiple valid answers, and invalid distractor/key configuration.

**Acceptance:** Each supported exercise runs locally with tests; known valid variants are accepted; targeted grammar errors are not hidden by fuzzy matching; no open/ambiguous response automatically changes a review schedule. The old checker and legacy rating behavior remain unchanged.

### I2-02 — Integrate contextual review with the existing FSRS engine

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I1-02, I2-01.

- Implement a bounded due queue for the Recall phase. Reuse existing review state and logs for legacy vocabulary/phrases in either mode, retaining direction and existing Good/Hard/Again mapping where a genuine unaided card recall occurred.
- For newly encountered lexical items, record exposure without automatically awarding successful recall. Introduce the actual due test using existing scheduler logic or a minimal adapter consistent with the FSRS learning steps. Do not reuse the five-card batch gate to block lesson progress.
- Add independent review records for explicitly reviewable grammar constructions/new expressions, reusing FSRS pure functions where appropriate. Select among authored variants deterministically and avoid immediate repetition of the same item. Store guided practice and free-response evidence independently.
- Prioritize overdue and weak items, but bound review volume so that new input and Apply are protected. Handle empty queues, backlog growth, retired cards, repeated errors and an item reviewed recently in the other mode. Keep the existing 21-day learned rule specific to legacy card mastery.
- Implement the small error-tag-to-authored-review-variant mapping. If no suitable variant exists, record a curriculum gap without fabricating a new exercise.

**Acceptance:** Reviewing the same legacy card in guided mode changes the existing state exactly once; a subsequent vocabulary session sees the updated due time. Grammar variants recur independently and never modify unrelated cards. Hints, exposure, skipped and subjective responses do not produce FSRS grades. Deterministic tests cover overdue queues, due-time boundaries and learning-step behavior.

### I2-03 — Implement the authoring-time audio pipeline and offline playback

**Owner:** Engineering agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I1-02.

- Define an audio manifest with stable IDs, relative paths, content hashes, voice configuration, provenance and approval status. Provide a repeatable authoring tool for a configured TTS provider, supporting monologues and multi-speaker dialogues. Credentials belong outside the repository. Avoid re-generating unchanged approved audio.
- Use Qt-compatible local playback, with play/pause, replay, and visible playback state. Implement transcript reveal after the first listening attempt, and an accessible manual reveal. For written content, keep reading-first flow.
- Make approved audio available in packaged/offline builds. Handle absent, invalid or mismatched assets safely. Do not display a reading-only fallback as a successful listening assessment.
- Validate the asset manifest, format, duration and transcript hash at build/import time. Record licensing/redistribution terms; do not assume generated voices are distributable.

**Acceptance:** The first ten lesson assets can be produced and played offline; dialogs can use distinct voices; transcript reveal behaves as specified; unchanged scripts do not trigger unnecessary generation; an edited transcript invalidates the old asset. No TTS API is required at runtime.

### I2-04 — Refine timing, resumption and learner progress views

**Owner:** Engineering agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I1-03, I2-01; coordinate with I2-02/03.

- Implement phase budgets and selection caps without hard-cutting an in-progress response. Preserve the Apply slot when earlier phases run long. Allow pause, optional extra practice, resumption and skipping with explicit evidence status.
- Account for listening and active writing even when the learner does not click or type continuously. Add a recording-state interface for I3. Exclude idle time and external waiting; flush counters on pause, exit and submission. Reuse `daily_session` or extend it additively without double counting legacy practice.
- Show the next lesson, due-review summary, active minutes, and lesson progress separately from vocabulary mastery. Show which required tasks were skipped or lack evidence. Use the same layout each day.
- Confirm keyboard flow, light/dark theme, clear focus indicators and meaningful text alternatives for audio. Avoid an extensive dashboard redesign.

**Acceptance:** A representative session has an attainable 15-minute path; long audio playback counts as practice; idle time does not; a backlog does not consume all phases; stop/resume preserves time and attempts; both old and new goal settings are handled correctly. Test with simulated time, not only manual waiting.

### I2-05 — Author lessons 004–010 and grammar review variants

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 3–5 h. **Dependencies:** I1-06; I2-01/02 contract.

- Author seven additional lessons using the approved template, following the matrix and introducing early recycling across themes. Update the first three lessons to use supported audio/exercise modes as appropriate.
- Create authored recall variants for the constructions in the first ten lessons. Include unprompted or minimally prompted versions suitable for scheduling, alongside guided variants. Ensure review items test the intended feature rather than a memorized sentence.
- Add comprehension keys, distractors, model answers, feedback, lexical references, estimated times and transfer prompts. Validate all ten lessons and prepare a coverage report for competencies, vocabulary, grammar and input/output modality.
- Run independent AI preflight review on new content and the cross-lesson sequence. Prepare the teacher packet before generating final audio.

**Acceptance:** Ten complete cumulative lessons exist with sufficient review variants and no unresolved structural errors; content is not simply a set of translation cards; planned listening and production tasks fit the app's supported engines. New or modified content is marked draft pending teacher approval.

### I2-06 — Dutch teacher verification of lessons 004–010 and the first-ten sequence

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for a review summary only). **Effort:** 2–4 h teacher. **Dependencies:** I2-05.

- Review the seven new lessons, any material revisions to lessons 001–003, all new review variants and answer keys, and the progression across the ten lessons.
- Verify how the same structures are used in different contexts, the balance between understanding and production, the realism of the dialogues and the fairness of controlled answer evaluation.
- Return the issue log and text approval decisions. Identify any changes needed in the remaining 20-lesson blueprint before bulk authoring.

**Acceptance:** Every new or changed text/exercise has a recorded review outcome. All changes to the blueprint and rubric are explicit. Final audio approval is handled in I2-07.

### I2-07 — Revise the curriculum, generate audio, and close teacher review

**Owner:** Curriculum authoring/audio agent and Dutch teacher. **Model:** M / high. **Effort:** 2–3 h agent; 0.5–1 h teacher. **Dependencies:** I2-03, I2-06.

- Apply teacher corrections, including accepted alternatives and any changes to grammar review variants. Revalidate and obtain targeted re-review of modified content.
- Generate final audio from the approved scripts, then provide the first ten clips to the teacher for listening verification. Correct voice, pacing, pronunciation or script mismatches and regenerate only affected assets.
- Update content versions and manifest; retain the review log and explicit closure decisions. Do not mark text or audio approved until the teacher has confirmed the relevant version.

**Acceptance:** All ten lesson versions, questions, answer keys and required audio are approved; zero blocker/major issues remain. Asset hashes match approved scripts and the ten lessons load without draft flags.

### I2-08 — Validate offline learning and preserve regressions

**Owner:** QA/engineering agent. **Model:** M / medium. **Effort:** 1–2 h. **Dependencies:** I2-01–07.

- Run full pytest and smoke-test all ten lessons' key paths; manually complete representative listening-first and reading-first lessons. Test offline launch, playback, review interleaving, extra practice, resume, errors and export/import.
- Measure actual elapsed practice time on sample lessons; identify tasks that exceed phase targets. Record what works and where production is currently limited to typed or self-rehearsed output.
- Update documentation and the change-request validation record. Review whether the lesson template and six-engine limit are sufficient before authoring the remaining 20 lessons.

**Increment gate:** Ten fully teacher-reviewed lessons and the five-phase offline experience are usable. The legacy mode, data, and scheduling still pass regression tests. Resolve blocking timing, audio or grading problems before scaling to I3. Owner authorizes the next increment and confirms whether cloud evaluation is permitted.

## Increment 3 — Speaking, feedback and full pilot content (30 cumulative lessons)

**Context**

The app supports independent spoken and written responses, local recording and playback, an optional configured text evaluator, and all 30 approved lessons. The core product remains fully usable without an internet connection or an AI account. The application is ready for a real two-week pilot. See the [shared pilot requirements](../mid-b1-pilot.md).

**Requirements**

### I3-01 — Add independent spoken responses and optional local transcription

**Owner:** Engineering agent. **Model:** M / high. **Effort:** 3–6 h. **Dependencies:** I2 gate.

- Add a record/stop/replay flow for Apply using an appropriate Qt audio interface. Support a visible recording indicator, elapsed time, microphone permission handling, and a typed fallback. Save progress without requiring permanent recording retention; default to deleting temporary audio after the exercise or explicitly retaining it locally at the learner's request.
- Support pre-authored multi-turn role-play prompts using the existing free-response engine. Each scripted turn can be played from local assets; subsequent prompts are predetermined, not generated from the learner's answer.
- Run a bounded feasibility spike on local Dutch speech-to-text on the owner's actual hardware and target OS. Evaluate latency, accuracy on typical accented Dutch, model size, installation burden, and privacy. If practical, implement a small optional local transcription adapter and require the learner to confirm or edit the transcript before evaluation. Keep transcription dependencies optional and lazy-loaded.
- If local STT is not viable within the task budget, document the result and retain spoken recording/playback with manual transcription or self-comparison. No cloud speech recognition is required. Do not equate transcript quality with pronunciation accuracy.

**Acceptance:** A learner can respond by speaking without any network or speech recognition; can replay or type instead; microphone failure is recoverable; audio handling does not leak data or block session resume. If optional STT ships, transcript errors can be corrected before evaluation. Record the feasibility decision and platform-specific limitations.

### I3-02 — Implement optional structured open-answer evaluation

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I2 gate; explicit owner authorization of text-only cloud evaluation; I3-01 interface contract.

- Implement a small provider-neutral evaluation interface with an offline fallback. Implement one configured provider first (OpenAI or Anthropic, owner's choice); add the second only if the adapter is straightforward within the same budget. Do not introduce a backend server, mandatory API key or agent orchestration service.
- Use the authored rubric and prompt, confirmed transcript or typed answer, and structured schema in Section 4. Implement schema validation, bounded retries, timeouts, failure states, and a response-length cap. Do not send open-answer content until the learner has consented and explicitly submitted it for evaluation.
- Present at most two meaningful corrections, preserve valid alternatives and distinguish optional style suggestions. Unknown or invalid learning-item references must not create review states. Use error tags only as advisory evidence for selection of existing authored review exercises.
- Add mock-provider tests for disabled evaluation, timeout, malformed output, refusal, invalid IDs, consent revocation, duplicate submission, and prompt injection within learner text. Ensure prompts contain no unnecessary personal information or complete learning history. Keep credentials and sensitive payloads out of logs/exports.
- If the owner rejects external evaluation, implement and document only the offline provider interface/model-answer flow and defer real network adapters. The offline pilot remains viable; record the scope change and reduced effort.

**Acceptance:** With AI disabled or unavailable, the full lesson works with no network. With evaluation explicitly enabled, only the minimum permitted text is submitted and a valid structured advisory response is rendered. Malformed or unavailable responses never block completion or silently schedule reviews. User consent and data handling are reflected in the product and security documentation.

### I3-03 — Calibrate open-answer assessment against a Dutch teacher

**Owner:** Evaluation agent and human Dutch/NT2 teacher. **Model:** H / high for rubric and analysis; M / medium for candidate runtime evaluation. **Effort:** 2–4 h agent; 1–2 h teacher. **Dependencies:** I3-02 interface and rubric; can start earlier with synthetic responses.

- Prepare 40–50 short synthetic or explicitly consented, anonymized Dutch response fixtures across different tasks. Include correct alternatives, incomplete responses, common A2/B1 errors, natural variation, minor typos, off-topic answers, and transcript errors. Include correct but stylistically different answers so the evaluator cannot simply match a model response.
- Ask the teacher to label task fulfillment, comprehensibility, up to two priority corrections, acceptable variants and uncertainty. Keep a held-out subset for testing after prompt revisions; do not tune against every example. Resolve disagreements with the teacher, not by majority vote among LLMs.
- Compare GPT-6.2 Sol and/or Claude Sonnet 5.5 as available. Record version, effort, prompt, agreement by category, erroneous rejection of valid Dutch, invented corrections, latency and estimated per-response cost. A lower-tier model can be tried only after the reference model is validated.
- Initial release targets on the small held-out set: at least 85% agreement on task fulfillment and at least 90% acceptance of clearly valid alternatives; no invented correction that changes meaning or teaches materially incorrect Dutch. Record denominators and examples rather than presenting these as statistically established reliability. If targets are missed, revise once, retest, and retain human/model-answer feedback as the safe fallback if still inadequate.
- If cloud evaluation is not authorized, use the same calibration task to verify authored rubrics and model answers with the teacher; do not make real provider calls.

**Acceptance:** A reproducible evaluation fixture set, teacher labels and results exist. The selected evaluator is configured only if it meets the pilot thresholds; unresolved severe issues disable automatic evaluation. No LLM-generated score is described as a CEFR level.

### I3-04 — Author lessons 011–030 and complete the Mid-B1 pilot sequence

**Owner:** Curriculum authoring agent. **Model:** M / high for authoring; H / high for independent linguistic/pedagogical review. **Effort:** 7–12 h. **Dependencies:** I2-07 approved template and I3-01/02 response contracts.

- Author the remaining 20 lessons in small batches of five against the matrix. Reuse and expand the established competency/item registry rather than introducing overlapping synonyms as unrelated review targets.
- Cover listening-first and reading-first genres, varied speakers, different social registers, narrative and opinion tasks, short written messages, and scripted conversation turns. Reuse vocabulary and grammar from earlier rounds in unfamiliar contexts.
- Provide complete answers, accepted alternatives, short explanations, model responses, rubrics, planned review variants and transfer tasks. Decrease default scaffolding gradually. Keep each session feasible in the time budget rather than fitting all possible exercises into a single lesson.
- Generate a coverage and consistency report across all 30 lessons: primary skills, grammar recurrence, lexical targets and reuse, estimated input and output time, modality, and missing references. Run automated validation on each authoring batch and a separate AI quality review before submitting it to the teacher.
- Do not generate final audio for scripts that have not yet been reviewed. Do not change previously approved content merely to enforce uniform wording.

**Acceptance:** Thirty complete cumulative lessons exist; every lesson has valid stable references, at least one independent Apply task, and a clear primary competency. The coverage matrix and modality targets are met or deviations are explicitly documented. All new or changed linguistic content is flagged for human review.

### I3-05 — Dutch teacher verification of the full curriculum

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for packet preparation and issue triage). **Effort:** 5–8 h teacher. **Dependencies:** I3-04; review can proceed batch by batch.

- Review all 20 new lessons, answer keys, exercises, examples, grammar explanations, review variants and model responses. Revisit earlier lessons where changes or later contexts expose inconsistencies.
- Review the full 30-lesson curriculum for progression, meaningful B1 use, recycling, natural language, reasonable lexical load, listening/reading balance, production, scaffolding and task duration.
- Verify that scripted interactions and independent tasks are not treated as evidence of full conversational proficiency. Flag missing transfer opportunities or content that is too advanced, too elementary, or too dependent on English translation.
- Return review records and specific correction suggestions with approval status for each lesson. Approve scripts before final audio generation.

**Acceptance:** Every lesson version and exercise set has a documented teacher review outcome. All blocker/major findings are identified with a clear remediation owner. Approval of the entire curriculum is conditional on I3-06 closure and audio checks.

### I3-06 — Apply teacher revisions and finalize all audio and approved content

**Owner:** Curriculum authoring/audio agent and Dutch teacher. **Model:** M / high. **Effort:** 3–5 h agent; 1–2 h teacher. **Dependencies:** I3-05, I2-03.

- Revise all flagged scripts, explanations, questions, distractors, answer alternatives, rubrics and sequencing. Escalate substantive pedagogical disagreements to the teacher; document accepted minor deviations.
- Preserve stable IDs, bump affected versions, and re-run all content validation and example fixtures. Check for broken item/competency references and review variants that depend on changed text.
- Generate and package the final audio for newly approved scripts and scripted prompts. Reuse previously approved unchanged assets. The teacher listens to every primary clip and checks modified text and key revisions; fix and regenerate affected audio where necessary.
- Finalize the approval manifest, review history, content hashes and provenance. Produce a final review report with outstanding minor notes and any owner-accepted deviations from the blueprint.

**Acceptance:** All 30 lesson versions and required audio are approved; zero unresolved blocker/major findings. All assets match their transcripts. Production-mode import rejects unapproved or outdated variants. Teacher-requested revisions are traceable from finding to revised version and retest.

### I3-07 — Integrate and verify the complete pilot build

**Owner:** QA/engineering agent. **Model:** M / high. **Effort:** 2–3 h. **Dependencies:** I3-01–06.

- Run the full suite, automated content validation, and an import/playback smoke test for all 30 lessons. Complete representative end-to-end sessions with speech, typed fallback, scripted dialogue and optional evaluation.
- Test offline operation with networking disabled, disabled evaluator, simulated provider failure, corrupted audio, microphone failure, interrupted recording, resume, old DB migration and export/import. Verify no data or credentials leave the app when evaluation is disabled.
- Measure typical practice duration, launch time, audio behavior and resource consumption on the owner's target environment. Document platform-specific limitations rather than claiming unsupported platforms were tested.
- Prepare a pilot build and concise instructions for the learner. Avoid a public release until the pilot gate is met.

**Increment gate:** All 30 lessons are approved and importable; core speaking/listening/reading/writing paths are usable offline; optional evaluation is either validated and opt-in or explicitly disabled; old progress is intact. Owner agrees the app is ready for the 14-day pilot. No additional feature work before testing the learning loop.

## Increment 4 — Pilot, targeted adjustments and release

**Context**

A real learner completes a two-week pilot, the team measures whether the learning loop is sustainable and produces transfer evidence, fixes the most consequential defects, obtains targeted teacher re-approval, and prepares an authorized release. The other 16 lessons remain available for continued use after the pilot. See the [shared pilot requirements](../mid-b1-pilot.md).

**Requirements**

### I4-01 — Prepare baseline and follow-up assessment tasks

**Owner:** Curriculum/evaluation agent and Dutch teacher. **Model:** H / high. **Effort:** 2–3 h agent; 0.5–1 h teacher. **Dependencies:** I3-04 competency registry; must finish before pilot starts.

- Author two comparable short assessment forms, separate from the daily lesson sequence. Each includes an unseen listening text, a reading task, an independent spoken explanation, and a short written response. Include one unfamiliar transfer scenario using previously practiced competencies without repeating lesson answers.
- Use an anchored rubric for gist/detail, task fulfillment, connected speech/writing, comprehensibility, relevant vocabulary/grammar and ability to give reasons. Avoid a combined pseudo-CEFR percentage. Measure assistance used and distinguish speaking evidence from transcription accuracy.
- Add a brief delayed-transfer probe using an unfamiliar context at least seven days after initial exposure to selected structures. It can replace an equivalent exercise in an existing lesson, or be a short supplemental task; do not add a new lesson engine.
- Teacher verifies difficulty comparability, language quality, correct keys and fair assessment criteria. Revise as needed before administering the baseline. Keep answer keys hidden until submission.

**Acceptance:** Teacher-approved baseline and follow-up forms and a delayed-transfer probe exist, with comparable rubrics. They can be delivered through existing engines or a simple separate assessment file; no general assessment platform is required.

### I4-02 — Add a local pilot report and define evaluation criteria

**Owner:** Engineering/analysis agent. **Model:** M / medium. **Effort:** 2–3 h. **Dependencies:** I3-07, I4-01 contract.

- Reuse local attempt and session records to produce a small readable pilot summary or CSV/JSON export. Include active session minutes, phase duration, sessions started/completed, review items served, overdue queue size, new introductions, assistance use, Apply attempts and modality, comprehension results, recurring error tags, and feedback availability.
- Separate exposure, assisted practice, unaided recall and independent application. Distinguish missing data and explicit skips from incorrect answers. Exclude API wait time and idle time from active practice. Do not collect cloud analytics.
- Add a minimal issue-report template recording lesson ID, exercise ID, observed problem, severity and reproduction steps; include a way for the learner to flag a valid answer rejected or incorrect feedback without requiring in-app content editing.
- Capture baseline measures and agreed pilot thresholds (Section 7) before inspecting the final results. Avoid changing thresholds after the fact to declare success.

**Acceptance:** A local report can be reproduced from synthetic and actual local pilot data; totals reconcile with saved attempts and session time; no sensitive data is sent anywhere. The owner has the agreed test criteria before day one.

### I4-03 — Run the 14-day learner pilot

**Owner:** Learner/product owner. **Model:** none; automated assistance only where already enabled. **Effort:** 4–5 h learner over 14 calendar days, including assessments. **Dependencies:** I3 gate, I4-01, I4-02.

- Complete the baseline before the first lesson, then use the app for about 15 minutes each day. Start from the next unfinished lesson; do not artificially accelerate the queue to complete all 30 lessons in two weeks.
- Complete the delayed-transfer probe and follow-up assessment. Record a short note after each session if something prevented practice, consumed excessive time, felt too easy or difficult, or produced questionable corrections. Distinguish lack of time from app failure.
- Test the offline path on at least two sessions. If optional AI feedback is enabled, note whether its feedback is helpful and whether delays or incorrect corrections discourage speaking.
- Avoid unrelated feature changes during the pilot. Fix a blocking defect only if needed to continue, record the affected version/days, and do not silently combine results from materially different versions.

**Acceptance:** The report includes actual usage, skipped days/activities, observations and assessment evidence, including the delayed transfer task. A missed day is data, not a reason to reset the pilot or fabricate a successful session.

### I4-04 — Analyze the pilot, adjust app and content, and obtain targeted re-review

**Owner:** Engineering/analysis and curriculum agents; Dutch teacher for changed language and assessment judgments. **Model:** H / high for diagnosis; M / medium or high for focused fixes. **Effort:** 3–6 h agent; 1–2 h teacher. **Dependencies:** I4-03.

- Compare actual results against the pre-agreed thresholds. Inspect where time is spent, review pressure, comprehension without hints, production completion, rejection of valid responses, and ability to use language in new situations. Review baseline/follow-up and delayed-transfer evidence; ask the teacher to review representative samples if the learner consents, or use anonymized excerpts.
- Identify the most consequential two or three bottlenecks. Prioritize data loss, incorrect language/feedback, inability to complete Apply, excessive review load and confusing prompts over cosmetic work. Make narrowly scoped improvements rather than expanding the backlog with untested features.
- Revise lessons, review variants, timing defaults, accepted-answer sets or evaluator prompts based on evidence. Preserve IDs and progress. Obtain targeted teacher approval for every changed linguistic asset, rubric, answer key or audio recording; rerun held-out evaluation when the evaluator changes.
- Run a focused retest of affected lessons and flows. If the main learning loop fails fundamentally, keep the build labeled pilot and record an owner decision about further testing; do not claim a successful B1 outcome. Any larger redesign is a separately approved follow-up, not a hidden fifth increment.

**Acceptance:** Pilot findings, actual metrics, limitations, decisions, prioritized fixes and retest evidence are recorded. Changed content is re-approved; no unresolved blocker/major issues remain. The owner can decide whether to release, continue the pilot, or stop.

### I4-05 — Final regression, documentation, packaging and authorized release

**Owner:** Engineering/QA agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I4-04 and owner acceptance for release.

- Run full pytest and content validation. Verify migrations and v1/v2/new export round-trips, legacy review parity, offline operation, all approved audio assets, keyboard and theme behavior, and final guided session resumption. Verify the app does not load large optional models during startup.
- Build the package using the existing PyInstaller or approved PySide deployment workflow; ensure read-only curriculum/audio assets are bundled and the existing per-user database remains outside the installation. Test on available platforms and record unavailable platform checks. Do not assert cross-platform packaging success based on one platform.
- Update the active change requests and canonical documentation according to `DEVELOPMENT.md`: product behavior and settings/privacy in `PRODUCT.md`, architecture/migrations/schema/testing/security in `DEVELOPMENT.md`, curriculum structure in `curriculum/README.md`, and concise README changes where needed.
- Follow [AGENTS.md](../../AGENTS.md) for acceptance for release and [DEVELOPMENT.md](../DEVELOPMENT.md#releasing) for versioning, tagging, and archiving. Record any release failure and retain backlog/change requests until the release is confirmed. Leave deferred work in the existing backlog, not in this delivered pilot scope.

**Increment gate:** Teacher approvals, regression results, pilot evidence, documented limitations and owner acceptance are complete. Release only after explicit acceptance for release. All four increments are closed or an unresolved issue is explicitly retained as a blocker; no implied follow-up increment.

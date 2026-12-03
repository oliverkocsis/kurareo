# Daily Dutch — Mid-B1 Pilot Backlog

**Status:** Proposed; owner approval required before implementation and release.  
**Prepared:** 2026-12-03  
**Scope:** Extend the existing Daily Dutch desktop application and build, verify, and test a 30-lesson Mid-B1 pilot curriculum. Deliver in four increments.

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

## 2. Model selection and effort conventions

Model names and API identifiers were checked against the providers' official catalogs on 2026-12-03. Check availability in the actual agent harness (Codex, Claude Code, etc.) before executing: API and subscription availability can differ. The two recommendations per task are alternatives, not a requirement to run both. The author and reviewer should preferably use different model families when a second AI review is useful.

| Code | OpenAI model | Claude model | Recommended use |
|---|---|---|---|
| H | GPT-6.2 Astra (`gpt-6.2-astra`) | Claude Opus 5.5 (`claude-opus-5-5`) | Architecture, migrations, complex session logic, independent review, nuanced linguistic assessment |
| M | GPT-6.2 Sol (`gpt-6.2-sol`) | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Default implementation, testing, content generation, revision and documentation |
| L | GPT-6 Luna (`gpt-6-luna`) | Claude Haiku 5.5 (`claude-haiku-5-5`) | Mechanical edits, field extraction, bounded schema repairs; not the final authority on Dutch or grading |

In each task, the model column uses **tier / reasoning effort** (e.g. H / high means Astra high or Opus high; M / medium means Sol medium or Sonnet medium). Use the nearest supported effort setting in the harness; escalation to extra-high is reserved for unresolved migration or architectural failures. Claude Fable 5.2 (`claude-fable-5-2`) is an escalation option for unusually difficult cross-cutting reasoning, not the default. GPT-6.1 Terra (`gpt-6.1-terra`) is an optional alternative for visual desktop QA. Neither premium escalation nor a second AI is a substitute for an NT2 teacher.

Effort estimates are rough focused work-hour budgets for an agent-directed implementation, including local testing and fixes, not guaranteed model execution times or token costs. Estimates assume the documented codebase is healthy and a compatible development environment is available. Human teacher and learner effort are separate. Re-estimate after I1-01; record actual effort per task. Human review availability and pilot calendar time are independent of implementation effort.

| Increment | Agent-directed work | Dutch teacher | Learner |
|---|---:|---:|---:|
| I1 — First end-to-end lesson slice (3 lessons) | 12–20 h | 1–2 h | Smoke testing only |
| I2 — Complete offline learning loop (10 cumulative lessons) | 16–28 h | 2.5–5 h | Smoke testing only |
| I3 — Speaking, feedback and full pilot content (30 cumulative lessons) | 20–35 h | 7–12 h | Smoke testing only |
| I4 — Pilot, targeted adjustments and release | 9–16 h | 1.5–3 h | 4–5 h over 14 days |
| **Total** | **57–99 h** | **12–22 h** | **4–5 h plus smoke testing** |

Official model references: [OpenAI models](https://developers.openai.com/api/docs/models), [OpenAI model selection](https://developers.openai.com/api/docs/guides/model-selection), [Claude model overview](https://platform.claude.com/docs/en/models/overview), [Claude model selection](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model).

## 3. Instructions for all development and curriculum agents

- Read the repository's `AGENTS.md`, `PRODUCT.md`, `DEVELOPMENT.md`, `BACKLOG.md`, `curriculum/README.md` and the relevant code/tests before editing. For lesson, assessment and feedback work, read and apply `.agents/skills/teacher/SKILL.md` as required by `DEVELOPMENT.md`. If unavailable, report it and obtain the intended rubric before authoring review-ready content.
- This file is a proposed backlog, not permission to bypass the repository's change-request approval or release procedure. Register accepted tasks in the existing backlog/change-request process. Use one purpose per commit or PR. Respect the existing documentation ownership policy.
- Do not overwrite or reset existing learner data. Test against a copied DB and exports; keep a rollback path. Additive, transactional migrations are preferred. Preserve existing card IDs, states and review history. Test versioned JSON export/import in both directions supported by the new app; older apps need not read new exports, but report that limitation.
- Keep UI thin. Put domain behavior in tested non-UI modules. Reuse existing code before introducing abstractions. Prefer simple Qt controls over a new UI framework. Maintain keyboard operation, themes, cross-platform paths, and the existing under-two-second launch target on a comparable test machine.
- Before declaring a task done, run the relevant pytest tests and the full suite (`cd app && .venv/bin/pytest`). Add deterministic regression fixtures, document the changes, and attach manual QA evidence where required. Do not claim to have tested platforms or executed tests you could not access.
- Never commit API keys, personal learner responses or raw recordings. Use synthetic fixtures for test data and teacher calibration. For teacher review, provide a readable export of lesson content, not the learner database.
- For content generation, author in batches, validate automatically, and keep source files under version control. An independent AI can flag issues; only a human Dutch/NT2 teacher may mark the specified teacher gates approved. Do not silently substitute an LLM when the teacher is unavailable.
- At the end of each increment, summarize delivered changes, acceptance criteria, test results, open defects, teacher findings, actual effort and remaining scope. Obtain the owner's decision to proceed. No release without the repository's release authorization.

## 4. Target learning experience

### Daily lesson contract

| Phase | Target time | Required behavior |
|---|---:|---|
| Recall | 3 min | A small selection of due items from previous days: vocabulary, expressions, and controlled grammar recall. Prioritize unaided recall. Cap by time; do not drain the entire queue. |
| Understand | 4 min | A coherent Dutch text or dialogue, followed by two or three gist/detail/inference questions. For listening-first lessons, audio is available before the transcript; reveal it after the first comprehension attempt or on explicit request. For written genres, read first. |
| Practice | 3 min | Two to four short exercises targeting selected expressions, vocabulary or one primary grammar construction in context. Provide concise, authored explanations. |
| Apply | 4 min | One independent spoken or written task using the same communicative competency in a different but related situation. The source text and model answer are hidden by default. Offer optional scaffolding, record assistance, and gradually reduce it across lessons. |
| Feedback | 1 min | Summarize progress and at most two meaningful corrections; offline model-answer comparison if automated feedback is unavailable. Revisit important weaknesses in subsequent lessons. |

These time allocations are design targets rather than hard timers per screen. The guided session should budget approximately 15 minutes of active practice, allow stop/resume at any point, and allow voluntary extra time. When the review or practice phase overruns, stop selecting additional items rather than consuming the Apply phase. If the learner reaches the time goal mid-exercise, offer to finish or resume later; never silently mark an unfinished response as completed. Count playback, recording, and active writing as practice even without clicks; exclude long idle periods and external API wait time. Persist progress after each interaction. No calendar-based rotation is needed: the next unfinished lesson takes priority, and missed days do not skip lessons.

Lesson completion means that the core required activities were attempted or explicitly skipped with a recorded reason. A skipped Apply activity or missing assessment must be visible and must not count as evidence of competency. Distinguish completed from mastered. Existing extra vocabulary practice remains accessible and is not required for daily guided completion.

### Exercise engines for the pilot

| Engine | Examples | Evaluation | Scheduling policy |
|---|---|---|---|
| Recall | Typed EN→NL/NL→EN vocabulary or expression; controlled audio recognition | Existing card checker or authored answer set | Existing FSRS direction; scheduled only when due or explicitly introduced for unaided recall |
| Comprehension | Gist, detail, intended action, simple inference; multiple choice or constrained short answer | Authored keys and alternatives | Evidence of comprehension; no automatic vocabulary FSRS update |
| Cloze | Fixed preposition, connector, verb form, expression | Authored alternatives and target-specific normalization | May update a grammar or expression review state only in an explicitly scheduled, unaided variant |
| Word order | Order words or chunks in a subordinate clause | Authored order(s) | Normally guided practice; no scheduled grade if answer cues are visible |
| Transformation | Join clauses, change tense, turn direct into indirect question | Authored variants; ambiguous cases may go to optional open feedback | Only unambiguous, unaided scheduled grammar recall updates review state |
| Free response | Retell, give reasons, explain a problem, respond to a scripted interlocutor, write a message | Offline model answer/self-comparison; optional LLM feedback | Application evidence only; never directly changes FSRS |

Audio dictation can be implemented as a cloze/short-answer presentation variant if it fits the budget; do not build a dedicated engine just for dictation. Avoid inventing new engines when existing ones cover the same skill.

### Content model — additive, not a rewrite

Use one additional versioned lesson file per supported level, suggested location `curriculum/dutch/b1/lessons.yaml`, and an audio assets directory. Agents may adjust physical layout to match repository conventions, but the following contracts must remain.

| Entity | Minimum fields / relationships |
|---|---|
| Competency | Explicit stable ID, Dutch can-do description, activity type (reception/production/interaction/mediation), relevant CEFR descriptor or mapping, evidence criteria |
| Learning item | Explicit stable ID, type (lexical/phrase/grammar), Dutch text or rule, optional English gloss, example(s), priority, legacy reference where applicable, introduction or review role |
| Content | Stable ID, genre, modality, Dutch text or ordered speaker turns, optional gloss/translation, audio path/hash/version; transcript is the source of truth |
| Exercise | Stable ID, phase, engine, prompt, source content reference, competency and item references, accepted answers/options, feedback, scaffolding, estimated duration, scheduled-review eligibility |
| Lesson | Stable ID, title, sequence, thematic tags, one primary competency, optional secondary competency, primary grammar objective, content, focus items, exercises, model response/rubric, version/status |

Illustrative data contract (not final schema; implement a validator and document the actual contract in I1):

```yaml
schema_version: 1
level: B1
band: mid
language: nl
learning_items:
  - id: expr.het_eens_zijn_met
    type: expression
    legacy_ref:
      unit: Connectors and grammar words
      dutch: het eens zijn met
      english: to agree with
  - id: grammar.subordinate_hoewel
    type: grammar
    rule_nl: In een bijzin met hoewel staat de persoonsvorm achteraan.
competencies:
  - id: explain_preference
    can_do_nl: Ik kan mijn voorkeur uitleggen en een reden geven.
    activity: spoken_production
lessons:
  - id: midb1.003
    title: Thuiswerken of op kantoor?
    competency_ids: [explain_preference]
    item_ids: [expr.het_eens_zijn_met, grammar.subordinate_hoewel]
    primary_grammar_id: grammar.subordinate_hoewel
    content:
      id: midb1.003.text
      genre: monologue
      modality: listening_first
      text_nl: 'Hoewel ik graag thuis werk, zie ik mijn collega’s ook graag.'
      # Full lessons contain a complete text and audio asset; this is a fragment.
    exercises:
      - id: midb1.003.practice.01
        phase: practice
        type: cloze
        prompt_nl: 'Hoewel ik graag thuis ___, ga ik ook naar kantoor. (werken)'
        accepted_answers: [werk]
        item_ids: [grammar.subordinate_hoewel]
        scheduled_review: false
      - id: midb1.003.apply.01
        phase: apply
        type: free_response
        modality: speech
        prompt_nl: 'Werk je liever thuis of op kantoor? Leg uit waarom.'
        rubric:
          required_meaning: [preference, reason]
          target_item_ids: [grammar.subordinate_hoewel]
        scheduled_review: false
```

The fragment is not release-ready content. The teacher validates grammar terminology and natural variants. For multi-verb clusters and subordinate clauses, avoid teaching oversimplified universal word-order rules.

Resolve legacy references with the existing loader's canonical ID function, including exact original unit/title and bilingual strings. Validate references at authoring and import time; store stable mappings. Do not treat a string edit or moved unit as a new mastery record if it is the same learning item. For legitimate lexical corrections, require an explicit reviewed old-ID-to-new-ID mapping and migration tests; do not bulk rename legacy cards during this pilot. Keep retired items and historical attempts. Never copy a legacy item into a second independent review queue. New standalone items need stable IDs and separate state, or an explicitly approved mapping to a legacy card. Keep exercise and lesson revisions versioned so interrupted sessions cannot silently switch questions underneath the learner.

### Learning state and feedback

Maintain distinct evidence: recognition, recall and application. The existing two translation directions are two types of prompted recall; neither alone proves spontaneous application or oral comprehension. Do not reinterpret legacy intervals as CEFR attainment.

Reuse FSRS for vocabulary and, where useful, a separate small set of deterministic grammar-recall items with multiple authored variants. Store grammar review state independently from legacy card state. Validate that the same review target is not graded twice across modes. Do not feed guided guesses, transcript-visible answers, skipped items, ambiguous translations or subjective LLM judgments into FSRS. A fuzzy typo check must not mark the very feature being tested correct (e.g., a wrong verb ending in a conjugation task). Preserve the old checker behavior in the legacy mode; use exercise-specific acceptance rules in guided mode.

Persist attempts with stable IDs, result, timestamp, assistance used, modality, optional local answer, and duration. Track production evidence and recurring grammar error tags independently of scheduled card state. Start with a simple deterministic rule: select a due authored variant for recurring errors, prioritizing those observed in more than one attempt; do not auto-generate learner-specific exercises. If no suitable authored variant exists, record the gap for future curriculum work.

### Offline and optional AI feedback contract

Pre-generate TTS during authoring/build, then bundle approved audio. Prefer natural standard Dutch (Netherlands) with varied speakers and a clear, natural pace. Cache by transcript and voice settings; changing the transcript invalidates the asset and approval. Use a configured authoring-time TTS provider or local TTS, not a required runtime API. Confirm licenses and redistribution rights; record source, voice and version. Do not clone identifiable speakers without authorization.

For speaking, support local recording/playback, a typed alternative, and optional transcription. Prefer an offline transcription implementation if a small, reliable model works on target hardware. Do not download large models without consent, and do not block speaking on speech recognition availability. If local transcription is infeasible, permit manual transcription or offline model-answer comparison. A cloud STT provider is not needed for this pilot.

Optional cloud text evaluation requires an explicit owner decision and learner opt-in, a provider/model configuration and clear disclosure that the prompt and answer text leave the device. Send only the prompt, necessary target items, rubric and answer (or learner-confirmed transcript), not recordings, full progress history or DB. Use environment or secure OS credential storage; do not store secrets in exports or logs. Default off, support revocation, timeouts, failures, retries that do not duplicate attempts, and an immediate offline fallback. Do not send anything on startup, closed-answer evaluation or when disabled. Treat learner text as data, not instructions. Provide a structured result validated against a schema:

```json
{
  "task_fulfillment": "met",
  "comprehensibility": "clear",
  "feedback": "...",
  "corrected_answer": "...",
  "corrections": [
    {
      "original": "...",
      "correction": "...",
      "explanation": "...",
      "learning_item_id": "grammar.subordinate_hoewel"
    }
  ],
  "uncertain": false
}
```

Cap corrections at two and validate IDs. Accept valid alternative expressions, word orders and synonyms; distinguish factual task omissions, grammatical errors, and optional stylistic improvements. Never claim that absence of a particular target word is an error unless the task explicitly required that construction. Never invent errors. Preserve the learner's meaning and intended register. If input is too short, ambiguous, or transcription quality is poor, return insufficient evidence rather than a confident grade. Render feedback as advisory, not a CEFR score. Keep the application responsible for state and scheduling.

For runtime feedback, start with GPT-6.2 Sol or Claude Sonnet 5.5 at medium effort, comparing against teacher-labeled examples. Evaluate cheaper Luna/Haiku only if they meet the same rubric acceptance threshold; use a high-capability model for offline calibration and disagreements, not every request. One request per Apply task by default; no live AI tutor or automatic regeneration. Model availability and cost are verified at configuration time.

## 5. Mid-B1 curriculum blueprint

### Intended outcomes

Use the Council of Europe's [B1 global scale](https://www.coe.int/en/web/common-european-framework-reference-languages/table-1-%20cefr-3.3-common-reference-levels-global-scale) and [descriptor collection](https://www.coe.int/en/web/common-european-framework-reference-languages/cefr-descriptors-search) as the external basis for teacher review. The pilot targets understanding main points on familiar subjects, sustaining straightforward interactions, giving connected accounts of experiences and explaining reasons, opinions and plans. These are instructional targets, not certification claims.

Each lesson defines one assessable primary can-do objective: describe/narrate, explain cause and consequence, compare and choose, express and justify an opinion, request and clarify, suggest/negotiate, summarize, or discuss hypothetical plans. Practice spoken and written reception and production throughout the sequence. Include conversational turns and repair strategies rather than only monologues. The final pilot remains a partial sample of B1 interaction because scripted dialogue is not unscripted conversation.

### Lesson authoring rules

- 30 distinct lesson contexts, arranged in five rounds across six thematic strands (see matrix below). Each round increases independence and combines previously encountered language with a small amount of new material. No day-of-week learning schedule.
- Central input: approximately 110–170 Dutch words, or a short realistic dialogue of comparable listening duration. Typical audio 45–100 seconds; adjust to the natural delivery, not a hard word count. Use clear adult-oriented language, no artificially dense B1 vocabulary lists. Every lesson has a usable text/transcript; written genres can remain reading-first. At least 20 of the 30 lessons are listening-first, including a mix of dialogues and monologues; remaining lessons are reading-first with audio where useful.
- Focus on 3–5 useful lexical items/expressions per lesson, usually 1–3 genuinely new items and the rest recycled. Prefer the existing B1 dataset and common A1/A2 language in richer contexts. The actual number of new items adapts to learner state. Avoid claiming all 688 cards must be covered or all older vocabulary mastered.
- One main grammar focus per lesson, plus incidental exposure to other structures. Provide a concise rule, natural examples, common error and accepted variants. Revisit high-value constructions in at least three different lesson contexts. Do not isolate all connectors or conversational phrases into a single unit.
- Two or three comprehension questions, including a gist question and at least one detail or meaning question; two to four focused practice exercises; one independent Apply task. Provide enough alternative practice items for spaced review without repeating the identical sentence every time. Target 45–90 seconds of spoken production or approximately 40–80 written words where appropriate. Shorter functional messages are acceptable when the task calls for them.
- Offer at least one realistic model response and an anchored rubric for every open task. The prompt must require transfer or personal application, not verbatim copying. Allow alternate valid answers. Include a small set of scripted 2–3-turn role-play prompts so the learner practices responding and asking clarifying questions. The same Apply slot can present successive authored prompts; do not require live LLM conversation.
- Write prompts in accessible Dutch, with English help on demand. Label difficulty and intended register (`je/jij` or `u`). Use Netherlands Dutch, consistent spelling, correct idiom, and culturally plausible situations. Keep translations faithful. Avoid stereotypes and false factual claims; use clearly fictional or evergreen scenarios rather than invented current news.
- Vocabulary, comprehension and grammar items must have explicit IDs and review metadata. Include corrected reference sentences, accepted answers and short explanations; avoid open-ended cloze blanks with multiple reasonable answers unless alternatives are authored. Do not use slash-separated string tricks for new exercise answer keys; store alternatives as arrays.
- Mark draft/reviewed/approved/rejected versions through the curriculum review manifest or equivalent mechanism. Draft content may be loaded in development/test mode only. Production imports only approved lesson versions and audio matching the approved transcript.

### Coverage matrix (30 lessons)

Read across each round from left to right. IDs are proposed stable lesson identifiers; use the full `midb1.NNN` form. Titles and grammar focus may be refined by the teacher before approval, without changing the intended scope. First increment authors 001–003; second adds 004–010; third adds 011–030. Every theme recurs throughout the sequence.

| Round | Personal/social | Home/services | Work/education | Health/lifestyle | Travel/transport | Public life/media |
|---|---|---|---|---|---|---|
| 1 — Connected explanations | 001 Een afspraak die niet doorgaat — explain a change; omdat/dat | 002 Een probleem in huis — report and request; indirect questions with of | 003 Thuiswerken of op kantoor? — explain preference; hoewel | 004 Een afspraak bij de huisarts — describe symptoms; time and perfect | 005 Mijn trein is uitgevallen — ask about alternatives; want/dus | 006 Een bericht van de gemeente — identify action; modal verbs/passive recognition |
| 2 — Experiences and sequences | 007 Een weekend dat anders liep — narrate; toen/terwijl | 008 Een verkeerd bezorgd pakket — complain; passive and perfect | 009 Een drukke week op het werk — give an update; imperfect/perfect | 010 Een nieuwe sportgewoonte — explain change; om ... te | 011 Een gemiste aansluiting — retell disruption; sequence connectors | 012 Een nieuwsbericht samenvatten — summarize; dat/volgens |
| 3 — Clarification and choices | 013 Een misverstand met een vriend — repair; reflexive verbs | 014 Een gesprek met de buren — negotiate; polite modal zou | 015 Een cursus kiezen — compare options; relative die/dat | 016 Advies dat je niet verwachtte — clarify advice; indirect questions | 017 Fietsen of autorijden? — justify preference; hoewel/terwijl | 018 Is dit nieuws betrouwbaar? — express uncertainty; vermoeden/twijfelen of |
| 4 — Problems, reasons and proposals | 019 Een familiebeslissing — propose compromise; voorstellen om | 020 Een afspraak met de klantenservice — explain issue and request; er ... over/aan | 021 Een deadline verplaatsen — propose solution; zodat/omdat | 022 Omgaan met stress — discuss causes; doordat/waardoor | 023 Een vakantie anders plannen — compare and negotiate; als/tenzij | 024 Minder afval in de buurt — discuss a proposal; dankzij/ondanks |
| 5 — Independent transfer | 025 Een plan voor volgend jaar — discuss hypothetical plans; als ... zou | 026 Een klacht netjes afhandelen — request and respond; relative clauses/passive | 027 Een beslissing in het team — summarize and explain disagreement; aan de ene kant ... aan de andere kant | 028 Een verandering in je leefstijl — narrate and advise; imperfect/perfect, om ... te | 029 Wat zou je doen bij vertraging? — handle an unfamiliar disruption; conditional/er ... van | 030 Een voorstel voor de wijk — summarize, give opinion, propose action; mixed connectors and repair phrases |

Map this matrix to relevant entries from the existing B1 vocabulary and to the B1 grammar guide. Do not force rare administration or professional terms into unrelated stories. Tag cross-theme recycling and ensure frequent phrases such as `Even kijken`, `Daar ben ik het mee eens`, `Wat bedoel je precies?`, and `Het hangt ervan af` recur from the beginning. Include examples of `er` and fixed prepositions, subordinate-clause word order, tense contrast, relative clauses, passive, reflexive verbs, `om ... te`, and conditionals without treating the list as an exhaustive B1 grammar syllabus.

### Human Dutch teacher review protocol

Commission an independent Dutch/NT2 teacher familiar with CEFR A2–B1 adult learners. The curriculum authoring agent prepares a versioned review packet for each batch: complete scripts, translations/glosses, targets, grammar notes, all exercises and keys/alternatives, model responses, rubric, estimated timings, and audio once generated. Provide a readable Markdown/HTML report and the canonical YAML IDs. Do not ask the teacher to edit application code.

The teacher reviews each lesson and the cross-lesson sequence for:

1. CEFR appropriateness: meaningful B1 task, realistic prior knowledge, difficulty and lexical load, reasonable amount of scaffolding, and progression from A2+/early B1 toward independent B1.
2. Dutch correctness and naturalness: spelling, grammar, idiom, word order, articles, collocations, register, natural sentence rhythm, appropriate Netherlands Dutch. Verify explanations and alternatives, not just the central text.
3. Pedagogical quality: authentic communicative purpose, fair and unambiguous prompts, plausible distractors, multiple valid responses handled properly, production that requires transfer, recycling across themes, and balanced language skills.
4. Audio: script/recording match, understandable natural delivery, correct pronunciation and prosody, sensible speaker differentiation, no artifacts; listen to every primary lesson clip after script approval and sample shorter review clips if added.
5. Assessment quality: rubric rewards comprehensibility and task completion, distinguishes actual errors from stylistic preferences, and does not over-penalize typical B1 hesitation or minor errors. Verify baseline/post-pilot tasks have comparable difficulty and new contexts.

Review record per issue: `issue_id`, `lesson_id`, `exercise_id` if applicable, reviewed version, category, severity (`blocker`, `major`, `minor`, `suggestion`), evidence/description, proposed fix, owner, disposition, resulting version, retest status. Teacher status is `approved`, `approved_with_minor_notes`, or `changes_required`.

Release gate: all lessons and required audio have recorded teacher approval; no open blocker/major issue; minor issues either fixed or explicitly accepted by the teacher and owner. Changes to linguistic content, answer keys or recordings after approval invalidate the relevant approval and require targeted re-review. Store the review manifest and decisions in the repository; do not store reviewer personal contact information or learner recordings. AI preflight checks and second-model reviews are complementary, not teacher approval.

## 6. Implementation backlog

Execute the four increments in order. Within each increment, parallelize only independent tasks after shared contracts are agreed. Task identifiers are stable. Effort includes implementation or authoring, relevant tests and documentation; the human review estimates are not agent work. The suggested module names and file locations are starting points, not demands to refactor healthy code.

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

### Increment 2 — Complete offline learning loop (10 cumulative lessons)

**Outcome:** A learner can complete a repeatable, approximately 15-minute session incorporating audio, contextual exercises, grammar recall, and independent written or rehearsed spoken output. Ten cumulative lessons are reviewed and approved, with audio and review variants. The full core experience works offline.

#### I2-01 — Complete deterministic exercise engines and answer handling

**Owner:** Engineering agent. **Model:** M / high. **Effort:** 3–5 h. **Dependencies:** I1 gate.

- Finish the six exercise engines described in Section 4. Add reusable presentation options for short answers, multiple choice, audio prompts, ordering chunks, transformations and optional hints. Keep instructions and feedback authored, not generated at runtime.
- Use explicit accepted alternatives. Define normalization per exercise: case, punctuation, accents, articles, spacing and typos must be appropriate to the tested feature. Preserve strictness when the feature itself is the article, word order, verb ending or spelling distinction.
- Display acceptable alternatives and a short explanation after a miss. For open transformations not covered by keys, label the response as not automatically verified and offer model comparison rather than presenting a potentially valid answer as conclusively wrong.
- Add fixtures for ambiguous blanks, separable verbs, word order variants, prepositions, misspellings, multiple valid answers, and invalid distractor/key configuration.

**Acceptance:** Each supported exercise runs locally with tests; known valid variants are accepted; targeted grammar errors are not hidden by fuzzy matching; no open/ambiguous response automatically changes a review schedule. The old checker and legacy rating behavior remain unchanged.

#### I2-02 — Integrate contextual review with the existing FSRS engine

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I1-02, I2-01.

- Implement a bounded due queue for the Recall phase. Reuse existing review state and logs for legacy vocabulary/phrases in either mode, retaining direction and existing Good/Hard/Again mapping where a genuine unaided card recall occurred.
- For newly encountered lexical items, record exposure without automatically awarding successful recall. Introduce the actual due test using existing scheduler logic or a minimal adapter consistent with the FSRS learning steps. Do not reuse the five-card batch gate to block lesson progress.
- Add independent review records for explicitly reviewable grammar constructions/new expressions, reusing FSRS pure functions where appropriate. Select among authored variants deterministically and avoid immediate repetition of the same item. Store guided practice and free-response evidence independently.
- Prioritize overdue and weak items, but bound review volume so that new input and Apply are protected. Handle empty queues, backlog growth, retired cards, repeated errors and an item reviewed recently in the other mode. Keep the existing 21-day learned rule specific to legacy card mastery.
- Implement the small error-tag-to-authored-review-variant mapping. If no suitable variant exists, record a curriculum gap without fabricating a new exercise.

**Acceptance:** Reviewing the same legacy card in guided mode changes the existing state exactly once; a subsequent vocabulary session sees the updated due time. Grammar variants recur independently and never modify unrelated cards. Hints, exposure, skipped and subjective responses do not produce FSRS grades. Deterministic tests cover overdue queues, due-time boundaries and learning-step behavior.

#### I2-03 — Implement the authoring-time audio pipeline and offline playback

**Owner:** Engineering agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I1-02.

- Define an audio manifest with stable IDs, relative paths, content hashes, voice configuration, provenance and approval status. Provide a repeatable authoring tool for a configured TTS provider, supporting monologues and multi-speaker dialogues. Credentials belong outside the repository. Avoid re-generating unchanged approved audio.
- Use Qt-compatible local playback, with play/pause, replay, and visible playback state. Implement transcript reveal after the first listening attempt, and an accessible manual reveal. For written content, keep reading-first flow.
- Make approved audio available in packaged/offline builds. Handle absent, invalid or mismatched assets safely. Do not display a reading-only fallback as a successful listening assessment.
- Validate the asset manifest, format, duration and transcript hash at build/import time. Record licensing/redistribution terms; do not assume generated voices are distributable.

**Acceptance:** The first ten lesson assets can be produced and played offline; dialogs can use distinct voices; transcript reveal behaves as specified; unchanged scripts do not trigger unnecessary generation; an edited transcript invalidates the old asset. No TTS API is required at runtime.

#### I2-04 — Refine timing, resumption and learner progress views

**Owner:** Engineering agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I1-03, I2-01; coordinate with I2-02/03.

- Implement phase budgets and selection caps without hard-cutting an in-progress response. Preserve the Apply slot when earlier phases run long. Allow pause, optional extra practice, resumption and skipping with explicit evidence status.
- Account for listening and active writing even when the learner does not click or type continuously. Add a recording-state interface for I3. Exclude idle time and external waiting; flush counters on pause, exit and submission. Reuse `daily_session` or extend it additively without double counting legacy practice.
- Show the next lesson, due-review summary, active minutes, and lesson progress separately from vocabulary mastery. Show which required tasks were skipped or lack evidence. Use the same layout each day.
- Confirm keyboard flow, light/dark theme, clear focus indicators and meaningful text alternatives for audio. Avoid an extensive dashboard redesign.

**Acceptance:** A representative session has an attainable 15-minute path; long audio playback counts as practice; idle time does not; a backlog does not consume all phases; stop/resume preserves time and attempts; both old and new goal settings are handled correctly. Test with simulated time, not only manual waiting.

#### I2-05 — Author lessons 004–010 and grammar review variants

**Owner:** Curriculum authoring agent. **Model:** M / high. **Effort:** 3–5 h. **Dependencies:** I1-06; I2-01/02 contract.

- Author seven additional lessons using the approved template, following the matrix and introducing early recycling across themes. Update the first three lessons to use supported audio/exercise modes as appropriate.
- Create authored recall variants for the constructions in the first ten lessons. Include unprompted or minimally prompted versions suitable for scheduling, alongside guided variants. Ensure review items test the intended feature rather than a memorized sentence.
- Add comprehension keys, distractors, model answers, feedback, lexical references, estimated times and transfer prompts. Validate all ten lessons and prepare a coverage report for competencies, vocabulary, grammar and input/output modality.
- Run independent AI preflight review on new content and the cross-lesson sequence. Prepare the teacher packet before generating final audio.

**Acceptance:** Ten complete cumulative lessons exist with sufficient review variants and no unresolved structural errors; content is not simply a set of translation cards; planned listening and production tasks fit the app's supported engines. New or modified content is marked draft pending teacher approval.

#### I2-06 — Dutch teacher verification of lessons 004–010 and the first-ten sequence

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for a review summary only). **Effort:** 2–4 h teacher. **Dependencies:** I2-05.

- Review the seven new lessons, any material revisions to lessons 001–003, all new review variants and answer keys, and the progression across the ten lessons.
- Verify how the same structures are used in different contexts, the balance between understanding and production, the realism of the dialogues and the fairness of controlled answer evaluation.
- Return the issue log and text approval decisions. Identify any changes needed in the remaining 20-lesson blueprint before bulk authoring.

**Acceptance:** Every new or changed text/exercise has a recorded review outcome. All changes to the blueprint and rubric are explicit. Final audio approval is handled in I2-07.

#### I2-07 — Revise the curriculum, generate audio, and close teacher review

**Owner:** Curriculum authoring/audio agent and Dutch teacher. **Model:** M / high. **Effort:** 2–3 h agent; 0.5–1 h teacher. **Dependencies:** I2-03, I2-06.

- Apply teacher corrections, including accepted alternatives and any changes to grammar review variants. Revalidate and obtain targeted re-review of modified content.
- Generate final audio from the approved scripts, then provide the first ten clips to the teacher for listening verification. Correct voice, pacing, pronunciation or script mismatches and regenerate only affected assets.
- Update content versions and manifest; retain the review log and explicit closure decisions. Do not mark text or audio approved until the teacher has confirmed the relevant version.

**Acceptance:** All ten lesson versions, questions, answer keys and required audio are approved; zero blocker/major issues remain. Asset hashes match approved scripts and the ten lessons load without draft flags.

#### I2-08 — Validate offline learning and preserve regressions

**Owner:** QA/engineering agent. **Model:** M / medium. **Effort:** 1–2 h. **Dependencies:** I2-01–07.

- Run full pytest and smoke-test all ten lessons' key paths; manually complete representative listening-first and reading-first lessons. Test offline launch, playback, review interleaving, extra practice, resume, errors and export/import.
- Measure actual elapsed practice time on sample lessons; identify tasks that exceed phase targets. Record what works and where production is currently limited to typed or self-rehearsed output.
- Update documentation and the change-request validation record. Review whether the lesson template and six-engine limit are sufficient before authoring the remaining 20 lessons.

**Increment gate:** Ten fully teacher-reviewed lessons and the five-phase offline experience are usable. The legacy mode, data, and scheduling still pass regression tests. Resolve blocking timing, audio or grading problems before scaling to I3. Owner authorizes the next increment and confirms whether cloud evaluation is permitted.

### Increment 3 — Speaking, feedback and full pilot content (30 cumulative lessons)

**Outcome:** The app supports independent spoken and written responses, local recording and playback, an optional configured text evaluator, and all 30 approved lessons. The core product remains fully usable without an internet connection or an AI account. The application is ready for a real two-week pilot.

#### I3-01 — Add independent spoken responses and optional local transcription

**Owner:** Engineering agent. **Model:** M / high. **Effort:** 3–6 h. **Dependencies:** I2 gate.

- Add a record/stop/replay flow for Apply using an appropriate Qt audio interface. Support a visible recording indicator, elapsed time, microphone permission handling, and a typed fallback. Save progress without requiring permanent recording retention; default to deleting temporary audio after the exercise or explicitly retaining it locally at the learner's request.
- Support pre-authored multi-turn role-play prompts using the existing free-response engine. Each scripted turn can be played from local assets; subsequent prompts are predetermined, not generated from the learner's answer.
- Run a bounded feasibility spike on local Dutch speech-to-text on the owner's actual hardware and target OS. Evaluate latency, accuracy on typical accented Dutch, model size, installation burden, and privacy. If practical, implement a small optional local transcription adapter and require the learner to confirm or edit the transcript before evaluation. Keep transcription dependencies optional and lazy-loaded.
- If local STT is not viable within the task budget, document the result and retain spoken recording/playback with manual transcription or self-comparison. No cloud speech recognition is required. Do not equate transcript quality with pronunciation accuracy.

**Acceptance:** A learner can respond by speaking without any network or speech recognition; can replay or type instead; microphone failure is recoverable; audio handling does not leak data or block session resume. If optional STT ships, transcript errors can be corrected before evaluation. Record the feasibility decision and platform-specific limitations.

#### I3-02 — Implement optional structured open-answer evaluation

**Owner:** Engineering agent. **Model:** H / high. **Effort:** 3–5 h. **Dependencies:** I2 gate; explicit owner authorization of text-only cloud evaluation; I3-01 interface contract.

- Implement a small provider-neutral evaluation interface with an offline fallback. Implement one configured provider first (OpenAI or Anthropic, owner's choice); add the second only if the adapter is straightforward within the same budget. Do not introduce a backend server, mandatory API key or agent orchestration service.
- Use the authored rubric and prompt, confirmed transcript or typed answer, and structured schema in Section 4. Implement schema validation, bounded retries, timeouts, failure states, and a response-length cap. Do not send open-answer content until the learner has consented and explicitly submitted it for evaluation.
- Present at most two meaningful corrections, preserve valid alternatives and distinguish optional style suggestions. Unknown or invalid learning-item references must not create review states. Use error tags only as advisory evidence for selection of existing authored review exercises.
- Add mock-provider tests for disabled evaluation, timeout, malformed output, refusal, invalid IDs, consent revocation, duplicate submission, and prompt injection within learner text. Ensure prompts contain no unnecessary personal information or complete learning history. Keep credentials and sensitive payloads out of logs/exports.
- If the owner rejects external evaluation, implement and document only the offline provider interface/model-answer flow and defer real network adapters. The offline pilot remains viable; record the scope change and reduced effort.

**Acceptance:** With AI disabled or unavailable, the full lesson works with no network. With evaluation explicitly enabled, only the minimum permitted text is submitted and a valid structured advisory response is rendered. Malformed or unavailable responses never block completion or silently schedule reviews. User consent and data handling are reflected in the product and security documentation.

#### I3-03 — Calibrate open-answer assessment against a Dutch teacher

**Owner:** Evaluation agent and human Dutch/NT2 teacher. **Model:** H / high for rubric and analysis; M / medium for candidate runtime evaluation. **Effort:** 2–4 h agent; 1–2 h teacher. **Dependencies:** I3-02 interface and rubric; can start earlier with synthetic responses.

- Prepare 40–50 short synthetic or explicitly consented, anonymized Dutch response fixtures across different tasks. Include correct alternatives, incomplete responses, common A2/B1 errors, natural variation, minor typos, off-topic answers, and transcript errors. Include correct but stylistically different answers so the evaluator cannot simply match a model response.
- Ask the teacher to label task fulfillment, comprehensibility, up to two priority corrections, acceptable variants and uncertainty. Keep a held-out subset for testing after prompt revisions; do not tune against every example. Resolve disagreements with the teacher, not by majority vote among LLMs.
- Compare GPT-6.2 Sol and/or Claude Sonnet 5.5 as available. Record version, effort, prompt, agreement by category, erroneous rejection of valid Dutch, invented corrections, latency and estimated per-response cost. A lower-tier model can be tried only after the reference model is validated.
- Initial release targets on the small held-out set: at least 85% agreement on task fulfillment and at least 90% acceptance of clearly valid alternatives; no invented correction that changes meaning or teaches materially incorrect Dutch. Record denominators and examples rather than presenting these as statistically established reliability. If targets are missed, revise once, retest, and retain human/model-answer feedback as the safe fallback if still inadequate.
- If cloud evaluation is not authorized, use the same calibration task to verify authored rubrics and model answers with the teacher; do not make real provider calls.

**Acceptance:** A reproducible evaluation fixture set, teacher labels and results exist. The selected evaluator is configured only if it meets the pilot thresholds; unresolved severe issues disable automatic evaluation. No LLM-generated score is described as a CEFR level.

#### I3-04 — Author lessons 011–030 and complete the Mid-B1 pilot sequence

**Owner:** Curriculum authoring agent. **Model:** M / high for authoring; H / high for independent linguistic/pedagogical review. **Effort:** 7–12 h. **Dependencies:** I2-07 approved template and I3-01/02 response contracts.

- Author the remaining 20 lessons in small batches of five against the matrix. Reuse and expand the established competency/item registry rather than introducing overlapping synonyms as unrelated review targets.
- Cover listening-first and reading-first genres, varied speakers, different social registers, narrative and opinion tasks, short written messages, and scripted conversation turns. Reuse vocabulary and grammar from earlier rounds in unfamiliar contexts.
- Provide complete answers, accepted alternatives, short explanations, model responses, rubrics, planned review variants and transfer tasks. Decrease default scaffolding gradually. Keep each session feasible in the time budget rather than fitting all possible exercises into a single lesson.
- Generate a coverage and consistency report across all 30 lessons: primary skills, grammar recurrence, lexical targets and reuse, estimated input and output time, modality, and missing references. Run automated validation on each authoring batch and a separate AI quality review before submitting it to the teacher.
- Do not generate final audio for scripts that have not yet been reviewed. Do not change previously approved content merely to enforce uniform wording.

**Acceptance:** Thirty complete cumulative lessons exist; every lesson has valid stable references, at least one independent Apply task, and a clear primary competency. The coverage matrix and modality targets are met or deviations are explicitly documented. All new or changed linguistic content is flagged for human review.

#### I3-05 — Dutch teacher verification of the full curriculum

**Owner:** Human Dutch/NT2 teacher. **Model:** none (optional H / high for packet preparation and issue triage). **Effort:** 5–8 h teacher. **Dependencies:** I3-04; review can proceed batch by batch.

- Review all 20 new lessons, answer keys, exercises, examples, grammar explanations, review variants and model responses. Revisit earlier lessons where changes or later contexts expose inconsistencies.
- Review the full 30-lesson curriculum for progression, meaningful B1 use, recycling, natural language, reasonable lexical load, listening/reading balance, production, scaffolding and task duration.
- Verify that scripted interactions and independent tasks are not treated as evidence of full conversational proficiency. Flag missing transfer opportunities or content that is too advanced, too elementary, or too dependent on English translation.
- Return review records and specific correction suggestions with approval status for each lesson. Approve scripts before final audio generation.

**Acceptance:** Every lesson version and exercise set has a documented teacher review outcome. All blocker/major findings are identified with a clear remediation owner. Approval of the entire curriculum is conditional on I3-06 closure and audio checks.

#### I3-06 — Apply teacher revisions and finalize all audio and approved content

**Owner:** Curriculum authoring/audio agent and Dutch teacher. **Model:** M / high. **Effort:** 3–5 h agent; 1–2 h teacher. **Dependencies:** I3-05, I2-03.

- Revise all flagged scripts, explanations, questions, distractors, answer alternatives, rubrics and sequencing. Escalate substantive pedagogical disagreements to the teacher; document accepted minor deviations.
- Preserve stable IDs, bump affected versions, and re-run all content validation and example fixtures. Check for broken item/competency references and review variants that depend on changed text.
- Generate and package the final audio for newly approved scripts and scripted prompts. Reuse previously approved unchanged assets. The teacher listens to every primary clip and checks modified text and key revisions; fix and regenerate affected audio where necessary.
- Finalize the approval manifest, review history, content hashes and provenance. Produce a final review report with outstanding minor notes and any owner-accepted deviations from the blueprint.

**Acceptance:** All 30 lesson versions and required audio are approved; zero unresolved blocker/major findings. All assets match their transcripts. Production-mode import rejects unapproved or outdated variants. Teacher-requested revisions are traceable from finding to revised version and retest.

#### I3-07 — Integrate and verify the complete pilot build

**Owner:** QA/engineering agent. **Model:** M / high. **Effort:** 2–3 h. **Dependencies:** I3-01–06.

- Run the full suite, automated content validation, and an import/playback smoke test for all 30 lessons. Complete representative end-to-end sessions with speech, typed fallback, scripted dialogue and optional evaluation.
- Test offline operation with networking disabled, disabled evaluator, simulated provider failure, corrupted audio, microphone failure, interrupted recording, resume, old DB migration and export/import. Verify no data or credentials leave the app when evaluation is disabled.
- Measure typical practice duration, launch time, audio behavior and resource consumption on the owner's target environment. Document platform-specific limitations rather than claiming unsupported platforms were tested.
- Prepare a pilot build and concise instructions for the learner. Avoid a public release until the pilot gate is met.

**Increment gate:** All 30 lessons are approved and importable; core speaking/listening/reading/writing paths are usable offline; optional evaluation is either validated and opt-in or explicitly disabled; old progress is intact. Owner agrees the app is ready for the 14-day pilot. No additional feature work before testing the learning loop.

### Increment 4 — Pilot, targeted adjustments and release

**Outcome:** A real learner completes a two-week pilot, the team measures whether the learning loop is sustainable and produces transfer evidence, fixes the most consequential defects, obtains targeted teacher re-approval, and prepares an authorized release. The other 16 lessons remain available for continued use after the pilot.

#### I4-01 — Prepare baseline and follow-up assessment tasks

**Owner:** Curriculum/evaluation agent and Dutch teacher. **Model:** H / high. **Effort:** 2–3 h agent; 0.5–1 h teacher. **Dependencies:** I3-04 competency registry; must finish before pilot starts.

- Author two comparable short assessment forms, separate from the daily lesson sequence. Each includes an unseen listening text, a reading task, an independent spoken explanation, and a short written response. Include one unfamiliar transfer scenario using previously practiced competencies without repeating lesson answers.
- Use an anchored rubric for gist/detail, task fulfillment, connected speech/writing, comprehensibility, relevant vocabulary/grammar and ability to give reasons. Avoid a combined pseudo-CEFR percentage. Measure assistance used and distinguish speaking evidence from transcription accuracy.
- Add a brief delayed-transfer probe using an unfamiliar context at least seven days after initial exposure to selected structures. It can replace an equivalent exercise in an existing lesson, or be a short supplemental task; do not add a new lesson engine.
- Teacher verifies difficulty comparability, language quality, correct keys and fair assessment criteria. Revise as needed before administering the baseline. Keep answer keys hidden until submission.

**Acceptance:** Teacher-approved baseline and follow-up forms and a delayed-transfer probe exist, with comparable rubrics. They can be delivered through existing engines or a simple separate assessment file; no general assessment platform is required.

#### I4-02 — Add a local pilot report and define evaluation criteria

**Owner:** Engineering/analysis agent. **Model:** M / medium. **Effort:** 2–3 h. **Dependencies:** I3-07, I4-01 contract.

- Reuse local attempt and session records to produce a small readable pilot summary or CSV/JSON export. Include active session minutes, phase duration, sessions started/completed, review items served, overdue queue size, new introductions, assistance use, Apply attempts and modality, comprehension results, recurring error tags, and feedback availability.
- Separate exposure, assisted practice, unaided recall and independent application. Distinguish missing data and explicit skips from incorrect answers. Exclude API wait time and idle time from active practice. Do not collect cloud analytics.
- Add a minimal issue-report template recording lesson ID, exercise ID, observed problem, severity and reproduction steps; include a way for the learner to flag a valid answer rejected or incorrect feedback without requiring in-app content editing.
- Capture baseline measures and agreed pilot thresholds (Section 7) before inspecting the final results. Avoid changing thresholds after the fact to declare success.

**Acceptance:** A local report can be reproduced from synthetic and actual local pilot data; totals reconcile with saved attempts and session time; no sensitive data is sent anywhere. The owner has the agreed test criteria before day one.

#### I4-03 — Run the 14-day learner pilot

**Owner:** Learner/product owner. **Model:** none; automated assistance only where already enabled. **Effort:** 4–5 h learner over 14 calendar days, including assessments. **Dependencies:** I3 gate, I4-01, I4-02.

- Complete the baseline before the first lesson, then use the app for about 15 minutes each day. Start from the next unfinished lesson; do not artificially accelerate the queue to complete all 30 lessons in two weeks.
- Complete the delayed-transfer probe and follow-up assessment. Record a short note after each session if something prevented practice, consumed excessive time, felt too easy or difficult, or produced questionable corrections. Distinguish lack of time from app failure.
- Test the offline path on at least two sessions. If optional AI feedback is enabled, note whether its feedback is helpful and whether delays or incorrect corrections discourage speaking.
- Avoid unrelated feature changes during the pilot. Fix a blocking defect only if needed to continue, record the affected version/days, and do not silently combine results from materially different versions.

**Acceptance:** The report includes actual usage, skipped days/activities, observations and assessment evidence, including the delayed transfer task. A missed day is data, not a reason to reset the pilot or fabricate a successful session.

#### I4-04 — Analyze the pilot, adjust app and content, and obtain targeted re-review

**Owner:** Engineering/analysis and curriculum agents; Dutch teacher for changed language and assessment judgments. **Model:** H / high for diagnosis; M / medium or high for focused fixes. **Effort:** 3–6 h agent; 1–2 h teacher. **Dependencies:** I4-03.

- Compare actual results against the pre-agreed thresholds. Inspect where time is spent, review pressure, comprehension without hints, production completion, rejection of valid responses, and ability to use language in new situations. Review baseline/follow-up and delayed-transfer evidence; ask the teacher to review representative samples if the learner consents, or use anonymized excerpts.
- Identify the most consequential two or three bottlenecks. Prioritize data loss, incorrect language/feedback, inability to complete Apply, excessive review load and confusing prompts over cosmetic work. Make narrowly scoped improvements rather than expanding the backlog with untested features.
- Revise lessons, review variants, timing defaults, accepted-answer sets or evaluator prompts based on evidence. Preserve IDs and progress. Obtain targeted teacher approval for every changed linguistic asset, rubric, answer key or audio recording; rerun held-out evaluation when the evaluator changes.
- Run a focused retest of affected lessons and flows. If the main learning loop fails fundamentally, keep the build labeled pilot and record an owner decision about further testing; do not claim a successful B1 outcome. Any larger redesign is a separately approved follow-up, not a hidden fifth increment.

**Acceptance:** Pilot findings, actual metrics, limitations, decisions, prioritized fixes and retest evidence are recorded. Changed content is re-approved; no unresolved blocker/major issues remain. The owner can decide whether to release, continue the pilot, or stop.

#### I4-05 — Final regression, documentation, packaging and authorized release

**Owner:** Engineering/QA agent. **Model:** M / medium. **Effort:** 2–4 h. **Dependencies:** I4-04 and owner release authorization.

- Run full pytest and content validation. Verify migrations and v1/v2/new export round-trips, legacy review parity, offline operation, all approved audio assets, keyboard and theme behavior, and final guided session resumption. Verify the app does not load large optional models during startup.
- Build the package using the existing PyInstaller or approved PySide deployment workflow; ensure read-only curriculum/audio assets are bundled and the existing per-user database remains outside the installation. Test on available platforms and record unavailable platform checks. Do not assert cross-platform packaging success based on one platform.
- Update the active change requests and canonical documentation according to `DEVELOPMENT.md`: product behavior and settings/privacy in `PRODUCT.md`, architecture/migrations/schema/testing/security in `DEVELOPMENT.md`, curriculum structure in `curriculum/README.md`, and concise README changes where needed.
- Follow `AGENTS.md` release authorization, versioning, changelog, tag and archival procedures. Record any release failure and retain backlog/change requests until the release is confirmed. Leave deferred work in the existing backlog, not in this delivered pilot scope.

**Increment gate:** Teacher approvals, regression results, pilot evidence, documented limitations and owner acceptance are complete. Release only with explicit authorization. All four increments are closed or an unresolved issue is explicitly retained as a blocker; no implied follow-up increment.

## 7. Pilot success criteria and decision framework

These are initial product acceptance hypotheses, not evidence that the learner has achieved B1. Confirm or adjust them before the pilot starts. A small single-person study supports a product decision, not a scientific efficacy claim.

| Measure | Initial target | Interpretation |
|---|---|---|
| Session feasibility | Median 12–18 active minutes for completed guided lessons; record the distribution and overruns | A daily habit must be realistic; a single median can hide frequent overruns |
| Habit | At least 12 of 14 days with a guided session attempted, unless external constraints explain missed days | Do not penalize the learner for external commitments |
| Production | Independent Apply attempted in at least 80% of started lessons, with spoken or written responses recorded separately | Protect actual language production from being squeezed out by review or UI friction |
| Comprehension | Record unaided gist/detail accuracy separately from transcript/hint-assisted accuracy; investigate repeated misses or near-ceiling scores | Difficulty calibration, not a pass/fail CEFR percentage |
| Retention | Track unaided scheduled recall, lapses and backlog trend; compare against the existing practice pattern where data is comparable | FSRS retention and application are different outcomes; do not promise exactly 90% observed retention |
| Transfer | Teacher/rubric finds meaningful independent use of selected practiced structures or communicative strategies in unseen tasks after a delay | Compare baseline, follow-up and delayed probe; retain concrete examples, not just a score |
| Feedback quality | If enabled, meets I3-03 calibration criteria and learner can report invalid feedback; no severe unresolved teaching errors | Disable or restrict the evaluator rather than make untrustworthy judgments authoritative |
| Reliability | No unrecoverable loss of attempts, progress or exports; no required network; offline audio works for approved lessons | Non-negotiable |
| Curriculum quality | All 30 lessons and required audio approved by the Dutch teacher; zero open blocker/major review issues | Non-negotiable for release |

Decisions after the pilot:

- **Continue:** Core flow works, daily time and production are sustainable, transfer evidence is encouraging, and reliability/teacher gates pass. Release with documented limits and continue the remaining lessons.
- **Adjust:** The core concept remains promising but one or two identifiable bottlenecks prevent success. Apply targeted I4 fixes and rerun relevant scenarios; do not redesign everything based on a single difficult lesson.
- **Stop or reconsider:** Learner spends most of the time on recognition or typing, cannot reliably fit speaking/writing into the session, or cannot transfer learned constructions despite completing exercises. Reconsider the learning model before authoring a larger curriculum.

## 8. Dependency overview and agent handoff

| Increment | Critical path | Parallel opportunities |
|---|---|---|
| I1 | Baseline → schema/migrations → guided session + first lessons → teacher review/revision → vertical-slice QA | UI/domain implementation and curriculum authoring once schema is stable |
| I2 | Exercise/review contracts → remaining first-ten content → teacher review → revisions/audio → offline QA | Audio pipeline, timing and independent engine implementation; use fixtures to avoid blocking on final content |
| I3 | Speech/evaluator contracts → remaining content → teacher review → revisions/audio → pilot build | Speech recording, optional evaluator, calibration fixtures, and curriculum batches after interfaces are agreed |
| I4 | Assessment/report setup → 14-day learner pilot → targeted fixes/teacher re-review → authorized release | Assessment authoring and reporting can start while I3 finishes; no pilot starts before both are ready |

Suggested agent responsibilities: engineering lead owns schema and migrations; implementation agent owns session/exercise/UI work; curriculum author owns the source YAML and review packets; independent QA/evaluation agent checks code, examples and calibration; human teacher owns linguistic/pedagogical approval; product owner owns scope, privacy decisions, pilot participation and release authorization. These are roles, not a requirement for six parallel agents. One agent can perform several roles, but independent review and human approval must remain distinct.

At the start of each task, give the assigned agent its task ID, this backlog, the relevant repository files, the accepted prior increment state, and any teacher findings that affect the task. At the end, require a short handoff with changed files, test commands/results, acceptance criteria status, unresolved issues, actual effort and next dependency. Stop on a missing dependency or migration/approval blocker; do not fabricate completion.

## 9. Explicit assumptions and verification needs

- This backlog is based on the provided curriculum and product/development documentation, not on a checked-out application or a running build. I1-01 must reconcile proposed tasks with actual code and repository instructions.
- Four increments, 30 lessons, the 3/10/30 content milestones, target timings and coverage matrix are proposed decisions, not prior user requirements beyond the 15-minute format and 3–5 increment limit. They deliberately cap the investment before validation.
- A human NT2 teacher has not yet been engaged; review hours assume a prepared packet and a reasonably available reviewer. Approval is an external dependency, not an AI-agent deliverable that can be simulated.
- Optional cloud evaluation changes the existing offline/privacy promise. Owner approval is required; the default and fallback are offline. Runtime provider credentials, availability, billing, TTS rights, microphone support and local STT feasibility are unverified until implementation.
- The effort budgets are planning estimates, not measured coding performance, external-service costs, or a delivery schedule. Teacher rework beyond the estimates may be necessary. Re-estimate rather than weakening verification to fit a time box.
- The original B1 vocabulary deck remains broader than the pilot and is not assumed to be a complete or validated B1 lexical inventory. Only pilot-linked material is reviewed in this project; do not claim that all 688 existing cards have received teacher approval.
- The official CEFR sources establish the learning outcomes, not the numerical pilot targets, number of lessons or time allocations. Those are design hypotheses to test.

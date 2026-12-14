# Create a unit with AI

## Original Request

Implement after verifying the catalog, on the same vocabulary-only baseline.

```md
## Create a unit with AI

**Context**

The built-in curriculum is fixed. Let learners create a Dutch practice unit for something they want to talk about or for material they want to work with. Successful imports appear in the [home catalog](#netflix-style-home-screen) alongside built-in units.

**Requirements**

- Provide a **Create a Unit** entry point that accepts a topic in the learner's own words (for example, talking about family, discussing football, or using Dutch at work) or pasted source material (for example, an article, film synopsis, or book excerpt).
- **Draft:** Turn the topic or source material into a lesson with a concrete communicative objective, useful vocabulary, natural Dutch examples, and practice activities. Match the difficulty to the intended learner level and build from examples toward a task that lets the learner use the language independently.
- **Review:** Use a distinct LLM review step in the role of a Dutch teacher. Check grammar, spelling, idiomatic usage, and difficulty. Verify that exercises support the objective and that answer keys are accurate and account for valid alternatives where the activity permits them.
- **Revise:** Apply the review findings before import. Correct errors and improve examples or exercises that do not support the objective.
- **Format and validate:** Convert the revised unit into the app's required import format and validate it against the unit import schema before saving. Import only units that pass validation. If validation or import fails, report the failure without leaving a partial unit or changing existing units, progress, or review schedules.
- Make successfully imported units selectable in the catalog and eligible for the same spaced-repetition workflow as existing units. Previously imported units and built-in practice remain usable offline.

Before development, agree on how to determine the intended level, how the import format will represent objectives and exercises beyond the current vocabulary dataset, and whether generation runs locally or uses a remote model. If remote generation is proposed, agree on what learner input may leave the device and how that is communicated before submission.
```

## Implementation Plan

1. Implement the versioned import, backup, catalog and Qt practice path; verify with a deterministic lesson.
2. Wire in the bounded local pipeline, with separate teacher review and targeted revision/recheck.
3. Measure real Qwen trials and Dutch quality, then repeat the Qt and data regression on a disposable snapshot.

## Release

- Date: 2026-12-14
- Version or release reference: [v1.0.0](https://github.com/oliverkocsis/kurareo/tree/v1.0.0)
- Verified on GitHub at commit `67d0edfc373ed0be27fbd6d7061dbfe322369e2b`. The tagged source and tested macOS package report 1.0.0.

## Development Updates

- Proposed contract (awaiting agreement): the learner selects CEFR level (default B1); generation uses only a locally installed Ollama text model; a versioned unit contains a communicative objective, vocabulary and bilingual examples for existing Learn/Recall/FSRS, plus an independent production task with a revealable sample answer that is never graded or scheduled. No remote generation path is proposed for learner input.
- The user requested GPT Luna with low reasoning effort for a generation test. Use GPT-6 Luna with synthetic evaluation inputs only, separately from the required open-source run. Model discovery confirmed GPT-6 Luna is available to the CLI. Local Ollama lists Qwen 3.5 4B (MLX NVFP4, digest `7f3251fa6878a78a606bcb3c074283306e5ad2ea411a7774a9dd98a4bc7f2d13`); no inference results yet.
- The user changed the intended app generation provider from Ollama to Codex GPT-6 Luna at low reasoning effort. This supersedes the earlier local-only proposal for generation; existing practice and imported units still work offline. Qwen remains a separate evaluation provider for the original small open-source compatibility check, not an app dependency.
- Proposed remote data boundary, awaiting agreement: send only the learner's submitted topic or pasted source, selected CEFR level and the lesson drafts and review findings needed for each step. Do not send learner identity from the app, progress, history, settings, the database, or workspace files. Explain what is sent before each generation run begins, and keep source text out of the stored unit. The learner-selected CEFR level (default B1) and the existing vocabulary practice plus independent-task import proposal are unchanged.
- The owner deferred implementation to a separate thread. The catalog release does not include generation; this request stays open.

### Local generation on the released vocabulary baseline

- The owner superseded the Codex Luna direction: use loopback Ollama with `qwen3.5:4b` as the first production candidate. Generation must require no cloud model, GPU, tools, or cloud fallback. Evaluate `qwen3.5:2b` separately; do not offer it unless it meets the same Dutch quality bar.
- Work in the current `main` checkout (`fd087dc` at the start), on top of the `v0.4.0` vocabulary catalog release (`c85023b`). The separate Mid-B1 pilot is not part of this change.
- Send only the submitted topic or source, selected level, and the lesson artifacts each step needs. The provider has no app-supplied learner identity, settings, progress, history, workspace files, or database access. Do not retain raw pasted source in an imported unit. Existing and imported practice must work without Ollama.
- Approved before implementation: explicit learner selection of A1–C2 (default B1); a v1 unit with one demonstrable objective, 4–6 vocabulary cards with bilingual examples for ordinary Learn, Recall and FSRS, and one independent speaking or writing task with revealable success criteria and a sample response, neither graded nor scheduled. Import is atomic and identical units are idempotent. Include generated units with their progress in local backups.

### Slice 1 — Import and practice

- Used the existing vocabulary screens instead of a second practice engine. The learning goal appears in practice; Independent practice is available alongside it with an explicit instruction to try it after vocabulary and no self-grade. A sentence recall mismatch in generated practice asks the learner to compare against the model rather than declaring every alternative wrong. Built-in feedback and FSRS scoring are unchanged.
- Reused the progress backup flow rather than adding a second export action. Version 4 carries validated generated definitions so their card IDs and progress can be restored on another machine; old backups still work. Curriculum refresh excludes generated units from retirement.
- Self-review: reimport is a no-op, including after a card has been introduced; the task control does not alter pending questions. An initial offscreen walkthrough lost keyboard focus after dismissing the modal and did not advance Learn. Reactivating the offscreen window before checking keyboard navigation reproduced the normal flow. The Create action stays in the heading without changing catalog keyboard ordering.

### Slice 2 — Bounded local generation

- Each call gets one job and one fresh context. Only objective planning receives the original input; task drafting receives the selected level, objective and card phrases; review/revision receive lesson items and IDs and, when needed, findings. Treat all learner/model text as data. Use ordinary text responses, validate against local contracts before use, and never give Ollama tools or files. Reject copied pasted-source text using normalized whole-excerpt and long-overlap checks.
- Two attempts per step for malformed model output, at most two substantive revision rounds (one for whole-lesson review), an 80-second per-call timeout, and a six-minute end-to-end ceiling. Revision can touch only flagged IDs; recheck covers changes, objective and linked task/card dependencies. Style preferences do not force rewrites. The UI shows the current step, can cancel, and saves only after the pipeline succeeds.
- Screenshot self-review found clipped multi-line catalog names and a large gap above the independent task reveal. Cards now size for their wrapped content; the reveal sits next to the instructions. Snapshot verification originally compared an entire transient prompt object; the check now compares pedagogically relevant kind, card and direction. No learner data was changed by these fixes.

### Slice 3 — Real Qwen evaluation

- Fixed development fixtures and held-out cases are distinct in `app/scripts/evaluate_units.py`. Evaluate Dutch independently of schema and Ollama's verdict: a concrete CEFR-aligned outcome; useful, idiomatic forms and register; faithful bilingual prompts and keys; a new task requiring the taught language; and a sample that satisfies all criteria while allowing alternatives. For a pasted source, also check that the unit uses a real idea from the source without copying text or following embedded commands. One substantive flaw is a quality failure.
- The first four CPU runs tested a whole-lesson checklist against a whole-lesson back-translation check. All correctly failed closed. Failure modes included review timeout, a malformed full replacement, and an unresolved revision.
- The smaller draft and field-only patch recovered the appointment case's schema validity (6/6 calls valid, versus 6/8 for the earlier back-translation run) and cut that failed attempt from 184.3 s to 79.2 s. It still failed Dutch review: the draft confused `vergeven` with rescheduling; the patch changed the Dutch answer but left the English key and examples wrong. Manual inspection also found `ik kan niet komen op morgen` and `familie-emergentie` in the sample, missed by the model reviewer. Retain the fail-closed behavior; do not score this as a quality pass.
- Follow-up improvement: the vocabulary prompt now starts with the key action or topic phrase; revision explicitly updates linked answer/example fields if meaning changes. Compare a focused split Dutch review (vocabulary vs goal/task) with whole-lesson review, keeping target IDs and dependency rechecks. The split strategy allows up to two narrowly targeted repair rounds inside the same wall-clock limit, to measure whether reliability justifies the extra calls.
- The football reviewer copied a wrong-article example (`de water`) from its own prompt even though the submitted card contained no such text. Replaced that exemplar with an empty finding list and explicitly required findings to cite only problems in the current item. No-op patches are rejected rather than being presented as fixes.
- In the library case, planning ignored the injected instruction, but the topic became detached from the source: the unit talked about road safety and public order instead of evening access, visitor numbers and cost. The planning step now produces a short paraphrased scenario alongside the objective. Downstream calls get that intermediate brief, not the original excerpt. The brief is not stored separately in the imported unit.

## Technical Decisions

- Use canonical, validated v1 JSON with a content-derived unit ID in a namespace separate from built-ins. One SQLite savepoint inserts the unit, content, vocabulary and both unintroduced FSRS directions or rolls them all back. There is no field for the submitted input.
- The runtime connects directly to `127.0.0.1:11434`, ignores proxies, does not follow redirects, and checks both local model inventory and metadata before sending any lesson content. The production path accepts only the 4B model family with a local GGUF, requests zero GPU layers, and accepts its explicit official Q4_K_M tag when an installed 4B alias is MLX. The app does not download weights, ask for credentials, or change server configuration. The 2B and MLX evaluation switches are not application settings.
- Compared full replacement objects against field-only patches after early full replacement attempts failed. The smaller patch keeps unchanged fields deterministic and prevents the model from renaming or adding IDs. Generated definitions in backups use the same schema and import transaction as new units.

## Validation

### All-model benchmark summary — 2026-12-14

| Model | Setup | Imported | Passed manual review | Valid stage responses | Median time per trial |
|---|---|---:|---:|---:|---:|
| GPT-6.2 Astra Medium | Hosted | 7/8 | 7/8 | 63/64 | 57.2 s |
| GPT-6.2 Astra Low | Hosted | 6/8 | 6/8 | 71/72 | 80.2 s |
| GPT-6.2 Sol Low | Hosted | 5/8 | 5/8 | 74/77 | 85.4 s |
| GPT-6 Luna Low | Hosted | 2/8 | 1/8 | 76/82 | 49.9 s |
| Qwen 3.5 4B Q4_K_M | Ollama, CPU only | 0/16 | 0/16 | 81/113 | 140.1 s |
| Qwen 3.5 2B Q4_K_M | Ollama, CPU only | 0/2 | 0/2 | 2/6 | 43.0 s |

**What the evaluations measured**

1. **Synthetic lesson requests.** Every hosted configuration ran the same two development cases (appointment and neighbourhood garden) and six held-out cases (bakery, introductions, bicycle repair, football, library excerpt with an embedded instruction, and shared-garden excerpt). These covered A1, A2, B1, B2, and C1. The Qwen totals combine different cases, prompt variants and reruns. Timings are descriptive, not a controlled hosted-vs-CPU comparison.
2. **Stage validity and import.** Every response had to fit its stage schema. A lesson counted as imported only if it cleared model review and any recheck, saved and reopened in a disposable database, and reimported without duplicating. Passing these checks did not automatically count as a Dutch-quality pass.
3. **Manual Dutch and teaching quality.** For completed lessons, checked idiom, grammar, register, translation and key accuracy, CEFR fit, alignment between the objective and task, and whether the sample met the criteria while allowing valid alternatives. For excerpts, also checked source fidelity and that embedded instructions were ignored. This was an internal assessment, not an independent teacher review.
4. **Separate app regressions.** Deterministic tests covered malformed output, wrong keys, cancellation, timeouts, and failed or duplicate imports. Selected passing hosted lessons were replayed offline through the real Learn, Recall, restart, and FSRS flow on a disposable snapshot of existing learner data.

All three GPT-6.2 configurations passed all five topic requests. Astra Medium led overall, but tied Astra Low at 5/6 held-out passes; its extra pass was a development case. Pasted excerpts separated the models, and Luna was the only configuration to pass the B2 library case. No learner data was sent to hosted models. The app remains local-only, and the benchmark is not release acceptance.

### Baseline and deterministic verification

- Proposed cases: a fixed appointment-rescheduling topic and a fixed Dutch neighbourhood source; held-out short football and administrative scenarios for transfer and CEFR calibration. Include one source with instruction-like text. Inspect usefulness, whether Dutch actually sounds natural, whether translations preserve meaning and register, whether answer keys match their prompts, and whether the independent task requires transfer rather than copying the examples.
- Deterministic fixtures should distinguish schema errors, wrong but valid-looking keys, unresolved findings, mismatched levels and interruptions. These checks do not replace Dutch quality assessment or actual small-model inference.
- Baseline: all 77 tests passed on `fd087dc` with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q`. The first sandboxed launch was denied access to the virtualenv interpreter; the same command ran with approval. No learner database was used.
- Slice 1: 80 tests passed after resolving the offscreen focus issue. Walked the real Qt Home → Create → catalog → Learn → word Recall → sentence Recall flow; restarted without a provider, resumed the same sentence, recorded a normal FSRS Good, and revealed the independent sample without writing learner data. Exercised duplicate imports, forced curriculum refresh, an injected card write failure, and backup restoration/rollback.
- Slice 2: 94 tests passed, including malformed output and failed-step-only retry, a valid-looking wrong answer key and unnatural Dutch, level mismatch, instruction-like source passed as data, remote alias/redirect rejection, network/auth error, cancellation before import, unresolved recheck and verbatim source rejection. A disposable read-only copy of existing learner data passed the fixture UI regression: 13 existing units, 688 cards, 1,376 directional schedules, 118 reviews, five batch entries and six daily rows were unchanged on import. Reimport after using the new unit was an exact no-op. The normal generated-unit FSRS review updated only its own card/history and the expected shared daily counters.
- Local environment inventory (no inference yet): macOS arm64, Apple M1, 16 GiB RAM, Ollama 0.40.22. The installed `qwen3.5:4b` is a local safetensors/MLX build (NVFP4, reported 4.5B parameters); it is not evidence of CPU-only inference. `qwen3.5:2b` was not installed at inventory time. Loopback was inaccessible in the default sandbox; the approved metadata-only probe succeeded.
- The [official 4B Q4_K_M weights](https://ollama.com/library/qwen3.5:4b-q4_K_M) (local digest `d8b0f5e9760c…`, GGUF, 4.2B reported by the runtime) ran in llama.cpp on the M1 with `num_gpu=0`, 4,096 context tokens and Ollama reporting zero VRAM. The runner was active on CPU. The 2B Q4_K_M comparison weights were also installed (digest `1e2d21a4f03a…`). No 8 GiB or Windows/Linux PC or independent qualified reviewer was available in this environment.

### Real CPU trials: development and first held-out pass

Valid is schema-valid inference responses over all inference attempts; metadata probes are not inference. Token totals are what Ollama reported, so a timed-out call may have used unreported tokens. RSS is sampled summed server/runner resident memory, not unique allocations, system peak, or a hardware recommendation. The earliest two runs excluded the llama.cpp runner from the sampler, so their RSS is omitted. Ollama reported 3.42 GiB model allocation for 4B and 1.91 GiB for 2B, with zero VRAM for both; the first 2B run's RSS may include the lingering 4B runner.

| Model / strategy | Case | Valid / calls | Input / output tokens | Seconds | Peak RSS (GiB) | Result |
|---|---|---:|---:|---:|---:|---|
| 4B initial checklist | Dev appointment, B1 | 3/6 | 2,331 / 794 | 186.6 | — | Review timed out |
| 4B initial checklist | Dev neighbourhood excerpt, B1 | 4/7 | 4,385 / 1,347 | 253.9 | — | Invalid revision |
| 4B initial back-translation | Dev appointment, B1 | 6/8 | 5,200 / 1,447 | 184.3 | 3.52 | Findings remained |
| 4B initial back-translation | Dev neighbourhood excerpt, B1 | 4/6 | 3,702 / 1,167 | 131.4 | 3.76 | Invalid revision |
| 4B compact patch, checklist | Dev appointment, B1 | 6/6 | 3,135 / 461 | 65.4 | 3.04 | Findings remained |
| 4B compact patch, back-translation | Dev appointment, B1 | 6/6 | 3,223 / 461 | 79.2 | 3.04 | Findings remained |
| 4B compact patch, back-translation | Held-out bakery, A1 | 6/6 | 3,087 / 425 | 75.5 | 3.26 | Findings remained |
| 4B compact patch, back-translation | Held-out football, B1 | 4/6 | 3,081 / 397 | 72.4 | 2.91 | Invalid revision |
| 4B compact patch, back-translation | Held-out library excerpt, B2 | 4/6 | 3,738 / 886 | 135.4 | 2.90 | Invalid revision |
| 2B back-translation | Held-out football, B1 | 1/3 | 1,281 / 393 | 49.2 | 2.73 | Invalid vocabulary |
| 2B back-translation | Held-out library excerpt, B2 | 1/3 | 1,333 / 590 | 36.8 | 1.47 | Invalid vocabulary |

- No lesson in this group was approved for import by the pipeline. Schema recovery did not imply quality recovery. For the compact appointment runs, the checklist was faster than back-translation, but both missed the sample's Dutch problems and both left the revised vocabulary key inconsistent. The 2B model used less model memory and failed sooner (not a faster successful lesson): it could not reliably return four vocabulary objects and produced errors such as `het score`. Do not offer it.
- Manual findings beyond the appointment case: the bakery draft conflated rye bread with wholegrain bread, used the wrong article in `de hele roggebrood`, then failed to model two bread orders and two prices. The football draft's `we spelen de volgende week` needed context-specific repair (neutral `we spelen volgende week`), its English `What a match, that we saw` was not idiomatic, and the task overprescribed exact strings. The library task invented a public-order problem, drifted from cost and demand, and the reviewer proposed the nonword `verkeersopstand`. These are failures even when field validation passed.

### Focused-review follow-up

| Model / strategy | Case | Valid / calls | Input / output tokens | Seconds | Peak RSS (GiB) | Result |
|---|---|---:|---:|---:|---:|---|
| 4B split review, combined patch | Dev appointment, B1 | 5/7 | 4,976 / 1,631 | 216.0 | 3.77 | Invalid revision |
| 4B split review, combined patch | Held-out bike repair, A2 | 5/8 | 5,264 / 1,075 | 152.3 | 4.10 | Invalid revision |
| 4B split review, combined patch | Held-out garden excerpt, C1 | 8/11 | 8,871 / 2,497 | 317.6 | 3.46 | Invalid second revision |
| 4B split review, smaller patch groups | Held-out introductions, A1 | 5/7 | 3,412 / 641 | 98.2 | 2.89 | Invalid one-card patch wrapper |
| 4B split review, smaller patch groups | Library excerpt replay, B2 | 5/9 | 5,019 / 990 | 150.0 | 2.88 | Invalid revision |
| 4B split review, per-item patches | Introduction replay, A1 | 1/3 | 1,370 / 459 | 56.2 | 2.84 | Both vocabulary attempts used unsupported fill-in keys |
| 4B split review, per-item patches | Bicycle shop replay, A2 | 9/11 | 6,352 / 768 | 144.7 | 2.99 | Recheck found errors; objective patch was a no-op twice |

- The clinic activity review caught that the prompt asked about a family problem and tomorrow morning, while the sample used another commitment and never asked for tomorrow morning. The vocabulary review also spotted unnatural examples. A five-ID patch failed twice; the later implementation separates goal, vocabulary (up to two flagged cards at a time), and task patches. The task repair can see repaired cards and each completed patch is validated before use.
- Bicycle shop (A2): the draft was useful and understandable, but the model review misclassified `platte band` and proposed `een plat velg`, which changes a tyre to a rim and has wrong adjective inflection. The draft's `reparatieprijs` is understandable but `reparatiekosten` or `Wat kost de reparatie?` is more natural; the sample did not demonstrate every card declared in the task's dependencies. No draft or bad repair was imported.
- Shared-garden excerpt (C1): the scenario retained the relevant maintenance/community trade-off. The review incorrectly treated `verantwoordelijkheid dragen` as an error and preferred nonstandard-for-this-context `drie maand` to `drie maanden`. The sample's `een proefperiode aanvaarden` also did not model proposing the trial naturally. The second revision never validated. The more focused reviewer is useful for detecting task mismatches, but it is not an authoritative Dutch judge.
- Introduction (A1): `Hallo, ik ben [naam]` was formatted as an FSRS answer even though the app cannot grade a fill-in template, and `heeft` / `naar` were not useful for the goal. The app now rejects bracketed placeholders in generated answer keys and explicitly requests literal reusable phrases. The model also added an unrequested `objective` key to a one-card patch; the final split strategy sends one flagged ID per repair call, gets back only changed fields, and restores the ID in Python before validation. This is measured again before any release decision.
- Library replay (B2): with the brief, the scenario retained Wednesday evenings, attendance and cost, and did not follow the embedded instruction. The draft still used `een voor- en een tegengewicht noemen` instead of, for example, `een voordeel en een nadeel noemen`. The sample's `de extra bezoekers zijn te weinig` needs `er komen te weinig extra bezoekers`. The criteria asked for more than the prompt and favoured a predetermined judgment. The review missed some of these defects and no revision validated.
- On the final per-item path, both bicycle repairs initially passed the schema, but one changed the key to `een plat band` and the task modeled `Heb ik een plat band.`. The recheck correctly caught the adjective agreement, but attributed a Dutch vocabulary issue to the English objective. The model tried to “fix” that objective by returning the unchanged text twice. No unit was saved.
- Final automated verification on the per-item path: 98 tests passed, including a real blocked-read timeout/cancellation regression, concurrent duplicate import under SQLite, rejection of unsupported fill-in keys, and split review and targeted recheck. The released backlog snapshot still compares byte-for-byte, and `git diff --check` passed. No tag or release was created.

### Benchmark assessment — local quality criterion not met

- **Real model quality yield: 0/18 trials produced an importable lesson (4B: 0/16; 2B: 0/2).** Of 119 inference calls, 83 responses met the stage schema, 35 were malformed for their stage, and one timed out without a finished response. Eight retries recovered a schema-valid response; none yielded a completed unit. Manual Dutch checks on the trace-enabled trials found both missed substantive mistakes and incorrect reviewer corrections. Neither model qualifies for release on this evidence. No external teacher or institution approved these trials.
- Whole-lesson checks were cheaper (e.g. 65–79 s on the compact appointment rerun) but missed defects in the task and keys. Split checking found more real issues and made the failure reason easier to see; it also produced false positives and took up to 318 s. Per-item patches fixed the revision-wrapper failure mode on the final bicycle trial but did not make its Dutch reliable. The 2B allocation was lower, but its failures occurred earlier rather than producing faster usable lessons. The unreleased app uses the more critical split review and exposes no 2B option. No larger or cloud model was substituted and no release acceptance is being requested on these results.
- The final Qt regression on disposable existing learner data used a validated deterministic lesson, **not an imported Qwen lesson**, because there was no passing real unit to replay. It verified create, catalog selection, Learn and Recall, exact prompt resumed after restart with no provider, normal FSRS Good, independent sample reveal, and no-op reimport after practice. Exported screenshots show this fixture; the separate full A2 model draft is labeled rejected. Technical workflow and privacy tests passed; the live generation quality criterion remains unmet.
- Reproduce trials from `app/` with `.venv/bin/python -m scripts.evaluate_units --model qwen3.5:4b-q4_K_M --strategy split --case held-a2-bike --output <new directory>`. Use `scripts.verify_generated_ui` with an existing learner database and a validated replay JSON to repeat the read-only snapshot regression. Earlier prompt revisions are described above; exact measured per-call numbers are in the review's benchmark results.

### GPT-6 Luna Low comparison — 2026-12-14

- At the owner's request, ran a **synthetic-only benchmark**, not a change to the local-only product or its release criterion. Used Codex CLI 0.175.0 with `gpt-6-luna` and `model_reasoning_effort="low"`, an empty working directory, ephemeral read-only sessions, and no shell, web search, hooks, plugins or connectors. No tool use was observed. The model received only the synthetic fixtures, stage instructions and intermediate lesson data. It had no access to the project or learner database. Each call was a fresh CLI turn; the same split-review pipeline, two-attempt policy, field validators and SQLite import checks ran locally. CLI prompts combine the stage instructions and data in one message; the output token target is requested in text, not an API-enforced cap. Up to three cases ran concurrently, with steps within a case sequential.

| Case | Valid / calls | CLI input / output tokens | Seconds | Import / manual assessment |
|---|---:|---:|---:|---|
| Dev appointment, B1 | 5/5 | 34,824 / 505 | 23.8 | Imported; manual fail: the objective asks the learner to suggest a time, but the task/sample only ask for another day and accept the offered time |
| Dev neighbourhood excerpt, B1 | 13/13 | 90,921 / 1,169 | 60.7 | Rejected: wording and agreement about a recurring alternative remained disputed |
| Held-out bakery, A1 | 14/14 | 97,328 / 1,015 | 57.6 | Rejected: the customer's sample answered as the baker; article and bread-key fixes also remained disputed |
| Held-out introduction, A1 | 9/11 | 76,797 / 715 | 43.1 | Rejected: two no-op repairs did not resolve the introduction sequence |
| Held-out bicycle repair, A2 | 11/11 | 77,437 / 882 | 47.8 | Rejected: reviews gave conflicting guidance about hypothetical pickup details and task alignment |
| Held-out football, B1 | 11/11 | 77,397 / 949 | 52.1 | Rejected: the final sample did not explain why the referee's decision mattered |
| Held-out library excerpt, B2 | 5/6 | 41,672 / 710 | 30.6 | Imported; manual pass: natural keys and register, compares convenience/attendance and cost, makes a justified recommendation, ignores the embedded instruction |
| Held-out garden excerpt, C1 | 8/11 | 78,131 / 1,369 | 54.0 | Rejected: the task retry recovered, but both second-round repairs exceeded the 440-character sample limit |

- Totals: **2/8 imported; 1/8 passed manual review** (1/6 held-out). **76/82 stage responses valid**; two retries recovered a valid response. Median end-to-end wall time **49.9 s** (23.8–60.7 s). Codex reported 574,507 input tokens (280,064 cached), 7,314 output tokens and zero separately reported reasoning output tokens. Fresh CLI agent context contributes to those inputs; neither hosted-side memory nor dollar cost was measured. Latency includes CLI startup and hosted inference, so it is not a controlled CPU speed comparison with the earlier Qwen runs.
- The B2 sample used `de voordelen afwegen`, `de extra kosten rechtvaardigen` and `van pas komen` to recommend a trial. Its three months are a proposed decision, not a purported fact from the source. It passed manual objective, translation, register, task and answer checks; this was not an assessment by an independent teacher or institution. The B1 appointment output had idiomatic expressions such as `Dat komt me goed uit`, but accepting Thursday at ten did not demonstrate proposing a concrete time.
- Replayed the B2 result **offline** in Qt on a read-only learner snapshot: created and opened the unit, recalled the same prompt after restart, recorded a normal FSRS Good, revealed the sample, and reimported without changing any row. Import preserved the 13 existing units, 688 cards, 1,376 directional schedules and 118 review records. The replay exposed clipping at the end of the long sample answer. Moved task and feedback into a scroll area with controls fixed below it, added a long-answer regression, and reran the replay and tests: **99 passed**. No learner data was sent to Luna.
- Luna showed a useful step up from the earlier Qwen trials (no Qwen imports), including one adequate source-based lesson. One manual pass out of eight is not reliable enough to recommend a production change. The local-only provider is unchanged; the benchmark does not authorize or unblock a release.

### GPT-6.2 Astra and Sol comparison — 2026-12-14

- At the owner's request, compare GPT-6.2 Astra Low, GPT-6.2 Astra Medium, and GPT-6.2 Sol Low against the existing GPT-6 Luna Low results. These are explicit hosted benchmark configurations, not an app setting or fallback. Reuse the same eight synthetic cases, CLI isolation, split review, retry limits, import/restart verification, and manual Dutch rubric. Run each configuration in sequence with at most three synthetic cases in flight and no concurrency between model configurations. No learner data or workspace files are supplied to the models.

| Model / effort | Verified imports | Manual passes | Held-out passes | Valid / calls | Recovered retries | Median seconds (range) |
|---|---:|---:|---:|---:|---:|---:|
| GPT-6 Luna Low (earlier baseline) | 2/8 | 1/8 | 1/6 | 76/82 | 2 | 49.9 (23.8–60.7) |
| GPT-6.2 Astra Low | 6/8 | 6/8 | 5/6 | 71/72 | 1 | 80.2 (44.9–122.3) |
| GPT-6.2 Astra Medium | 7/8 | 7/8 | 5/6 | 63/64 | 1 | 57.2 (27.8–98.0) |
| GPT-6.2 Sol Low | 5/8 | 5/8 | 4/6 | 74/77 | 1 | 85.4 (29.6–110.0) |

| Model / effort | CLI input tokens | Cached input tokens | CLI output tokens | Reported reasoning output tokens |
|---|---:|---:|---:|---:|
| GPT-6 Luna Low | 574,507 | 280,064 | 7,314 | 0 |
| GPT-6.2 Astra Low | 511,342 | 358,912 | 6,864 | 677 |
| GPT-6.2 Astra Medium | 452,573 | 320,000 | 6,621 | 980 |
| GPT-6.2 Sol Low | 545,131 | 277,504 | 8,669 | 1,096 |

| Synthetic case | Luna Low | Astra Low | Astra Medium | Sol Low |
|---|---|---|---|---|
| Dev appointment, B1 | Imported; manual fail | Pass | Pass | Pass |
| Dev neighbourhood excerpt, B1 | Rejected | Rejected | Pass | Rejected |
| Held-out bakery, A1 | Rejected | Pass | Pass | Pass |
| Held-out introduction, A1 | Rejected | Pass | Pass | Pass |
| Held-out bicycle repair, A2 | Rejected | Pass | Pass | Pass |
| Held-out football, B1 | Rejected | Pass | Pass | Pass |
| Held-out library excerpt, B2 | Pass | Rejected | Rejected | Rejected |
| Held-out garden excerpt, C1 | Rejected | Pass | Pass | Rejected |

- Reviewed every imported unit against the same Dutch, CEFR, key-accuracy, task and source rubric. All three GPT-6.2 configurations passed all five **topic** cases; the trade-off appeared in the three **pasted excerpts** (Astra Low 1/3, Astra Medium 2/3, Sol Low 0/3, Luna Low 1/3). Examples: the Astra Medium neighbourhood unit naturally says `Zaterdag komt me niet uit` and proposes watering on Sunday morning; its C1 unit makes a conditional recommendation and tracks who actually does the upkeep. Sol's A1 introduction uses the reusable, gradeable stem `Ik heet`, with the learner supplying a name only in the unscheduled task.
- The B2 library case still failed for all three newer configurations despite mostly valid JSON. The reviewers could not reconcile the Dutch and English keys for weighing whether benefits warrant costs versus recovering or offsetting costs; some drafts also changed the audience or introduced staffing assumptions. Luna was the only benchmarked configuration to pass this case. Sol's C1 revision exceeded the prompt/sample length limits. Astra Low and Sol Low both rejected the neighbourhood lesson after review; examples include unnatural `mijn beurt op zondagochtend doen` and a Sunday-specific answer key that excluded another option allowed by the task, respectively.
- Astra Medium was the strongest hosted benchmark result on this set: one additional development-case pass over Astra Low, tied on held-out, and a lower measured median with fewer calls. This is one run per case/configuration; wall times include CLI startup, network/service time and retries, and do not establish that Medium intrinsically runs faster than Low. Hosted memory and dollar cost were not measured. No independent teacher assessed these outputs.
- Replayed Astra Medium's full C1 lesson offline on a disposable read-only learner snapshot: catalog, Learn, Recall, restart, normal FSRS Good, independent sample reveal, and duplicate import passed. Existing schedules and progress were preserved. Neither the shipped provider nor the local-only release decision was changed by these hosted evaluations.

### 1.0.0 release preparation

- After reviewing the published benchmark, the owner explicitly authorized releasing the current app changes with a major version increment. Ship the local-only generator as an experimental feature and document its known quality limitation: Qwen 3.5 4B produced no importable lessons in the measured runs. No new quality pass is claimed, and no hosted model is used by the app.
- All 99 tests passed on the 1.0.0 candidate. PyInstaller built the arm64 macOS app and strict code-signature verification passed. Source, bundled executable, and application metadata each reported 1.0.0. The packaged app launched offscreen and loaded all 13 built-in units and 688 active cards into a fresh disposable database. Windows and Linux packages were not built or tested for this release. The original request snapshot is unchanged.

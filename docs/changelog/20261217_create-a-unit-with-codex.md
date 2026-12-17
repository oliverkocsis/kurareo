# Create a Unit with Codex

## Original Request

The owner redirected the planned paid beta to use the learner’s existing ChatGPT subscription through a separately installed Codex CLI. The paid-beta backlog item is preserved below for context.

```md
# Paid AI unit generation

## Launch an automated paid beta for Create a Unit

**Context**

Daily Dutch already imports units atomically into normal practice, but the experimental local generator produced no importable lessons in the Qwen 4B benchmark. In the [hosted comparison](../ai-unit-generation-benchmarks.md), Terra Medium passed manual review on 7 of 8 attempts; Terra Low imported all 8 but passed manual review on only 6. The beta is for early adopters who accept that AI-generated lessons can contain mistakes. It must not depend on per-lesson human approval or a large curated library. Future teacher review and examples of good and bad generations are follow-up work, not launch dependencies.

**Requirements**

- Start with ordinary topic requests. Let learners choose the CEFR level and generate vocabulary, examples, and an independent task within the existing unit format. Keep pasted excerpts out of the initial beta until source fidelity is demonstrated separately.
- Benchmark two compact hosted workflows on the same 40–60 fresh synthetic requests: Terra Medium for drafting and a separate review, and Terra Low for drafting with Terra Medium for review and repair. Keep a held-out split and measure usable-unit rate, substantive errors that pass review, latency, and total model spend per usable unit, including failed attempts. Choose the lowest-cost workflow that meets the agreed beta quality and reliability targets. Use Terra Medium as the starting baseline, not a predetermined winner.
- Aim for one structured draft and one separate review on the normal path. Prioritize wrong Dutch or translations, ambiguous graded keys, and tasks that do not meet their goal; do not retry for style alone. Allow at most one targeted repair and one recheck. Bound time, tokens, and spend per request; use US$0.05 in inference as the initial budget to validate, not as the learner price.
- Make this a paid, explicitly opted-in feature. Before submission, disclose that the prompt goes to the hosted provider and that generated lessons may contain mistakes. Send only the submission, level, and necessary lesson artifacts; keep learner history, progress, and the database local. Keep provider credentials on the server. Built-in and saved practice must continue to work offline.
- Validate before using the existing atomic, idempotent importer. Cancelled, failed, or rejected generation saves no unit and consumes no learner credit. A retry or duplicate submission must not cause a second charge. Show a useful failure message and give learners a way to report mistakes in saved AI units.
```

## Implementation Plan

Connect Create a Unit to the installed Codex CLI. Use the existing lesson format and import path, with a topic-only form, one structured Terra Medium draft, and a fresh Terra Medium review. Allow at most one targeted repair and one recheck. Keep normal practice, storage, and saved units local and independent of Codex.

## Development Updates

- 2026-12-14: The owner requested installed Codex CLI using the learner’s existing subscription, Terra Medium for drafting and separate review to start, and no paid opt-in. This supersedes app billing, credits, API credentials, the dollar inference budget, and the requirement to choose between two model workflows before trying the first integration. The app must not fall back to API-key billing. Disclose hosted processing in the Create a Unit form without adding a separate enrollment or consent flow.
- 2026-12-17: The owner accepted the implementation for release. Synchronized the product and technical documentation and set the release candidate version to 1.1.0.

## Technical Decisions

- Require the separately installed Codex executable and a ChatGPT CLI login. Local discovery uses the app's executable search path, with common macOS install locations for Finder launches. Codex manages its own credentials; the app checks the login type and neither supplies nor inherits an API key for inference.
- Use separate ephemeral `codex exec` turns in empty directories with read-only execution and tools disabled. The normal path uses two turns, with at most one patch and full recheck when substantive issues are found. Time, captured output size and call count are bounded. The CLI receives a requested output length, not an API-enforced token cap. No tool event or unsuccessful turn is accepted as a lesson response.
- Reuse the current validation and atomic SQLite importer. No database or export migration is needed. The Ollama transport remains available to the historical evaluation script, not as a fallback in the app. A saved AI unit offers a link to report a mistake; it does not send anything automatically.

## Validation

- Baseline: 99 tests passed. Candidate: 107 tests passed and `git diff --check` passed. The candidate suite covers the normal two-turn flow, one repair and recheck, API-key login rejection, missing CLI, rejection of tool output, cancellation, and the existing import and practice regressions.
- The first live synthetic runs exposed an untyped startup warning from Codex CLI 0.175.0. No unit was saved. Disabled that startup warning per invocation and reran the same A2 bicycle repair smoke test with the installed ChatGPT-signed-in CLI.
- The live smoke test finished generation in 18.1 seconds with exactly two Terra Medium turns. Internal Dutch review found natural phrase and example pairs and a task that exercised the stated objective. The Qt walkthrough verified catalog entry, Learn and Recall, restart, FSRS Good, sample reveal, and idempotent reimport. The 13 built-in units, 688 cards and 1,376 directional schedules were preserved. The test used a disposable synthetic database and no learner data was sent. This is a macOS smoke check, not a held-out quality benchmark or cross-platform packaging validation.
- Release candidate: all 107 tests passed again. PyInstaller built the arm64 macOS app and strict code-signature verification passed. Source, bundled executable, bundle metadata, project metadata and README agree on 1.1.0. The first smoke assertion expected the display name rather than the CLI command name; after correcting the check, the packaged app launched offscreen and loaded all 13 built-in units and 688 cards into a fresh disposable database. Windows and Linux packages were not built or tested for this release.

## Release
- Date: 2026-12-17
- Version or release reference: [v1.1.0](https://github.com/oliverkocsis/kurareo/tree/v1.1.0)
- Verified on GitHub at commit `cdb9bb19b46a816c6968a6c47bae5c4cd47016e4`. The tagged source and tested macOS package report 1.1.0.

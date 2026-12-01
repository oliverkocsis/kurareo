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

_To be filled in by the Software Engineer before development starts. Depends on "Daily content generation pipeline and dataset format" being implemented or stubbed with fixture data first._

## Development Updates

_To be filled in as development proceeds._

## Technical Decisions

_To be filled in as decisions are made._

## Validation

_To be filled in once checks are run._

## Release

_To be filled in at release time._

# Daily content generation pipeline and dataset format

## Original Request

From [BACKLOG.md](../../BACKLOG.md), epic "AI-generated daily content and guided sessions" (increment 1 of 2; app-side consumption of this content is a separate change request, "Daily content sessions: Understand and Improve"):

> This is a major scope and architecture change from the current product: a fixed, hand-written, offline curriculum with no AI-generated content. See [PRODUCT.md](../PRODUCT.md) Scope and Out of scope. That direction has run into its limits: writing and maintaining curriculum content by hand doesn't scale, the fixed batch of 5 words feels disconnected from anything happening in the learner's life, and drilling isolated words and sentences never adds up to holding a real conversation.
>
> The user has drafted and trialled a conversational-tutor prompt (a four-stage "Remember / Understand / Communicate / Improve" session run directly against an AI agent, reusing retrieval practice, a leveled news adaptation, free conversation, and error review) and reports that stage sequencing, grounding the lesson in real current events, reading a longer level-adjusted text, and the emphasis on full-sentence conversation over isolated-word drilling all work well in practice. What's missing from that prompt-only approach is persistent spaced repetition (it relies on the chat session "remembering" past material, which doesn't survive between conversations) and a vocabulary bank that actually grows from what the learner reads and discusses, rather than staying fixed to a pre-written curriculum.
>
> The vision: content generation that grows continuously from real, current Dutch content, verified by AI since the learner cannot judge Dutch correctness themselves, while keeping the app itself local-first and offline during actual practice. Content generation is a separate, explicit, offline step the learner runs between sessions (for example once a day), not something the app does live.
>
> **Requirements covered by this change request:**
> - New daily-practice content lives in its own folder, alongside and independent of the existing fixed static curriculum (a different data source, additive — the fixed curriculum is never deleted or edited by this pipeline). Each day gets its own dataset entry containing one or more adapted articles; a day can be skipped, and a day's dataset can be regenerated/updated later without affecting other days.
> - Each day's generated content becomes its own curriculum unit (one unit per article, per day), appearing alongside existing static units rather than replacing the unit structure.
> - The existing fixed B1 dataset and the curriculum guides for other levels are kept permanently as the seed vocabulary and complexity reference that generation builds on top of and expands.
> - Single shell script pipeline, run manually by the learner (e.g. once a day), using the Codex CLI, in three stages:
>   1. **Download** one or more source articles (news or other current content).
>   2. **Generate** the daily lesson from the source article(s) with one or more prompts: an adapted reading passage, comprehension questions, explicit vocabulary/expression-translation exercises, and other exercise types (see below). Vocabulary selection is not limited to words generated on previous days — it draws from the full selected-level vocabulary and complexity (B1, hardcoded/pre-selected in this app), so the content reflects real-world usage at that level; it's expected and fine that early articles contain more unfamiliar words, smoothing out as the level's core vocabulary gets covered.
>   3. **Verify and correct** the generated lesson with one or more further prompts using Codex CLI, as a distinct step/agent from generation. This verification is the sole quality gate — no manual human review of the Dutch is required before content loads into the app.
>   - Only the final, verified dataset is kept; intermediate/draft files from generation and verification may be deleted or kept temporarily for debugging, but are not a supported output.
>   - Must record source title, date and link alongside any generated adaptation, and must not fabricate a source.
>   - Output lands in a dataset format the app can load, extending the existing dataset format (see [DEVELOPMENT.md](../DEVELOPMENT.md#dataset-format)) with whatever's needed for daily units, generated exercises, and source attribution.
> - Detailed guidelines/templates for what a daily lesson contains need their own design: specific questions to ask, exercise instructions, and explicit exercise types (e.g. translating a word or expression, among others) that repeat later via the existing FSRS spaced-repetition engine like any other card. Build and validate this exercise-template set incrementally — generate 5-7 candidate exercise-type ideas and bring them into development as separate increments rather than committing to a full set up front.
> - Needs explicit, approved updates to [PRODUCT.md](../PRODUCT.md) before implementation: Scope (drop "AI-generated cards" from out of scope, describe the generation pipeline and daily-unit structure), Target Users description (no longer "a fixed, well-sequenced curriculum"), and Non-functional Requirements (clarify offline applies to practice sessions, not the separate generation step).

## Implementation Plan

_To be filled in by the Software Engineer before development starts._

## Development Updates

_To be filled in as development proceeds._

## Technical Decisions

_To be filled in as decisions are made._

## Validation

_To be filled in once checks are run._

## Release

_To be filled in at release time._

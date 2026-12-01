# Backlog

<!-- Epics and stories are ordered by priority. Use this template for each story; use a level-two heading for an epic. -->

```md
### Change request title

**Context**
Why are we doing this?

**Requirements**
What needs to be done?
```

## AI-generated daily content and guided sessions

**Context**
This is a major scope and architecture change from the current product: a fixed, hand-written, offline curriculum with no AI-generated content. See [PRODUCT.md](PRODUCT.md) Scope and Out of scope. That direction has run into its limits: writing and maintaining curriculum content by hand doesn't scale, the fixed batch of 5 words feels disconnected from anything happening in the learner's life, and drilling isolated words and sentences never adds up to holding a real conversation.

The user has drafted and trialled a conversational-tutor prompt (a four-stage "Remember / Understand / Communicate / Improve" session run directly against an AI agent, reusing retrieval practice, a leveled news adaptation, free conversation, and error review) and reports that stage sequencing, grounding the lesson in real current events, reading a longer level-adjusted text, and the emphasis on full-sentence conversation over isolated-word drilling all work well in practice. What's missing from that prompt-only approach is persistent spaced repetition (it relies on the chat session "remembering" past material, which doesn't survive between conversations) and a vocabulary bank that actually grows from what the learner reads and discusses, rather than staying fixed to a pre-written curriculum.

The vision: content generation that grows continuously from real, current Dutch content, verified by AI since the learner cannot judge Dutch correctness themselves, while keeping the app itself local-first and offline during actual practice. Content generation is a separate, explicit, offline step the learner runs between sessions (for example once a day), not something the app does live.

**Requirements**
- New daily-practice content lives in its own folder, alongside and independent of the existing fixed static curriculum (a different data source, additive — the fixed curriculum is never deleted or edited by this pipeline). Each day gets its own dataset entry containing one or more adapted articles; a day can be skipped, and a day's dataset can be regenerated/updated later without affecting other days.
- Each day's generated content becomes its own curriculum unit (one unit per article, per day), appearing alongside existing static units rather than replacing the unit structure.
- The existing fixed B1 dataset and the curriculum guides for other levels are kept permanently as the seed vocabulary and complexity reference that generation builds on top of and expands.
- Single shell script pipeline, run manually by the learner (e.g. once a day), using the Codex CLI, in three stages:
  1. **Download** one or more source articles (news or other current content).
  2. **Generate** the daily lesson from the source article(s) with one or more prompts: an adapted reading passage, comprehension questions, explicit vocabulary/expression-translation exercises, and other exercise types (see below). Vocabulary selection is not limited to words generated on previous days — it draws from the full selected-level vocabulary and complexity (B1, hardcoded/pre-selected in this app), so the content reflects real-world usage at that level; it's expected and fine that early articles contain more unfamiliar words, smoothing out as the level's core vocabulary gets covered.
  3. **Verify and correct** the generated lesson with one or more further prompts using Codex CLI, as a distinct step/agent from generation. This verification is the sole quality gate — no manual human review of the Dutch is required before content loads into the app.
  - Only the final, verified dataset is kept; intermediate/draft files from generation and verification may be deleted or kept temporarily for debugging, but are not a supported output.
  - Must record source title, date and link alongside any generated adaptation, and must not fabricate a source.
  - Output lands in a dataset format the app can load, extending the existing dataset format (see [DEVELOPMENT.md](DEVELOPMENT.md#dataset-format)) with whatever's needed for daily units, generated exercises, and source attribution.
- Detailed guidelines/templates for what a daily lesson contains need their own design: specific questions to ask, exercise instructions, and explicit exercise types (e.g. translating a word or expression, among others) that repeat later via the existing FSRS spaced-repetition engine like any other card. Build and validate this exercise-template set incrementally — generate 5-7 candidate exercise-type ideas and bring them into development as separate increments rather than committing to a full set up front.
- App-side, the generated daily content becomes the primary daily session, replacing today's fixed-curriculum flow as the default. Scope for this epic covers three of the four stages from the trialled prompt:
  - **Remember:** retrieval practice over due vocabulary/expressions/exercises, reusing the existing FSRS scheduling engine rather than replacing it.
  - **Understand:** present the generated reading passage, ask the generated comprehension questions and explicit exercises with typed answers, and surface the day's new vocabulary/expressions in context.
  - **Improve:** surface recurring errors from the session, ask the learner to produce a corrected sentence, and review/add new vocabulary and expressions into the spaced-repetition deck — this is the mechanism by which the deck actually grows from reading rather than from a fixed list.
  - New vocabulary and expressions encountered during Understand must feed into the same FSRS-scheduled deck used today, not a separate untracked list.
  - Incremental, later increment within this epic: use a fast model to evaluate the learner's free-text answers (beyond today's exact-match/typo-tolerant checking), to support more open exercise types and the written conversation below.
  - Incremental, later increment within this epic: a written, chat-based conversation stage (**Communicate**, text only, via Codex CLI or similar), distinct from and simpler than real-time spoken conversation.
- Out of scope for this epic, tracked as a separate future epic that may reference this one:
  - Real-time spoken voice conversation practice — needs its own design spike for real-time voice/agent infrastructure and a network connection during the session, which conflicts with today's offline-during-practice principle.
  - The long-term web app direction (frontier models for daily content generation, cheaper open-source models for conversation/practice).
  - Any live network call *during* an app practice session; all AI generation happens in the separate offline pipeline step beforehand.
- Needs explicit, approved updates to [PRODUCT.md](PRODUCT.md) before implementation: Scope (drop "AI-generated cards" from out of scope, describe the generation pipeline and daily-unit structure), Target Users description (no longer "a fixed, well-sequenced curriculum"), and Non-functional Requirements (clarify offline applies to practice sessions, not the separate generation step).

## Written conversational practice and real-time voice (future)

**Context**
Follow-up to [AI-generated daily content and guided sessions](#ai-generated-daily-content-and-guided-sessions) above, split out because it needs its own design spike and isn't needed for that epic's core value (growing the vocabulary deck from real content). Reference that epic for the content-generation pipeline this builds on.

**Requirements**
- To be refined once the AI-generated content epic has landed and the written chat-based Communicate increment (tracked within that epic) has been tried.
- Real-time spoken voice conversation practice, as the original trialled prompt's "Communicate" stage envisioned, including whatever audio/voice-agent infrastructure that requires.
- The long-term web app direction: a web app keeping the learner-facing app to the essentials, frontier models used for daily content generation, cheaper open-source models used for conversation and practice.

### Rotate example sentences on later reviews

**Context**
Seeing a word in several different sentences builds deeper and more flexible knowledge than repeating one. Rotating examples is the cheapest way to get varied contexts.

**Requirements**
- Each card gets 2-3 example sentences, not one. The Learn screen and the first Recall use the first example, as today. Later reviews and recalls show a different example each time, cycling through the list. The sentence translation uses the example in use. Each example needs its English translation.
- Dataset format: `example_nl` and `example_en` stay valid. Add an optional `examples` list of `nl`/`en` pairs, and read a single `example_nl`/`example_en` pair as a list of one. Update the dataset format in [DEVELOPMENT.md](DEVELOPMENT.md#dataset-format) and `loader.py`. Changing example text must not change card ids, so it never resets progress.
- Storage: keep the examples next to the card and remember which one was shown last, so the rotation survives quitting (the `cards` table, or a small `card_examples` table).
- Content: write 2-3 new examples for each card (about 500 cards in B1). Generate drafts with the [teacher skill](../.agents/skills/teacher/SKILL.md) and have the learner or a teacher review every one before it goes into the YAML. Each needs `example_nl` and `example_en`, should be short (up to about 10 words), at the card's level, with one unknown word.
- Content check: a test or script that reports cards with fewer than 2 examples, so gaps are visible.
- Done when a card with 3 examples shows 3 different sentences over its first 3 reviews, cards with one example behave as before, and a dataset with a missing or empty list still loads.
- Open question: rotate in order or at random without immediate repeats? Show the Learn screen's examples all at once for a new card?

### "Write your own sentence" for graduated cards

**Context**
Using a word yourself (the generation effect) is the strongest way to move it from recognising to actively using it. It is also slow, so use it sparingly.

**Requirements**
- Once a card has an interval of at least 7 days in both directions, the app can ask once: "Write a sentence with *\<word\>*". At most a few of these per session, and never more than one per card until it has a new interval milestone (for example 7, 30 and 90 days). Never in the middle of a batch of new cards. The learner types the sentence; the practice doesn't change the FSRS schedule.
- Open question, decide before building: who checks the sentence. The app is local and offline, so it can't judge a free sentence on its own. Options, in order of effort:
  1. **Self-check:** after typing, the app shows a checklist (contains the word, correct form, verb in the right place, *de/het* right) and a model sentence from the dataset to compare. No outside help. Simple, but the learner grades themselves.
  2. **Export for a teacher:** collect the sentences and export them as text or JSON, so the learner can paste them into a Claude session using the [teacher skill](../.agents/skills/teacher/SKILL.md) or send them to a human teacher. Feedback happens outside the app.
  3. **Built-in AI check:** needs a network and an API key, which conflicts with "no network needed after setup". Out of scope unless that design principle changes.

   Option 1 plus the export from option 2 is the smallest useful version.
- A new `ItemKind` for the writing step, unscheduled like `RECALL` and `EXAMPLE`.
- Storage for the sentences: a table `own_sentences(card_id, timestamp, sentence, note)`, included in the JSON export and import.
- A trigger rule in `session.py` (interval threshold, per-session cap, milestone memory), with tests.
- A review screen state for multi-line typing and the checklist.
- Done when a card that reaches the threshold gets one writing prompt in a later session, the sentence is saved and exported, and skipping the prompt costs nothing.

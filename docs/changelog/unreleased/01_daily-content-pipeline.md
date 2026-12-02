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

### Scope of this change request

This change request produces the pipeline and the dataset files it generates. It does **not** touch `app/src/`: the app-side consumption of daily units and new exercise types is "Daily content sessions: Understand and Improve" ([02](02_daily-content-sessions.md)). The only app-facing artifact from this change request is the extended dataset format documented in DEVELOPMENT.md and the `curriculum/daily/` sample/fixture data that change request 02 develops against.

### Layout

```text
pipeline/
  daily.sh                 entry point: download -> generate -> verify, one dataset.yaml per run
  lib/
    download.py            fetches source article(s) from the NOS RSS feed, writes raw text + metadata (title, date, url)
    generate.md            Codex CLI prompt: raw article(s) + B1 vocabulary/level reference -> draft dataset.yaml
    verify.md              Codex CLI prompt: draft dataset.yaml -> corrected, verified dataset.yaml
curriculum/
  daily/
    .used-urls              one source URL per line, every day ever generated; keeps future runs from repeating an article
    2026-12-01/
      dataset.yaml          one file per day, same dataset.yaml shape as curriculum/<language>/<level>/
```

`curriculum/daily/<date>/dataset.yaml` sits next to the existing `curriculum/<language>/<level>/dataset.yaml` files and is picked up by the same `find_datasets` glob once that glob is widened (see Loader below) — it is additive, the fixed curriculum folders are never written to by this pipeline.

### Pipeline stages (`pipeline/daily.sh`)

A single shell script, run manually by the learner, taking an optional date argument (defaults to today) so a day can be regenerated later without affecting other days. All intermediate work happens in a `mktemp -d` directory **outside** the git repository — the Codex `workspace-write` sandbox grants write access to the whole enclosing git repository when its working directory sits inside one (not just the directory passed via `-C`), so generation and verification must run outside this repo's working tree to keep their blast radius to that scratch directory; only the finished, verified dataset is ever copied back in.

1. **Download** (`lib/download.py`): fetch one or more source articles from the NOS.nl general-news RSS feed (`https://feeds.nos.nl/nosnieuwsalgemeen`, which embeds the full article body as HTML) into the work directory's `raw/`, each with its plain text and a sidecar of `title`, `url`, `published_at`. Skips URLs already recorded in `curriculum/daily/.used-urls` so a regeneration run doesn't repeat an earlier day's article. Fails loudly (non-zero exit, no dataset written) if no usable article is found; nothing in later stages invents a source.
2. **Generate** (`codex exec -s workspace-write` against `lib/generate.md`, fed the raw article(s), `curriculum/dutch/b1/vocabulary.md`, and `curriculum/dutch/b1/level.md`): produces a draft `dataset.yaml` for the day — an adapted B1 reading passage per article and explicit vocabulary/expression-translation cards (`type: vocab`, the first of the 5-7 candidate exercise types; see below). Vocabulary choice draws from the full B1 list and the article's own vocabulary, not just prior daily output.
3. **Verify** (`codex exec -s workspace-write` against `lib/verify.md`, a separate prompt/agent from generation): checks the draft for Dutch correctness, translation accuracy, B1 level fit, and that source attribution and reading-passage facts are grounded in the raw article rather than fabricated; corrects or removes a unit it can't verify. This is the sole quality gate — no manual review step is required before load.

Only the final verified `dataset.yaml` is copied to `curriculum/daily/<date>/`; the temp work directory is left in place for debugging (its path is printed at the end of the run) and is safe to delete.

### Dataset format extension (DEVELOPMENT.md)

Extend, not replace, the existing format:

- Top-level `source` block per unit (article-level, since one unit = one article per day): `title`, `url`, `published_at`. Required for any unit generated by this pipeline; absent for hand-written curriculum units. Loader rejects a daily dataset unit with no `source`, so a fabricated-source bug fails closed instead of silently importing.
- `reading`: the adapted passage text for the unit (optional on non-daily datasets, required on daily ones), shown as unit context rather than as a reviewable card.
- New card `type` values alongside today's `word`/`phrase`, one per exercise-type increment (first increment: `vocab` for explicit vocabulary/expression translation, matching today's english/dutch/example shape so it needs no loader change beyond the allowed-type list). Later increments (comprehension question, cloze, etc.) are proposed as 5-7 candidate exercise-type ideas and brought into development one at a time, each as its own small addition to `CARD_TYPES` and the dataset schema — not committed to a full set up front here.
- Everything stays inside the existing `units: [{title, cards: [...]}]` shape so the loader's unit/card id derivation, FSRS review state, and retirement logic apply unchanged; a daily unit is just a unit whose title embeds the date (e.g. `"Daily: 2026-12-01 — <article title>"`) and whose source/reading fields are populated.

### Loader changes (`app/src/loader.py`, `app/src/db.py`)

- Widen `find_datasets` from `curriculum/*/*/dataset.yaml` to also match `curriculum/daily/*/dataset.yaml` (or generalize the glob to `curriculum/**/dataset.yaml`).
- `parse_dataset`: read the optional `source` (dict) and `reading` (string) fields per unit; validate `source` has non-empty `title` and `url` when present, and require it when the unit looks like a daily unit (or require it whenever present, rejecting partial blocks).
- `db.py`: add `source_title`, `source_url`, `source_published_at`, `reading` columns to `units` (nullable, so existing fixed-curriculum units are unaffected); migrate via the existing `_migrate` pattern.
- Add `vocab` to `CARD_TYPES` (first incremental exercise type); extend the dataset-format table in DEVELOPMENT.md.
- No change to `review_state`, FSRS, or session logic — a `vocab` card is scheduled and reviewed exactly like a `word` card today.

### What is explicitly deferred to change request 02 or later increments

- Any app UI/session change to present `reading`, comprehension questions, or non-`vocab` exercise types — 02 consumes whatever this CR's dataset format produces.
- The remaining 4-6 candidate exercise types beyond `vocab` (comprehension question, cloze, error-correction, etc.) — proposed as a list during generation-prompt design, added incrementally.
- Model/source choice beyond a single configurable news source for v1.

### Testing

- `pipeline/` is shell + Codex prompts, not pytest-covered; validate it by running `daily.sh` end-to-end against a real day and inspecting the resulting `dataset.yaml`.
- Add `app/tests/test_loader.py` cases (new or extended) for: a dataset with a valid `source`/`reading` block imports correctly, a unit missing required `source` fields is rejected with a clear `DatasetError`, and a `vocab`-typed card round-trips like a `word` card.
- Run `.venv/bin/pytest` from `app/` after the loader/db changes.

## Development Updates

- Built `pipeline/daily.sh` and `pipeline/lib/{download.py, generate.md, verify.md}`; widened `find_datasets`, added `source`/`reading` parsing and validation to `loader.py`, and added the `source_title`/`source_url`/`source_published_at`/`reading` columns plus a `vocab` card type to `db.py`, with a migration for existing databases (see Technical Decisions).
- Ran the pipeline end-to-end against live NOS.nl articles twice during development. The first run surfaced two real bugs (see below), both fixed and re-verified with a clean third run before calling this done.
- Added `app/tests/test_loader.py` cases for a daily unit with a valid `source`/`reading` block, a unit with a partial (invalid) `source` block, a unit with neither field (existing fixed-curriculum behaviour unaffected), and a dedicated migration test that builds a database with the pre-`vocab` `CHECK` constraint and confirms it's widened without losing existing cards or review state.
- Fixed a pre-existing test (`test_scheduler.py::test_migration_converts_sm2_rows`) that inserted into `units` with a positional `VALUES (...)`, which broke once `units` gained four new nullable columns; switched it to named columns.
- Updated PRODUCT.md (Target Users, Scope, Non-functional Requirements) per the backlog item's explicit pre-implementation requirement, and DEVELOPMENT.md (dataset format, Components, Architecture, a new "Daily content pipeline" section) — both reviewed and approved by the user before implementation proceeded.

## Technical Decisions

- **v1 article source: NOS.nl**, via its general-news RSS feed (`https://feeds.nos.nl/nosnieuwsalgemeen`), chosen with the user up front. The feed conveniently embeds the full article body as HTML in `<description>`, so no separate page scrape is needed — `download.py` parses the feed and strips the HTML to plain text with stdlib only (no new dependency).
- **First exercise type: `vocab`**, matching the existing `word`/`phrase` card shape exactly (english/dutch/type/example_nl/example_en/forms). The backlog's 5-7 candidate exercise types are deliberately not committed to up front; later types are added one at a time together with change request 02's app-side needs.
- **Work directory must live outside the git repository.** Discovered during the first end-to-end run: the Codex `workspace-write` sandbox grants write access to the *whole enclosing git repository* when its working directory is inside one, not just the directory passed to `-C` — the generate stage made an unrelated, unintended edit to the top-level `README.md` (reverted). Fixed by using `mktemp -d` outside the repo for all intermediate work, copying back only the final `curriculum/daily/<date>/dataset.yaml`.
- **The verify stage's own self-report is not trusted.** During the same first run (after the work-directory fix), the verify agent silently dropped the unit's required `title` field — reasoning that it wasn't listed among the fields it was explicitly told to check — while still reporting success and a clean validation. `verify.md` now pins the exact schema (every required field named, "never delete `title`" called out explicitly since it isn't covered by the correctness/accuracy/level/source checks). `daily.sh` additionally re-parses the verified output with the app's real `src/loader.py:parse_dataset` before publishing it, so a schema regression fails the pipeline run loudly instead of landing in `curriculum/daily/` unnoticed.
- **`source` is all-or-nothing.** `loader.parse_dataset` rejects a unit whose `source` block is partially present (e.g. missing `published_at`) rather than loading it with a blank field, so a truncated or buggy source block fails closed.
- **`.used-urls` is committed**, not gitignored — it's regeneration-dedup state that should persist across machines and stay visible in diffs, decided with the user.

## Validation

- `cd app && .venv/bin/pytest`: 75 passed (71 pre-existing + 4 new loader/migration tests), 0 failed.
- Full pipeline run (`pipeline/daily.sh 2026-12-01 --articles 1`) against a live NOS.nl article, end to end, twice: the final clean run produced a `curriculum/daily/2026-12-01/dataset.yaml` that (a) passed the verify stage's own checks, (b) passed `loader.parse_dataset`, and (c) loaded with zero warnings into a real app database via `sync_curriculum` alongside the full existing B1 curriculum (696 cards added, including the new unit's 8 `vocab` cards).
- Confirmed via `git status`/mtime inspection that a clean pipeline run touches only `curriculum/daily/<date>/` and `curriculum/daily/.used-urls` in the repository — no other tracked file is modified.
- Test output (`curriculum/daily/2026-12-01/`) was removed after validation; it is not part of this change's committed content.

## Release

_To be filled in at release time._

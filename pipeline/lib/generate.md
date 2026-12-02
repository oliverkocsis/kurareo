You are generating one day's Dutch B1 daily-practice content for the Daily Dutch app from a real news article.

## Inputs (in the current work directory)

- `raw/article-N.txt` and `raw/article-N.json` (title, url, published_at) — one or more source articles.
- `reference/vocabulary.md` — the full B1 vocabulary list, grouped by theme.
- `reference/level.md` — the B1 level guide (what a B1 reader/writer can do, focus areas).

## Task

For each `raw/article-N.*` pair, write one unit into `draft/dataset.yaml`, in this exact shape (extends the app's existing dataset format):

```yaml
level: B1
language: nl
units:
  - title: "Daily: <YYYY-MM-DD> — <short Dutch title for the unit>"
    source:
      title: "<original article title, verbatim from the .json sidecar>"
      url: "<original article url, verbatim from the .json sidecar>"
      published_at: "<original published_at, verbatim from the .json sidecar>"
    reading: |
      <the adapted B1-level passage, in Dutch, several paragraphs>
    cards:
      - english: "<English gloss>"
        dutch: "<Dutch word or expression>"
        type: "vocab"
        example_nl: "<example sentence from or inspired by the reading>"
        example_en: "<its English translation>"
        forms: "<optional: plural or imperfect/perfect, omit if not applicable>"
      # more cards...
```

### Reading passage

- Rewrite the source article as a B1-level passage: simplify complex sentence structures and advanced vocabulary, but keep the real facts, names, numbers and quotes from the source. Do not invent events, people, or figures not in the source.
- Length: roughly 150-300 words, several short paragraphs.
- Date and tie the passage to the source: it's fine (and expected) to reference "vandaag" / specific dates from the source article.

### Vocabulary/expression cards

- Select 5-10 `vocab` cards per article: words or set expressions a B1 learner would plausibly not yet know, drawn from the reading passage you just wrote.
- Vocabulary selection is NOT limited to what's in `reference/vocabulary.md` — use real words from the article at B1-appropriate complexity (per `reference/level.md`), even if they're not pre-listed. It's fine and expected that an article introduces words beyond the fixed B1 list; this pipeline is how the deck grows past that fixed list over time.
- Avoid selecting words already common at A1/A2 (not interesting as new cards) or clearly above B1 (defer those — don't force an advanced word into a B1 card just because it appeared in the source).
- Every `vocab` card needs `example_nl` (a sentence containing the word/expression, from or closely based on the reading) and its `example_en` translation. Add `forms` only for nouns (plural) or verbs (imperfect + perfect), matching the existing dataset convention in `curriculum/dutch/b1/dataset.yaml`.
- No duplicate `dutch` values within a unit.

### Source attribution (hard requirement)

- `source.title`, `source.url`, and `source.published_at` must be copied verbatim from the article's `.json` sidecar. Never fabricate, guess, or omit a source — if a sidecar field is missing, leave the pipeline to fail rather than inventing one.

## Output

Write only `draft/dataset.yaml` (create the `draft/` directory if needed). Do not modify anything under `raw/` or `reference/`. If an article is unusable (too short, not really news, duplicate of another day already generated), skip it and note why in `draft/notes.txt`, but still produce `draft/dataset.yaml` for the remaining usable articles.

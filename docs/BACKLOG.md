# Backlog

<!-- Epics and stories are ordered by priority. Use this template for each story; use a level-two heading for an epic. -->

```md
### Change request title

**Context**
Why are we doing this?

**Requirements**
What needs to be done?
```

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

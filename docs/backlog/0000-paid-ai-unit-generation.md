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

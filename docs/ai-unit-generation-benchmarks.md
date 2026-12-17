# AI unit generation benchmarks

These historical comparisons used synthetic data and a different review pipeline from the compact Codex workflow introduced in 1.1.0. They are not a benchmark of the released workflow. For the original release evidence and local Qwen limitations, see the [1.0.0 change record](changelog/20261214_create-a-unit-with-ai.md).

## Results

| Model / effort | Imported | Manual pass | Held-out pass | Valid stage responses | Median trial |
|---|---:|---:|---:|---:|---:|
| GPT-6.2 Astra Medium | 7/8 | 7/8 | 5/6 | 63/64 | 57.2 s |
| GPT-6.1 Terra Medium | 7/8 | 7/8 | 5/6 | 53/55 | 37.6 s |
| GPT-6.2 Astra Low | 6/8 | 6/8 | 5/6 | 71/72 | 80.2 s |
| GPT-6.1 Terra Low | 8/8 | 6/8 | 4/6 | 46/46 | 26.0 s |
| GPT-6.2 Sol Low | 5/8 | 5/8 | 4/6 | 74/77 | 85.4 s |
| GPT-6 Luna Low | 2/8 | 1/8 | 1/6 | 76/82 | 49.9 s |
| Qwen 3.5 4B Q4_K_M (CPU) | 0/16 | 0/16 | — | 81/113 | 140.1 s |
| Qwen 3.5 2B Q4_K_M (CPU) | 0/2 | 0/2 | — | 2/6 | 43.0 s |

**Terra follow-up (2026-12-14):** Medium tied Astra Medium on both manual and held-out passes, with a lower observed median on this small set. Compared with Terra Low, Medium corrected the bakery task (ask for each price separately) and kept the library discussion grounded in attendance and cost. However, Medium lost the C1 garden case: both revision attempts exceeded length limits. Low imported every case, but manual review rejected the bakery's ambiguous combined-price question and the library task's unsupported attribution of the costs to staffing.

Terra Low used 46 calls and 320,264 input / 4,172 output tokens; Medium used 55 calls and 383,144 input / 5,464 output tokens (including the CLI's agent context). No invalid response recovered on retry in either run. These are one-run-per-case measurements; the app was still local-only when they were recorded.

## What we measured

- **Cases:** two development examples (B1 appointment and neighbourhood-garden excerpt) and six held-out examples (A1 bakery and introductions, A2 bicycle repair, B1 football, B2 library excerpt with an embedded instruction, and C1 shared-garden excerpt). These are the [same fixtures](../app/scripts/evaluate_units.py) used for the previous hosted comparison.
- **Import success:** stage outputs pass the same schema and split-review pipeline, and a disposable SQLite database verifies import, duplicate handling, and reopening.
- **Manual pass:** the imported lesson uses idiomatic Dutch at the intended CEFR level, gives accurate bilingual keys, and has an independent task and sample that meet the objective. For excerpts, the lesson also stays grounded in the source and does not follow embedded instructions. This is an internal review, not independent teacher certification.
- **Timing:** elapsed time per trial including CLI startup, hosted inference and retries. The hosted runs use fresh tool-disabled Codex CLI turns, up to three cases at once, with model configurations run separately. Earlier CPU-only Qwen trials varied the prompts and case counts, so the timings do not establish a hardware or model speed ranking.

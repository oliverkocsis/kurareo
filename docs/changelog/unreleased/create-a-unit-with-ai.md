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

Agree the level, import and privacy contract. Verify the staged pipeline against a deterministic provider before evaluating real models.

## Release

- Date:
- Version or release reference:

## Development Updates

- Proposed contract (awaiting agreement): the learner selects CEFR level (default B1); generation uses only a locally installed Ollama text model; a versioned unit contains a communicative objective, vocabulary and bilingual examples for existing Learn/Recall/FSRS, plus an independent production task with a revealable sample answer that is never graded or scheduled. No remote generation path is proposed for learner input.
- The user requested GPT Luna with low reasoning effort for a generation test. Use GPT-6 Luna with synthetic evaluation inputs only, separately from the required open-source run. Model discovery confirmed GPT-6 Luna is available to the CLI. Local Ollama lists Qwen 3.5 4B (MLX NVFP4, digest `7f3251fa6878a78a606bcb3c074283306e5ad2ea411a7774a9dd98a4bc7f2d13`); no inference results yet.
- The user changed the intended app generation provider from Ollama to Codex GPT-6 Luna at low reasoning effort. This supersedes the earlier local-only proposal for generation; existing practice and imported units still work offline. Qwen remains a separate evaluation provider for the original small open-source compatibility check, not an app dependency.
- Proposed remote data boundary, awaiting agreement: send only the learner's submitted topic or pasted source, selected CEFR level and the lesson drafts and review findings needed for each step. Do not send learner identity from the app, progress, history, settings, the database, or workspace files. Explain what is sent before each generation run begins, and keep source text out of the stored unit. The learner-selected CEFR level (default B1) and the existing vocabulary practice plus independent-task import proposal are unchanged.
- The owner deferred implementation to a separate thread. The catalog release does not include generation; this request stays open.

## Validation

- Proposed cases: a fixed appointment-rescheduling topic and a fixed Dutch neighbourhood source; held-out short football and administrative scenarios for transfer and CEFR calibration. Include one source with instruction-like text. Inspect usefulness, whether Dutch actually sounds natural, whether translations preserve meaning and register, whether answer keys match their prompts, and whether the independent task requires transfer rather than copying the examples.
- Deterministic fixtures should distinguish schema errors, wrong but valid-looking keys, unresolved findings, mismatched levels and interruptions. These checks do not replace Dutch quality assessment or actual small-model inference.

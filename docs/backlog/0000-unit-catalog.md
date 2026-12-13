# Unit catalog and creation

## Netflix-style home screen

**Context**

Home currently directs learners to a single daily focus unit. Replace that entry point with a browsable catalog of learning units. Recommendations should help learners decide what to practise, not restrict what they can open.

**Requirements**

- Show learning units as selectable cards. Learners can open any unit directly from the catalog, whether or not it is recommended.
- **Continue Learning** is the first row. It shows in-progress units and lets learners resume where they left off. Each card offers **Hide from this row**. Hiding removes the unit from this row only: it remains available elsewhere in the catalog, with its progress and review schedule unchanged.
- **Recommended Next** is the second row. Include units with reviews due according to the existing spaced-repetition schedule. Sort by each unit's oldest due review, most overdue first. Hiding a unit from Continue Learning does not affect its eligibility here.
- **Browse by Theme** shows two or three themed rows below the personalized rows, for example **Everyday Life & Family**, **Work & Professional Dutch**, and **Sports, Media & Culture**. Every catalog unit is discoverable in the themed rows, and a unit may appear in both a themed row and a personalized row.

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

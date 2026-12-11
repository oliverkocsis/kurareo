# Interactive language practice in Daily Dutch

Research and design sketches, 8 December 2026.

The Daily Dutch 0.3.0 branch takes the learner from a substantial source text through comprehension, contextual grammar and an independent response. Its three released Mid-B1 lessons begin with a brief vocabulary recall phase before the source. These sketches put the source at the center of the unit and explore text, audio and video as possible starting material. They use Dutch examples for a strong A2 to emerging B1 learner. The housing and appointment scenarios build on themes from the shipped curriculum. [Product specification](../../docs/PRODUCT.md) · [Technical reference](../../docs/DEVELOPMENT.md) · [0.3.0 release record](https://github.com/oliverkocsis/kurareo/blob/55b435d2a67dfeb35b399404f4073d7ef587c396/docs/changelog/20261206_release-0.3.0.md) · [B1 lesson data](https://github.com/oliverkocsis/kurareo/blob/55b435d2a67dfeb35b399404f4073d7ef587c396/curriculum/dutch/b1/lessons.yaml)

The learner should have to understand, retrieve, formulate and sometimes repair a message. The app can make that effort pay off by letting them replay the troublesome part of a recording, try again after a focused hint, and see what their message caused another participant to do. Difficulty belongs in the language and the decision. A hidden answer key, arbitrary time limit or cumbersome interaction adds work without training those skills.

| Document | What it covers |
| --- | --- |
| [Center content](core-content.md) | Evidence and design options for text, audio, video, chat, multiple sources and a persistent scenario. |
| [Exercise mechanics](exercise-mechanics.md) | Choice, drilling, tiles, translation, dictation and open production, with a worked lesson sequence and an AI outlook. |
| [Learning methods](learning-methods.md) | What each method trains, how textbooks and apps use it, and how to build a demanding unit around one substantial source. |
| [Practice without an LLM](deterministic-practice.md) | Worked Dutch examples, feedback, false rejections, and where rules, token alignment, bounded grammar matching and simulation fit. |
| [What LLMs add](llm-capabilities.md) | Documented product features and experiments, what they enable, and where authored rules and models can work together. |
| [Interactions and transfer](interaction-and-transfer.md) | Practical and unconventional scenarios in which language changes what happens, with a new-situation test for each. |

Three designs expose different tradeoffs. **Targeted audio repair** gives precise feedback at relatively low authoring cost, but trains a narrower skill. **The repair desk** turns a message into a booking with meaningful constraints, but scripted phrasing can leak the answer. **The persistent building** makes earlier messages matter in a later episode, but requires more authoring and a test that can separate remembering the story from transferring the skill. The key comparison is whether a learner who practises with consequences handles a new misunderstanding better than one who gets the same source, language practice and time with a static response task.

The source review was desk research. Product status comes from public documentation, and the sample activities and transfer measures are design hypotheses. The current app is local and offline. The backlog proposes offline playback and recording and treats cloud evaluation as a separate approval decision. [Mid-B1 backlog](../../docs/backlog/0100-mid-b1-pilot.md)

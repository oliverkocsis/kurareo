# Practice where language changes what happens

A printed exchange can show what someone might say. An interactive exercise can give each participant different information and let a response determine what happens next. That changes what the learner pays attention to. They have a reason to check what the other person understood, recognize when a tactic failed and try another one.

Each design begins with a substantial piece of Dutch that establishes the situation. Comprehension and form practice help the learner act in that situation. The final task changes something visible based on what the learner communicates. Delayed feedback can reconstruct the action and the words that led to it.

## Practical designs

### 1. The repair desk books a real slot in a simulated calendar

**Objective.** Understand an appointment change and arrange a visit that fits both calendars. Start with a voicemail explaining why the original visit fell through and which part of the day the technician is in the area.

**Sample.** The learner can be home Tuesday after 14:30. The office offers *dinsdag om twee uur*. The learner answers *Om twee uur ben ik nog onderweg. Heeft u later op de middag iets vrij?* The office checks its calendar and proposes 15:00. Once the learner confirms, the calendar changes and a booking confirmation arrives. If the recipient has inferred the wrong time, the learner can correct the booking before it is saved.

**Skill and implementation.** Trains listening for constraints, proposing, clarifying and confirming. Offline rules can manage the calendar, availability and a limited set of typed intents. An optional interpreter could recognize a wider range of indirect replies. The confirmation screen should reveal what the office understood so that a detection error creates a recoverable turn.

**Transfer.** A week later, switch to a spoken appointment change from a sports club with a different voice, schedule and vocabulary. The learner needs to negotiate with a partner who has a private calendar. Check whether both agree on a feasible slot and whether the learner notices and resolves one deliberately plausible misunderstanding without a hint.

### 2. A partner acts on the learner's directions in real time

**Objective.** Guide someone to the correct entrance and repair a misunderstanding before they go too far. Start with a short video tour of a building under renovation. The learner has a site map. The partner has a street-level view and can move only based on what they understand.

**Sample.** The learner says *Ga na de fietsenstalling links*. The partner starts moving and says *Bij de eerste deur?* The learner interrupts with *Loop nog even door tot je de brievenbussen ziet. Daarna links.* A shared map shows where they ended up. Repairs can acknowledge a partial success, for example confirming the landmark before changing the turn.

**Skill and implementation.** Trains processing speech while preparing a response, timely interruption, reference and repair. An offline version can play clips and move a marker after a recognized command. Streaming voice would test whether learners take or yield the floor during movement. A pauseable or typed counterpart supports rehearsal, with timing assessed only in the live condition. Keep movement reversible when speech is misheard.

**Transfer.** Use a new map for an unfamiliar event venue and a live partner who cannot see the learner's map. Track wrong turns corrected before the partner commits, and whether the partner arrives without external help. Switch the ambiguous landmark so memorizing the original repair cannot solve it.

### 3. Two people need the learner to relay only what matters

**Objective.** Understand a complete voice message about a delayed group trip, then pass the relevant information to two recipients with different needs. Give the learner a group thread as context and private notes stating what each person needs to decide.

**Sample.** A driver says the pickup has moved to the north entrance and they can wait until 18:10. One recipient asks *Kan ik nog mee als ik pas om zes uur klaar ben?* The other is already at the south entrance. The learner has to explain the time to the first and redirect the second. If a recipient is sent to the wrong entrance, that person reports what they see and waits for clarification.

**Skill and implementation.** Trains comprehension, summarization, mediation and adapting a message to the listener. Separate participant knowledge and a simple shared state can work with an offline script and bounded inputs. A language model helps when recipients need to interpret unexpected natural phrasing. A human partner can run the same design with role cards and a map.

**Transfer.** In another domain, use a school or community event update with a different deadline and different logistical constraints. Give a listener only the learner's summary. Ask them to choose the action for each recipient and record which facts they can infer without prompting.

## Unconventional designs

### 4. A persistent building remembers commitments across lessons

**Objective.** Resolve a recurring housing problem over several days by maintaining a coherent account and updating commitments. Start with the building manager's original notice and a tenant's voice message describing similar problems in another unit.

**Sample.** On day one the learner says the back entrance will be unlocked until 16:00. On day two the technician leaves a note saying they went to the front entrance and couldn't get in. The manager sees the original report but hasn't heard the technician's note. The learner explains the mismatch, makes a new access arrangement and checks that both people have it. On day three, the technician's arrival and the work order reflect the updated arrangement.

**Skill and implementation.** Trains reference across time, polite correction, keeping accounts consistent and summarizing shared history. Store explicit commitments, their source and who received them. Characters may act on stale information until told otherwise. A deterministic offline version can use a handful of linked episodes. Generation can vary how a participant recalls a past event, while the event log determines which facts they are entitled to use. Resume, review and correction should work across days.

**Transfer.** Give the learner a new thread about a community room booking, with a different cast and a mistaken assumption that was never shared with one party. Score whether the learner identifies the information gap, updates the right recipients and secures an agreed plan. Provide access to the thread in both scenarios so the test emphasizes communication over raw memory of the story.

### 5. A committee responds to reasons it cares about

**Objective.** Persuade two people to support a workable proposal. Start with a newsletter and short recordings explaining a proposal to move a neighborhood event indoors. Committee members have private priorities about noise, accessibility and cost.

**Sample.** The learner proposes the cheap upstairs room. One member asks *Hoe komen mensen met een rolstoel daar?* Another objects to paying for a second venue. The learner asks about capacity and proposes moving the main event downstairs while keeping the upstairs room for volunteers. A shared proposal board updates with the agreed venue and remaining objections. One member can change their vote after the learner addresses their concern.

**Skill and implementation.** Trains argument, concession, follow-up questions and the difference between disagreement and missing information. Use authored constraints and vote conditions, with more than one viable coalition. A model can paraphrase a member's objections or identify whether a novel argument addresses the concern. The underlying criteria make outcomes inspectable and protect the learner from a partner who agrees too readily.

**Transfer.** Try a workplace scheduling decision with unfamiliar priorities. A partner or blinded reviewer tracks whether the learner elicited priorities, explained a reason with a tradeoff and offered a viable adjustment. Record agreement and quality of interaction separately. A thoughtful negotiation can end without unanimous agreement.

### 6. A group chat can misunderstand a joke

**Objective.** Notice when teasing, irony or an understatement lands differently with two recipients, then repair it. Start with a complete chat thread and linked voice notes establishing who knows whom and what went wrong at a rehearsal.

**Sample.** A friend jokes about calling a rehearsal a *daverend succes* after the projector failed. The learner replies *Volgende keer nemen we gewoon een diaprojector mee.* One friend gets the joke. A new member asks where to borrow one. The learner can play along briefly and then clarify *Grapje. Ik bedoel dat we beter een reservekabel kunnen meenemen.* The group keeps a plan based on the clarified message.

**Skill and implementation.** Trains pragmatic interpretation, register and repair after an unintended reading. Give characters distinct knowledge and relationships. Script a few plausible interpretations for a controlled task. Generation can respond to original humour, but humour and tone are context-dependent. Evaluate whether the learner detects the misunderstanding and clarifies the intended action. Leave judgments about wit to a discussion with a speaker or teacher.

**Transfer.** Present an unfamiliar group chat where a different expression is taken literally. Ask the learner to respond to a partner who has less background information. Check whether they preserve rapport, make their intention clear and bring the group back to a practical decision. Accept a sincere clarification, a change in register or a further joke that succeeds on those criteria.

## How to tell whether practice transfers

Compare matched versions of one unit. Both begin with the same source, include the same focused practice and give the learner a similar amount of time to produce Dutch. In one version, the learner sends a response and reviews an annotated model. In the other, a participant responds, acts and creates a chance to repair. Use different but comparable scenarios across attempts so the learner cannot solve the second from memory. Counterbalance which version comes first if there are enough learners. Include a short baseline on a separate scenario, an immediate task for near transfer and a delayed task about a week later in a different domain. Use the same assessment conditions across versions.

Use a short rubric with independent observations.

| What to observe | Example evidence |
| --- | --- |
| Comprehension and task completion | Learner distinguishes the proposed appointment from the deadline. Partner acts on the correct time and location. |
| Repair | Learner notices the incorrect read-back, clarifies the ambiguous part and confirms the corrected result. |
| Intelligibility | A listener unfamiliar with the source can recover the essential facts. |
| Fluency | Essential meaning survives with fewer disruptive pauses or abandoned turns under comparable conditions. |
| Accuracy and register | Target forms appear when the prompt naturally calls for them. The request fits the speaker relationship. |
| Independence | First attempt, use of replay or scaffolds, and success after feedback are recorded separately. |

Use a human partner with private information where possible. Have a separate reviewer judge anonymized responses without knowing which unit the learner completed. A new deterministic simulation can provide reproducible evidence of task completion. A human partner is a better check on whether people understand unexpected phrasing outside the original parser or model. Review false rejections, model-induced misunderstandings and abandoned tasks alongside successes. One learner can reveal where instructions or feedback break down and provide descriptive transfer evidence. Establishing an effect across learners requires a broader comparison.

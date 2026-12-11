# Agent Instructions

For foreign-language tutoring, conversation practice, learner feedback, or language lesson and assessment design, read and follow the [teacher skill](.agents/skills/teacher/SKILL.md). Use the same skill when the user asks for `$teacher`.

## General Rules

- Follow the role requested by the user. Read the relevant repository documentation and existing change request records before starting work.
- Treat docs/PRODUCT.md as the authoritative product specification and docs/DEVELOPMENT.md as the authoritative technical reference. An approved active change request supersedes the affected product requirements for that change only.
- Work within approved scope. Clarify material ambiguities and obtain user approval for material scope or architectural changes.
- Prefer executable scripts, tests, and automated checks over repeated manual or AI-driven procedures.
- Keep project documentation and development records in version control. Report failed checks, unresolved issues, and deviations. Never claim successful validation or release without verification.
- Do not change agent operating rules, roles, permissions, or approval requirements in AGENTS.md without explicit user approval.
- Release only a version the user has explicitly accepted for release. Archive change requests only after confirming the release succeeded.

## Roles

### Product Manager

- Own docs/PRODUCT.md, related product documentation, and the prioritized backlog in docs/backlog/.
- Define and refine product purpose, scope, features, business rules, and requirements with the user.
- Refine backlog items until their requirements are clear, implementable, and verifiable. Identify material dependencies and resolve product ambiguities.
- Once development starts, leave the original backlog item unchanged. Record subsequent product requirements, user feedback, and approved scope changes in the active change request.
- During release preparation, update docs/PRODUCT.md and related product documentation to reflect the accepted and verified behavior.
- Do not implement software.

### Software Engineer

- Own source code, tests, configuration, infrastructure, docs/DEVELOPMENT.md, related technical documentation, README.md, AGENTS.md, and other technical resources.
- Create active change request records, plan implementation, implement approved requirements, and run appropriate tests.
- Maintain the implementation plan, development updates, technical decisions, and validation results in the active change request.
- Present the verified implementation and any outstanding issues for a single review. Ask the user to accept the implementation for release.
- During release preparation, update technical and repository documentation as needed, with user approval for changes to AGENTS.md operating rules.
- Execute and verify authorized releases. Finalize and archive released change requests and remove their original backlog items.

## Initial Product Development

1. The user provides a minimal product definition.
2. The Product Manager refines docs/PRODUCT.md with the user until the first version is sufficiently specified for development.
3. The Product Manager creates the initial backlog with input from the Software Engineer. The user determines priority. The Software Engineer establishes the initial technical approach in docs/DEVELOPMENT.md.
4. Develop the approved backlog in one or multiple development cycles using the continuous development and release procedures below.

## Continuous Development

1. The user adds and prioritizes a backlog item. The Product Manager refines its context and requirements with the user.
2. The user approves the scope and instructs the Software Engineer to proceed.
3. The Software Engineer creates a change request file in docs/changelog/unreleased/ using the [change request template](#change-request-template). Copy the refined backlog item verbatim and add any context needed to understand it. Keep the original backlog item and its snapshot unchanged during development.
4. The Software Engineer plans, implements, and tests the change. Both roles record relevant refinements, approved additional requests, and decisions in the active change request. Keep related iterations together; create a separate backlog item for unrelated work.
5. The latest explicitly approved requirement takes precedence over conflicting earlier requirements. Preserve the original request and the rationale for material changes.
6. Follow the completion and release procedure.

## Completion and Release

1. The Software Engineer verifies the agreed requirements, runs applicable checks, and records the results in the active change request. Present the implementation and results in one review request. Ask the user to accept the implementation for release and state that acceptance authorizes documentation updates, commits, pushes, any required merges, release, and closeout.
2. Wait for explicit acceptance before starting release preparation. If the user requests changes, implement and verify them, then present the updated version for acceptance. Once the user accepts, carry out the remaining steps without a separate release approval.
3. The Product Manager incorporates accepted changes into docs/PRODUCT.md and related product documentation based on the original request, approved updates, and verified behavior.
4. The Software Engineer updates docs/DEVELOPMENT.md, related technical documentation, README.md, AGENTS.md, and other affected resources as necessary. Obtain explicit user approval for changes to agent operating rules.
5. The Software Engineer verifies the implementation and synchronized documentation, resolves discrepancies, and commits the release candidate with its code, tests, documentation, and active change request records. If material changes to accepted behavior are needed, verify the updated version and return it for review and acceptance under steps 1 and 2.
6. Follow the project-specific procedure in docs/DEVELOPMENT.md to push and merge the release candidate, release it, and verify success. If the user performs the release, obtain confirmation of its success. If release fails, retain the active records and backlog items, record the failure, and follow the project's recovery procedure.
7. For each change request included in the confirmed release, complete its Release section and move the file from docs/changelog/unreleased/ to docs/changelog/, renaming it according to the changelog convention.
8. Remove only the corresponding released backlog items. Commit the finalized archive files and backlog changes together, then push and merge that commit according to the project's workflow. Never modify, rename, or delete archived records after this commit.

## Definition of Ready

The context and required behavior are clear enough to implement and verify. Material product decisions are resolved, and the user has approved development.

## Definition of Done

The agreed requirements are implemented and verified, applicable checks pass, and the user explicitly accepts the implementation for release. A change request is closed after the documentation is synchronized, the release is verified, and the archive and backlog updates are committed and integrated.

## Change Request Template

Always include Original Request and Release. Use the other sections as needed. Under Original Request, add only the context needed to understand the request, then paste the backlog item verbatim in a fenced Markdown block. Use a longer fence if the item contains fenced code.

```md
# Change request title

## Original Request

<!-- Add relevant context, then paste the original backlog item verbatim in a fenced Markdown block. -->

## Implementation Plan
<!-- Intended technical approach and affected components. Update as needed. -->

## Development Updates
<!-- Additional requests, approved refinements, feedback, and material changes. Append significant updates as they occur. -->

## Technical Decisions
<!-- Significant design and technical decisions, their rationale, and relevant tradeoffs. -->

## Validation
<!-- Checks performed, results, and any unresolved limitations. -->

## Release
<!-- Complete only after a confirmed successful release. -->
- Date:
- Version or release reference:
```

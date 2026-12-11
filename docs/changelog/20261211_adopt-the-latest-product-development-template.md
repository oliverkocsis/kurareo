# Adopt the latest product development template

## Original Request

The owner directed the project setup to be updated from the [upstream handbook](https://github.com/oliverkocsis/product-building-toolkit/blob/main/handbooks/product-development-template.md), then committed, pushed, and released. GitHub returned handbook blob `96a0b9feaf3f7e592b15eb2ee007edbee6d01462` from `main`.

```md
## Adopt the latest product development template

**Context**

Daily Dutch uses an older version of the product development template. Update the repository workflow without changing the app or curriculum behavior on main.

**Requirements**

- Align the repository setup with the latest handbook, including the grouped, prioritized backlog and embedded change request template.
- Document one explicit acceptance for release and the Git workflow for publishing, verifying, and closing out a release.
- Preserve the Mid-B1 pilot scope, existing release archives, and the project-specific teacher instruction. Keep the guided lesson release on its dedicated branch.
```

## Implementation Plan

Migrate the backlog, update agent instructions and project links, and document release and recovery on the existing Git workflow. Verify the migration without including unrelated work.

## Development Updates

- After review of the setup update on main, the owner explicitly accepted the update for release as 0.2.1.

## Technical Decisions

- Keep archived records unchanged. Keep the pilot's shared requirements in a linked reference and its four increments in priority order in one backlog file.
- Keep main based on the 0.2.0 app. A setup-only release uses the next patch version, 0.2.1, without incorporating the separate 0.3.0 branch.
- Use the runtime version for PyInstaller's macOS bundle version so the package metadata and command-line version agree.
- Publish releases as Git tags on main, consistent with the project's release convention. Push the release candidate and the post-release archive as separate commits.

## Validation

- The full macOS test suite passed again on the 0.2.1 candidate: 71 tests. No behavior or curriculum changed.
- Verified the backlog item snapshot, migrated pilot tasks, local documentation links, and unchanged prior release archives.
- Built the arm64 macOS app with PyInstaller. Strict signature verification passed; the bundle metadata and packaged command-line version both reported 0.2.1. The packaged app launched offscreen and imported 688 active cards across 13 units on a temporary database. Windows and Linux packaging were not tested.

## Release

- Date: 2026-12-11
- Version or release reference: [v0.2.1](https://github.com/oliverkocsis/kurareo/tree/v0.2.1)
- Verified on GitHub at commit `5c65134a67bde8bea17b3d91e3290bc7bcd602be`.

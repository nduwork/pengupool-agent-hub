# Releases of this agent package

Version history and release steps.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-09-27 · session · release-v0.1.0

### Task — Release v0.1.0

- **Date**: 2026-09-27
- **Asked**: Ship the first release.
- **Done**: Committed, pushed and tagged v0.1.0; release notes reviewed.
- **Outcome**: DONE · review: ship (round 3)
- **Evidence**: Commit `bb6fcc5`; Reviews: `.pi/codex/review-release*.log` (local); `CHANGELOG.md` 0.1.0

## 2026-09-27 · session · release-v0.2.0

### Task — Release v0.2.0

- **Date**: 2026-09-27
- **Asked**: Ship context continuity + library.
- **Done**: Committed and released v0.2.0.
- **Outcome**: DONE
- **Evidence**: Commit `90f515b`; `CHANGELOG.md` 0.2.0

## 2026-09-28 · session · release-v0.3.0

### Task — Release v0.3.0

- **Date**: 2026-09-28
- **Asked**: Ship the Brave guides, LiteLLM briefing and first library entry.
- **Done**: Committed and released v0.3.0; added library entry L1 `litellm-gateway`.
- **Outcome**: DONE
- **Evidence**: Commit `531c7c4`; `LIBRARY.md` L1

## 2026-10-12 · session · release-v0.4.0

### Task — Release v0.4.0

- **Date**: 2026-10-12
- **Asked**: owner: "release the update".
- **Done**: CHANGELOG 0.4.0 and package.json 0.4.0; tagged v0.4.0, pushed main and tag, GitHub release created.
- **Outcome**: DONE
- **Evidence**: tag `v0.4.0`; `CHANGELOG.md` 0.4.0

## 2026-10-13 · session · release-v0.5.0

### Task — Release v0.5.0

- **Date**: 2026-10-13
- **Asked**: owner: "new release".
- **Done**: `CHANGELOG.md` 0.5.0 (the one-history-store change: per-subject logs, `research/` dropped, library items repointed, `library.py retarget`) and `package.json` 0.5.0; tagged `v0.5.0`; pushed `main` and the tag; GitHub release created from the CHANGELOG section.
- **Outcome**: DONE · the change this release ships was adversarially reviewed before the bump by a separate read-only reviewer (3 findings, all fixed); 57 tests pass.
- **Evidence**: tag `v0.5.0`; `CHANGELOG.md` 0.5.0; `gh release view v0.5.0`.

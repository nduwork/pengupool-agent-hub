# The research agent itself

Design, protocols, memory, logging and skills of this agent.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-09-27 · session · context-continuity

### Task — Context continuity (reuse vs refresh) + G5/G6 gates

- **Date**: 2026-09-27
- **Asked**: Owner asked how the agent should reuse or refresh context across sessions and subjects.
- **Done**: Wrote `references/context-continuity.md`, the context-ledger template, and the access-scope / not-retained rules.
- **Outcome**: DONE · review: 12 rounds → ship (round 13)
- **Evidence**: Reviews: `.pi/codex/review-context*.log`, `review-jev-default*.log` (local)

## 2026-09-27 · session · memory-protocol

### Task — Owner memory protocol + memory.py

- **Date**: 2026-09-27
- **Asked**: Owner asked for durable, owner-confirmed memory.
- **Done**: Built `docs/memory.md`, `templates/memory.md`, `memory.py` (lock + CAS + verify) and tests; ran adversarial reviews and addressed the findings.
- **Outcome**: DONE · review: no-ship ×3 → ship (round 5)
- **Evidence**: Reviews: `.pi/codex/adversarial-review.log`, `review-2..5.log` (local, gitignored)

## 2026-09-27 · session · research-agent-setup

### Task — Design the research agent

- **Date**: 2026-09-27
- **Asked**: Owner asked for an on-demand engineering research agent for the PenguPool session pool.
- **Done**: Researched PenguPool and existing research agents; wrote the plan (`docs/plan.md`) and survey (`docs/survey.md`).
- **Outcome**: DONE
- **Evidence**: `docs/plan.md`, `docs/survey.md`, `docs/orchestration.md`

## 2026-09-27 · session · research-library

### Task — Reusable research library

- **Date**: 2026-09-27
- **Asked**: Owner asked for a library of reusable findings that is never re-asked.
- **Done**: Built `LIBRARY.md`, `docs/library.md`, skill `research-library`, `library.py` (reserve/release/apply) and tests.
- **Outcome**: DONE · review: 11 rounds
- **Evidence**: Reviews: `.pi/codex/review-library*.log` (local)

## 2026-09-28 · session · brief-name-at-machine-fix

### Task — Record the name@machine routing-guard fix

- **Date**: 2026-09-28
- **Asked**: Update the positioning brief after the routing fix.
- **Done**: Updated the brief; merged PR #2.
- **Outcome**: DONE
- **Evidence**: Commit `5d226a8`; PR #2

## 2026-09-28 · session · publish-research-batch

### Task — Publish the 2026-09-28/29 research batch

- **Date**: 2026-09-28
- **Asked**: Commit the finished reports.
- **Done**: Committed the conference-note, pengutool, oh-tidepool and agent-comms reports; merged PR #1.
- **Outcome**: DONE
- **Evidence**: Commits `9e5c178`, `d31a511`, `3f4a520`; PR #1

## 2026-10-04 · session · offload

### Task — Offload: restructure research_agent to the skill-repo layout

- **Date**: 2026-10-04
- **Asked**: Owner: "redesign this repo and consolidate the current logs which are scattered"; then "do not
  ignore logs and memories, keep them follow the skill". Chosen approach: in place (not a new scaffold).

#### Sources read

- `research/INDEX.md` — one row per report task, incl. 11 not-retained delivery records (now retired).
- `CHANGELOG.md` — release history + a duplicated "research archive growth" list (list removed).
- `git log` (14 commits, PRs #1–#3) — setup, releases, publishing batches.
- `.step-status/*.state` (~30) — phase chain per past task (task names, dates).
- `.pi/codex/*.log` (~45) — adversarial review transcripts; verdicts summarised into the task logs.
- `LIBRARY.md` decision log — kept in place (library state, owned by `library.py`).
- `MEMORY.md` — kept in place, gitignored, unchanged except P3 below.

#### What went where

| Knowledge | Where |
| --- | --- |
| Method | `skills/research-agent/SKILL.md`, `skills/research-library/SKILL.md` (unchanged method; archive step now logs to `logs/`) |
| Owner preferences | `MEMORY.md` via `memory.py` |
| History | `logs/YYYY-MM-DD-<slug>.md` + `logs/INDEX.md` (39 backfilled task logs + this one) |

Doc pointers repointed: `AGENTS.md` (new rule 5: log every finished task), `README.md`, `docs/design.md`,
`templates/report.md`, `skills/research-agent/SKILL.md`, `references/context-continuity.md`, one report.
The archive-parity rule moved from `research/INDEX.md` into `logs/INDEX.md`.

#### Preferences

- **Kept**: [P3] When applying a skill, follow all of it — do not skip its logs or memory steps (owner: "yes").
- **Declined**: none. Existing P1–P2, R1–R3 untouched.

#### Not done

- Two untracked requester-private reports were not logged or committed.
- Linked `.claude/skills/research-agent` and `research-library` to `skills/` for Claude Code (owner: "yes").
- The owner moved the two private reports to the Trash themselves (the agent was blocked by a permission check).
- Nothing committed.

## 2026-10-10 · session · skill-repo-pool

### Task — skill-repo pool / worktree cleanup research

- **Asked**: organise skill repos and worktrees; this became a PenguPool feature (a skill-repo pool panel on the map, drag a repo onto the map to spawn a session, remove the worktree after merge).
- **Done**: routed the feature to pengutool-cc; researched prior art (logs/pengupool.md#agent-worktree-cleanup). On the owner's instruction, started a build (local WIP branch in pengutool, never pushed). Paused on an ownership conflict; the owner chose pengutool-cc to build.
- **Outcome**: research delivered; build handed to pengutool-cc.

## 2026-10-12 · session · consolidate-logs

### Task — consolidate not-retained delivery logs; version scheme fix

- **Asked**: owner approved round-2 plan 1.3 ("proceed on my behalf") and asked for consistent versioning using the latest decided approach.
- **Done**: merged 11 `not-retained-report-N` logs into `logs/not-retained-deliveries.md` (one dated section each) with a single INDEX row, and amended AGENTS rule 5, the INDEX header and docs/design.md to match. Plan §0.1 (keep each repo's scheme) went to pengutool-cc, which applied it in PR #91 (9895b3f; research_agent's next release would be v0.4.0).
- **Outcome**: merged to `main` as 158dede (branch deleted); tests pass; every INDEX row has its log file and every log file has a row.
- **Review**: review-agent (rq-review-158dede) found 1 medium + 3 low; all fixed in the follow-up commit (skill logging step names the deliveries log; summary row is updated in place and sorted by end date; INDEX header wording; stale branch note).

## 2026-10-13 · session · skill-repo-layout

### Task — Drop the research/ archive; follow the skill-repo layout (one log per subject)

- **Asked**: owner: "I don't think you need a separated research folder; should just follow the skill-repo best practise" — asked back on the one thing the repo could not decide (how to regroup the existing history) and chose **group into ~8 subject logs**.
- **Done**: folded 37 per-task logs + 24 reports into 8 subject logs under `logs/` (one file per subject; entries `## YYYY-MM-DD · session · <slug>`, the finding under `### Report —`), rebuilt `logs/INDEX.md` as `Subject | Log | Started | Last updated`, moved the JEV question pack to `logs/decision-models.pack.v1.json`, and removed `research/`. Updated every place the old convention was written down: `AGENTS.md` rules 4/5/7 + Conventions, `README.md` layout, `docs/{design,library,memory,plan}.md`, both skills and their references, `templates/{report,library-entry}.md`, `library.py` (item rule is now `logs/<subject>.md#<entry-slug>`; new `retarget` command that repoints entries, refreshes the fingerprint and the boilerplate header), and `tests/test_library.py`.
- **Outcome**: DONE · line-level audit of the migration found 0 lost content lines; 407,330 → 413,466 bytes; 57 tests pass; the four library entries now resolve to real log entries. An independent reviewer (separate context, read-only) checked the migration against `git HEAD`: no content loss, INDEX/library/docs consistent; its 3 findings — a stale *Last updated* cell, a duplicated phrase in `research-library/SKILL.md`, and a dead `/research/private/` ignore — are fixed.
- **Evidence**: `logs/INDEX.md`; `python3 -m unittest discover -s tests` (57 tests, OK); `git show --stat` on the migration commit.

# Reusable research library

_Owner: nduwork_

**Read-only archive (frozen 2026-10-21).** Earlier reusable findings, each pointing at a
`logs/<subject>.md` entry. Read it for prior findings; never write it. New reusable findings are
marked in reports, which PenguPool records (skill `research-library`).

_Last reviewed: 2026-09-27_

## Entries

### [L1] LiteLLM is an MIT LLM gateway + SDK for 100+ providers
- **Key**: `litellm-gateway` · **FP**: `88c946430831` · **Scope**: public · **Added**: 2026-09-28
- **Item**: `logs/datasources.md#litellm-briefing`
- **Reusable for**: reusable for any multi-provider / model-routing / LLM spend-control decision · **Tags**: llm,gateway,routing,licence

### [L2] Multica: headless agent task board vs live session pool
- **Key**: `multica-agent-orchestration` · **FP**: `0985feead3fc` · **Scope**: public · **Added**: 2026-10-12
- **Item**: `logs/pengupool.md#multica-standalone`
- **Reusable for**: daemon/thin-client split, worktree-per-task GC and licence limits for any agent-orchestration tool · **Tags**: agents,orchestration,worktree,licence,ui

### [L3] Claude Code usage attribution is turn-scoped, not the skill's own cost
- **Key**: `claude-code-skill-attribution` · **FP**: `24f9573af2f6` · **Scope**: public · **Added**: 2026-10-13
- **Item**: `logs/claude-code-cost.md#claude-code-usage-attribution`
- **Reusable for**: read any coding-agent usage or cost report correctly: a skill's share counts every request the rest of the turn makes after the skill loads, so a skill loaded late in a long turn owns the tail · **Tags**: claude-code,usage,attribution,cost,measurement

### [L4] Claude Code spend is prompt size times request count
- **Key**: `claude-code-token-efficiency` · **FP**: `7316a7589408` · **Scope**: public · **Added**: 2026-10-13
- **Item**: `logs/claude-code-cost.md#claude-code-token-efficiency`
- **Reusable for**: gives the priority order for any agent-harness cost work and names the real knobs: cap context per task, match model to work, trim the standing prefix, use the autocompact window and hooks rather than a model in the loop · **Tags**: claude-code,cost,context,tokens,hooks

## Pending






## Decision log

- 2026-09-28 — added L1 `litellm-gateway` logs/datasources.md#litellm-briefing

- 2026-10-10 — skipped `agent-worktree-cleanup` `485fbaf5c32c`

- 2026-10-12 — added L2 `multica-agent-orchestration` logs/pengupool.md#multica-standalone

- 2026-10-13 — added L3 `claude-code-skill-attribution` logs/claude-code-cost.md#claude-code-usage-attribution

- 2026-10-13 — added L4 `claude-code-token-efficiency` logs/claude-code-cost.md#claude-code-token-efficiency

# Claude Code usage and cost

Usage accounting, attribution and token-spend reduction for Claude Code.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-10-13 · session · claude-code-token-efficiency

### Task — Systematic token-spend reduction for Claude Code

- **Asked**: owner: "is there a way to systematically improve this? avoid wasting tokens?"
- **Done**:
  - Measured all 79 local transcripts: 15,856 requests, 3.68B tokens, ≈$823 at Opus/Sonnet list prices.
  - Banded cost by request prompt size: 66.1% of spend in requests already over 200k; 92% of spend in sessions that ever crossed 200k; top 8 sessions = 76%.
  - Measured the standing prefix: median first-request prompt 35,491 tokens → 664M tokens (18% of all tokens) of pure re-read; skill listing 29,880 B ≈ 7,470 tokens over 85 entries.
  - Checked the primary docs for the documented levers (/clear, compaction, /skill-doctor, /context, subagents, hooks, /mcp, status line, OTel, --max-budget-usd) and confirmed there is **no** >200k rate cliff on Claude 4.6+ (only Haiku 5.5 is length-priced), so the fix is context shape, not pricing.
  - Report: logs/claude-code-cost.md#claude-code-token-efficiency
- **Outcome**: DONE · High on measurements and docs, Medium on modelled savings. Ranked levers: cap context per task; Sonnet for non-architectural work (2× rate, ≈$398 here); trim the 35k standing prefix; delegate bulk work to subagents; instrument with a context meter.
- **Follow-up asked** (same day): "so we can use typesafe ai to decide when to cut the context?" → No for the *when*: `/autocompact` (100K–1M window) or `autoCompactWindow` is the knob, `PreCompact`/`PostToolUse` hooks are the in-turn nudge, and a Jev call would be a remote dependency in the control path (contradicting MEMORY.md R2). The semantic part that could justify Jev is *what to keep* (TypeSafe's own basic-memory pattern), which is not the bottleneck. Section appended to the same report.
- **Memory ritual**: nothing qualifies (no generalizable owner preference or restriction stated). **Library**: indexed as L4 `claude-code-token-efficiency` → `logs/claude-code-cost.md#claude-code-token-efficiency` (owner: "add", 2026-10-13).

### Report — Systematic token-spend reduction for Claude Code (measured on 15,856 local requests)

- **Request**: owner, in person: "is there a way to systematically improve this? avoid wasting tokens?" · **Requester**: nduwork (owner) · **Date**: 2026-10-13
- **Status**: DONE · **Effort**: standard · **Confidence**: High on measured local numbers and docs; Medium on savings estimates (modelled, not A/B tested)
- **Access scope**: public (mechanism, docs and aggregate numbers; no repo content)

### TL;DR
Yes, and the levers are ordered by arithmetic, not by taste: cost ≈ Σ over requests of (prompt size) × (per-token price). On this machine **66% of the list-price spend sits in requests whose prompt already exceeded 200k tokens**, and **92% of it is in sessions that ever crossed 200k**. So the systematic fixes are, in order: (1) stop letting a session's context grow without bound — `/clear` between tasks; (2) stop paying Opus rates for mechanical work; (3) shrink the ~35k-token standing prefix that every request re-reads (skills/plugins/MCP/subagents — the skill listing alone is 7.5k tokens); (4) measure with a context meter rather than by feel.

### Recommendation
1. **Cap context per task (largest, cheapest win).** Adopt a rule — clear at ~100–150k — and put a live meter in the status line (`context_window.used_percentage`, documented). Split long builds into a goal-sized session each; `/rename` before `/clear`, `/resume` to return. Expected: removes most of the 66% band, i.e. the majority of a four-figure list-price spend.
2. **Match model to work.** 96.7% of the Anthropic spend here is Opus. The same token counts on Sonnet 5.5 are **2× cheaper** (Opus 5.5 $4/$20 vs Sonnet 5.5 $2/$10 per MTok) → ≈ **$398 of $823**. Use `/model` per session, `model: haiku` for exploration subagents, and reserve Opus for architecture.
3. **Trim the standing prefix.** Median first-request prompt here is **35,491 tokens** (system prompt + tool schemas + skill listing + CLAUDE.md); summed over 15,495 requests it is **664M tokens (18% of everything)**. The skill listing is 29,880 B ≈ **7,470 tokens over 85 entries**, re-read on every request. Run `/skill-doctor`, turn off unused skills (`skillOverrides`, `/plugin`) and MCP servers (`/mcp`), keep subagent descriptions short (Claude Code warns above 15,000 combined).
4. **Keep skills late and lean.** "[Once a skill loads, its content stays in context across turns](skills.md#skill-content-lifecycle)" and is re-attached after compaction (first 5,000 tokens each, 25,000 combined). Loading a large skill early makes it a recurring cost for the rest of the session; the `typesafe-ai` case is exactly that (see `2026-10-13-claude-code-usage-attribution.md`).
5. **Push bulk work out of the main context.** Subagents run in their own window and return only a summary (they still count toward limits, so this buys *context shape*, not free tokens). Hooks with `updatedInput` can filter tool output before it lands in context; code-intelligence plugins replace grep+read chains.
6. **Instrument, don't guess.** `/usage` (`d`/`w`), the `Prompt cache (main)` line (misses = wasted re-caching), `/context` (what is using space), `/skill-doctor` (per-skill cost), `/insights` (behaviour report), OpenTelemetry export for per-user metrics, `--max-budget-usd` as a hard stop, and the bundled `cost-optimize` skill.

### Findings

#### F1 — The cost model, measured
- **The spend is concentrated in big contexts** — **High** — all 79 local transcripts: 15,856 requests, 3.68B tokens; list-price estimate **$823** for Anthropic models (Opus $796, Sonnet $26).
  | Request prompt size | requests | cost | share |
  | --- | --- | --- | --- |
  | < 50k | 640 | $14 | 1.7% |
  | 50–100k | 3,044 | $88 | 10.7% |
  | 100–200k | 4,831 | $177 | 21.5% |
  | **> 200k** | **7,341** | **$544** | **66.1%** |
- **It is a few sessions, not a habit of count** — **High** — the top 8 sessions are 76% of the total; **92% ($758) is in sessions that ever exceeded 200k**. Largest: 1,286 requests, 749k peak context, $172.61.
- **No >200k surcharge on these models** — **High** — `platform.claude.com/docs/en/about-claude/pricing.md:220-224`: Claude 4.6+ (excluding Haiku 5.5) include the full 1M context "at standard pricing… a 900k-token request is billed at the same per-token rate as a 9k-token request". So the >200k band costs more only because the prompt is bigger, not because of a rate cliff. Do not chase a rate fix.

#### F2 — The standing prefix every request re-reads
- **Median first-request prompt: 35,491 tokens** (p10 5,017, p90 48,789) = system prompt + tool schemas + skill listing + CLAUDE.md. Multiplied over 15,495 requests: **664M tokens = 18% of all tokens**. — **High** (first-request prompt size per session, sessions with ≥20 requests)
- **Skill listing: 29,880 bytes ≈ 7,470 tokens, 85 entries**, an `attachment` of type `skill_listing` present in context on every request. `typesafe:typesafe-ai`'s own entry is 682 B (~170 tokens). — **High**
- **Docs agree on the mechanism** — **High** — `costs.md` ("Reduce token usage"): "Token costs scale with context size"; skills.md:375: "Once a skill loads, its content stays in context across turns, so every line is a recurring token cost"; skills.md ("Find unused skills"): "Every skill in the skill listing adds to your context on every turn, whether or not Claude ever uses it."

#### F3 — Model mix
- 9,654 of 15,856 requests (2.09B tokens, **96.7% of the cost**) ran on `claude-opus-5-5`; 619 requests on Sonnet 5.5; the rest on non-Anthropic providers. — **High**
- Opus 5.5 → Sonnet 5.5 is exactly **2×** on all four token classes (input $4→$2, output $20→$10, cache write $5→$2.50, cache read $0.20→$0.10). — **High** — `docs.claude.com/en/docs/build-with-claude/prompt-caching.md:239` (accessed 2026-10-13).

#### F4 — Mechanisms that shape context (all documented)
- **Auto-compaction** clears older tool output first, then summarises; a "Compact Instructions" section in CLAUDE.md or `/compact <focus>` steers it; thrashing stops it. — **High** — `how-claude-code-works.md:136-143`.
- **Subagents** keep exploration out of the main window and "count toward the same usage limits"; descriptions eat context with a 15,000-token warning. — **High** — `sub-agents.md:9-27,45-59`.
- **Hooks can preprocess** before content enters context (documented `PreToolUse` + `updatedInput` example filtering test output). — **High** — `costs.md#offload-processing-to-hooks-and-skills`.
- **MCP tool definitions are deferred** by default; `/mcp` disables servers. — **High** — `costs.md`.
- **Status line** exposes `context_window.used_percentage`, `context_window.current_usage`, `exceeds_200k_tokens`. — **High** — `statusline.md:186-191`.

#### F5 — Where this owner's waste actually is
- **Long autonomous turns**: one `/goal` + Stop-hook turn ran 32 minutes and 500+ requests (see the attribution report). Cost scales with requests × prompt size, so an unbounded turn is the worst case. — **High**
- **Skill loaded mid-turn**: the skill's own content is trivial, but the tail of the turn is credited to it; the *real* cost is the tail's context re-reads. — **High**
- **Compaction misses**: re-caching a large prefix is visible in `/usage`'s `Prompt cache (main)` line ("misses … tokens re-cached") — worth watching per session. — **Medium** (feature documented; not measured here)

### Levers, ranked by expected effect on this data

| # | Lever | Mechanism | Expected effect here |
| --- | --- | --- | --- |
| 1 | Cap context per task (`/clear` at ~100–150k, split tasks) | removes requests in the >200k band | largest — 66% of spend sits there |
| 2 | Sonnet 5.5 for non-architectural work | 2× rate on all classes | ≈ $398 of $823 |
| 3 | Trim skills/plugins/MCP/subagent descriptions | shrinks the 35k standing prefix | 7.5k listing ≈ 116M tokens across 15.5k requests |
| 4 | Delegation to subagents for search/log work | keeps main prompt flat | indirect, compounding |
| 5 | Hooks/LSP instead of dumping output and blind reads | fewer tokens added per request | per-task |
| 6 | Instrument (`/skill-doctor`, `/context`, `/insights`, OTel, `--max-budget-usd`) | makes the others verifiable | prevents regression |

### Can TypeSafe/Jev decide *when* to cut the context? (added 2026-10-13)
**No for the "when", and it is not the bottleneck.** The trigger is a threshold on a number Claude Code already tracks, and that number is exposed as a setting; the only semantic part is *what to keep*, which is a different question.

- **The "when" is a built-in knob, not a judgment** — **High** — `model-config.md#set-the-auto-compact-window`: `/autocompact` accepts a window from **100K to 1M tokens** (per model; `autoCompactWindow` in settings for every model, `--autocompact` per launch, `CLAUDE_CODE_AUTO_COMPACT_WINDOW` in scripts). `context-window.md:1617-1625`: "Claude Code compacts automatically as you approach the limit… **Compact earlier**: run `/autocompact`".
- **The in-turn nudge is a hook, not a model** — **High** — `hooks.md`: `PreCompact` fires with matcher `manual|auto` and *can block* compaction (lines 65, 313, 981); `UserPromptSubmit`/`PostToolUse` can inject `additionalContext` (≤10,000 chars, lines 1017, 1078-1117). A shell one-liner reading the transcript beats a network call.
- **A Jev call would sit in the control path** — **High** — `docs.typesafe.ai/api.md`: `POST https://api.typesafe.ai/v1/systemone`, `Authorization: Bearer <API_KEY>`. Remote, metered, and a new failure mode exactly when the decision comes due.
- **The owner's own rule already forbids it** — **High** — `MEMORY.md` R2: "Prefer the lightweight, deterministic path for agent-internal decisions; do not add a model/service dependency (e.g. a Jev-style evaluator) unless a measured misfire justifies it — and keep such calls out of the routing path."
- **It would not have fired on the expensive turn** — **High** — that turn ran 32 minutes with no user prompt (see `2026-10-13-claude-code-usage-attribution.md`); a "should I clear?" judge placed at turn boundaries is never consulted. Cutting only pays at boundaries, and the prompt-size arithmetic is what decides there.
- **Where a Jev judgment could earn its place** — **Medium** — *what to keep*: TypeSafe patterns this itself as "Basic memory — let Jev decide which requests and answers are worth remembering" (`docs.typesafe.ai/cookbooks/basic_memory.md`). That is semantic, off the critical path, and unrelated to the 66% band, which is prompt size × request count.
- **If you still want it, the safe shape** — **Medium (inference)** — keep the deterministic rule authoritative; let the model only supply a hint (e.g. "this looks like a new task") that the rule may ignore, with fail-open on timeout, and never on the token-threshold path.

### Open questions / unknowns
- Savings in rows 1 and 4 are **modelled from the band distribution, not A/B tested**; a two-week trial with a status-line meter would settle them.
- Whether the plan-limit weighting matches list-price ratios (unverified; the attribution code sums raw tokens).
- How much of the >200k band is *unavoidable* for a single large refactor — not measured; a per-task baseline is needed before claiming the ceiling.

### Next actions
- [ ] Add a status line showing context % and cost (`/statusline`), and set a personal clear-at threshold — owner.
- [ ] Run `/skill-doctor` and `/context`; turn off unused plugin skills and MCP servers — owner.
- [ ] Default new sessions to Sonnet 5.5; switch to Opus deliberately — owner.

### Provenance
- Local scan: `~/.claude/projects/**/*.jsonl` (79 files) → 15,856 usage-bearing requests; per-request prompt size = cache_read + cache_creation + input; list prices from the prompt-caching pricing table.
- Skill listing attachment measured in `…/projects/-Volumes-DATA-repos-pengupool2/30b7305b-….jsonl` (`attachment.type == "skill_listing"`, 29,880 B, skillCount/names present).
- Follow-up (same day): `code.claude.com/docs/en/{hooks,commands,model-config,context-window}.md`; `docs.typesafe.ai/{api,llms.txt,cookbooks/basic_memory}`.
- Docs read 2026-10-13: `code.claude.com/docs/en/costs.md` (Track your costs, Reduce token usage, Plan usage breakdown), `…/skills.md` (skill listing, content lifecycle, skill-doctor), `…/how-claude-code-works.md` (When context fills up), `…/sub-agents.md`, `…/statusline.md`, `platform.claude.com/docs/en/about-claude/pricing.md` (Long context pricing), `docs.claude.com/en/docs/build-with-claude/prompt-caching.md` (price table, multipliers).

## 2026-10-13 · session · claude-code-usage-attribution

### Task — Why /usage credits typesafe-ai with 66% of a day's tokens

- **Asked**: owner: "my claude code usage says a lot came from the /typesafe:typesafe-ai skill — investigate; typesafe-ai was supposed to save tokens".
- **Done**:
  - Decompiled the attribution rule from the installed Claude Code 2.1.299 binary (Bun bundle): the panel sums cache-read + cache-write + input + output per request tagged with `attributionSkill`; the tag is set from the query source plus the skill in effect.
  - Scanned all 79 local transcripts: 2305 skill-attributed assistant entries in 20 sessions; 100% sit in a turn where that skill was invoked → attribution is turn-scoped, not session-scoped.
  - Isolated the source of the number: one session (pengupool2, opus, 2026-10-14T03:32–03:50Z) with 115 attributed requests = 38.07M tokens = 66.3% of the last-24h total (4.1% of the last 7 days). The skill loaded 14 minutes into a single 32-minute autonomous turn, at a 233k-token context, growing to 398k.
  - Measured the skill's own footprint: SKILL.md 10 040 B (~2.5k tokens) + two doc fetches (~3k) ≈ 0.8% of what it is credited with.
  - Report: logs/claude-code-cost.md#claude-code-usage-attribution
- **Outcome**: DONE · High confidence. The tokens are real, the label is not: the skill was loaded late in a huge Opus turn and is credited with the rest of that turn. Lever is turn shape (load skills early / start big turns fresh), not the skill. `typesafe-ai` is authoring guidance — it cannot cut Claude Code token use.
- **Memory ritual**: nothing qualifies (no generalizable owner preference or restriction stated). **Library**: indexed as L3 `claude-code-skill-attribution` → `logs/claude-code-cost.md#claude-code-usage-attribution` (owner: "add", 2026-10-13; key reserved before applying).

### Report — Why `/usage` blames the `typesafe-ai` skill for 66% of a day's token usage

- **Request**: owner, in person: "my claude code usage says a lot came from the /typesafe:typesafe-ai skill — investigate; typesafe-ai was supposed to save tokens" · **Requester**: nduwork (owner) · **Date**: 2026-10-13
- **Status**: DONE · **Effort**: standard (deep on the one mechanism) · **Confidence**: High (docs + decompiled attribution code + the owner's own transcripts)
- **Access scope**: public (mechanism and anonymised numbers only; no repo content)

### TL;DR
The skill did not consume those tokens. Claude Code's `/usage` "Attribution" labels **every request in the turn that still carries the skill's instructions in context** with that skill's name. The skill was loaded 14 minutes into one single 32-minute autonomous Opus turn, when the context was already **233k tokens**; the 115 requests after the load re-read that context and add up to **38.1M tokens = 66.3% of the last 24 hours** (4.1% of the last 7 days). The skill's own contribution was about **5.5k tokens of new context** (~0.8% of what it is credited with). So the number is real usage, but it belongs to the rest of that turn, not to the skill.

### Recommendation
- Read the Day/Week toggle before the number: press `w` in `/usage`. On the Week view `typesafe-ai` is 4.1%, not 66%.
- The lever is turn shape, not the skill: this turn re-read a 233k→398k context on **every one of 115 requests**. Loading a skill late in a long autonomous turn hands it the whole tail. Invoke skills early in a turn, or run big authoring turns in a fresh session (`/clear` first).
- Run `/skill-doctor` (v2.1.252+, local machine) for the honest per-skill cost: it reports context cost and invocation counts per skill.
- Do **not** expect `typesafe-ai` to cut Claude Code token usage. It is authoring guidance for building TypeSafe/Jev integrations; the savings, if any, land in the product you build, not in the session that builds it.

### Findings

#### Q1 — What does the `/usage` attribution actually count?
- **Definition** — **High** — `code.claude.com/docs/en/costs.md:58-60` (accessed 2026-10-13): `/usage` shows "**Attribution**: recent usage attributed to skills, subagents, plugins, and individual MCP servers, each shown as a percentage of the total. An MCP server's share counts only the requests that consumed one of its tool results." The same page states the window is `d` = last 24 hours, `w` = last 7 days, the figures are approximate, and they are "computed from local session history on this machine".
- **Documented precedent for over-attribution** — **High** — same page: "Before v2.1.222, after one call to an MCP server, Claude Code attributed every subsequent request to that server, **overstating its share**." The model was already known to over-attribute; MCP was fixed, skill attribution keeps the "requests that carry it in context" shape.
- **The counting rule, from the binary** — **High** — installed Claude Code 2.1.299, `/Users/nduwork/.local/share/claude/versions/2.1.299` (Bun single-file, embedded JS extracted with `strings -a`):
  ```js
  function Xt(e,n){ if(!n.attributionSkill) return;
    e.set(n.attributionSkill,(e.get(n.attributionSkill)??0)+n.cached+n.cacheCreate+n.uncached+n.output) }
  ```
  i.e. per request that carries `attributionSkill`, the panel adds **cache-read + cache-write + input + output, unweighted**. Cache reads dominate that sum, so a huge context re-read inflates a skill's share.
- **Where the name comes from** — **High** — same binary: `function E(t,i,n){ … if(ns(t)==="main"&&n) return A(n); return {} }` and `function A(t,i){ if(!t) return i?{attributionPlugin:i}:{}; let n=Pvo(t)??i; return {attributionSkill:t,…} }`. The attribution is derived from the query source plus the skill currently in effect; each assistant transcript entry then stores `attributionSkill`/`attributionPlugin`, and the scan reads those back.
- **Scope of the window (measured)** — **High** — across all 79 local transcripts, **2305** assistant entries carry an `attributionSkill`, and **every one** sits in a turn in which that skill was invoked (Skill tool call or `/skill`-style command). No case was found of a skill still attributing requests in a later turn. So: skill attribution = *from the invocation to the end of that turn*.

#### Q2 — Why 66% for `typesafe:typesafe-ai`?
- **It is one session.** All 115 attributed entries are in a single session, `…/projects/-Volumes-DATA-repos-pengupool2/30b7305b-….jsonl` (Claude Code 2.1.296, `claude-opus-5-5`, 2026-10-14T03:32–03:50Z). — **High**
- **The turn was already enormous before the skill existed.** The session has 2 user prompts; the last (`/goal …finish building prototype…`, plus a session-scoped Stop hook) is at row 23/994, and the turn then ran **03:18:28→03:50:44 (~32 min, 994 rows)**. The skill was invoked at **03:32:02** (row 536), i.e. 14 minutes in, on a request whose usage was `input 2, cache_creation 2 090, cache_read 233 213, output 140`. Pre-skill the turn had already spent 17.3M cache-read tokens. — **High**
- **What the skill is credited with.** 115 requests, `cache_read 37 271 677`, `cache_creation 396 987`, `input 230`, `output 399 348` → **38.07M raw tokens = 66.3%** of the last-24h total (57.4M; the only other session is 1.4M). First attributed request already reads 235 303 cached tokens; the last reads 397 966. 98.0% of the credited total is cache-read of a context that pre-existed the skill. — **High**
- **Weighting sensitivity.** Raw is 66.3% of the day. At Opus 5.5 list prices (input $4, 5m cache write $5, cache read $0.20 — 0.05x on this model — output $20 per MTok, per `docs.claude.com/.../prompt-caching.md:239`) the share is **62.6%**. So the spend is real, not a cache-read artefact. In those list prices the session cost ≈ **$27.13**, of which the attributed tail ≈ **$17.43** and the skill's own marginal addition ≈ **$0.10**. — **High** (arithmetic on the numbers above; list prices, not plan-limit weights)
- **Window sensitivity.** Last 7 days: 922.5M raw tokens, `typesafe-ai` **4.1%**. Last 24h: **66.3%**. If the panel showed "a lot", it was the Day view. — **High**

#### Q3 — What did the skill itself actually add?
- **Instructions**: `SKILL.md` = 10 040 bytes ≈ **2.5k tokens**, loaded once at the invocation. — **High** (`wc -c`, `/Users/nduwork/.claude/plugins/cache/typesafe-ai/typesafe/0.5.7/skills/typesafe-ai/SKILL.md`)
- **Live docs it asks for**: the skill says to read `docs.typesafe.ai`, and the agent did — 2 `curl` fetches whose tool results were 8 825 B and 3 260 B ≈ **3k tokens**. No repeated per-turn fetching. — **High**
- **Its true marginal footprint**: ~5.5k tokens of new context, re-read by the remaining ~114 requests ⇒ ≈ **0.3M cache-read tokens ≈ 0.8%** of the 38.07M credited to it. — **High** (arithmetic from the numbers above)
- **Standing per-turn cost of the listing**: the plugin-skill listing entry for `typesafe:typesafe-ai` is 682 B (~170 tokens) and sits in the system prompt, re-read every request; the docs say "Every skill in the skill listing adds to your context on every turn, whether or not Claude ever uses it" (`skills.md`, "Find unused skills"). Small, but it is the only cost that is genuinely the skill's. — **High**

#### Q4 — Does `typesafe-ai` "save tokens"?
- **It cannot save Claude Code tokens at authoring time.** The skill is a build-time instruction set: it teaches the agent to design and write TypeSafe/System One (Jev) integrations. Any savings from Jev are *runtime* savings inside the application being written (fewer generative LLM calls in the product), not a reduction of the Claude Code session that writes it. — **High** — `SKILL.md` (read in full) + `README.md` of the plugin.
- **It did not misbehave here.** No loop, no repeated doc fetching, no spawning: 35 Bash + 18 Write calls in the attributed window, all ordinary implementation work on `internal/pool`. — **High**

### Open questions / unknowns
- Whether the attribution window is exactly "to the end of the turn" or "until the next user prompt / compaction": my transcript evidence cannot separate those (the sampled session had no prompt after the load). A disposable session that loads a skill and then waits would settle it.
- The panel's exact time-cut (the code reads `Date.now()-<window>`; the constant was not resolved). The doc states Day = 24h.
- Whether plan-limit weighting differs from the unweighted token sum the code uses for the attribution rows. Unverified; the code sums raw tokens.
- Whether a *subagent* inherits the parent skill's attribution (sidechain entries were counted separately here).

### Next actions
- [ ] Run `/skill-doctor` and compare its per-skill numbers with `/usage` (`d` vs `w`) — owner.
- [ ] If the aim is real token savings for AI features, decide the delegation shape: TypeSafe calls live in the *product*; agent-side judgment calls stay out of the routing path. — owner (note MEMORY.md R2).

### Provenance
- Decompiled rule: `strings -a /Users/nduwork/.local/share/claude/versions/2.1.299` → 442 144 lines; matches for `attributionSkill` (30), `function Xt`, `function E(t,i,n)`, `bySkill`.
- Transcripts scanned: `~/.claude/projects/**/*.jsonl` (79 files) with `json`; 2305 attributed assistant entries across 20 sessions.
- The session measured: `~/.claude/projects/-Volumes-DATA-repos-pengupool2/30b7305b-8ba2-4f11-b96f-2f8687ae93c7.jsonl` (994 rows; Skill call at row 536; first attributed row 547; 4 4M→38M split).
- Docs: `https://code.claude.com/docs/en/costs.md` (lines 58-60), `https://code.claude.com/docs/en/skills.md` ("Find unused skills"), accessed 2026-10-13.
- Versions: Claude Code 2.1.296 (session), 2.1.299 (installed binary); plugin `typesafe@typesafe-ai` 0.5.7 (commit `65a39f393687675ce170e6094757de20370365b9`), MIT.

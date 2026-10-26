# PenguPool and pengutool

Architecture, harness choice, terminal, comms and prototypes for the PenguPool product line.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-09-28 · session · terminal-repaint-survey

### Task — Terminal repaint/flicker survey (VS Code × tmux × agent TUI × xterm.js)

- **Date**: 2026-09-28
- **Asked**: Research request from **pengutool**.
- **Done**: Wrote the report `logs/pengupool.md#terminal-repaint-survey`.
- **Outcome**: DONE · confidence: High (threads); Medium (which explains the symptom)
- **Evidence**: Report: [`logs/pengupool.md#terminal-repaint-survey`](../logs/pengupool.md#terminal-repaint-survey)

### Report — Terminal repaint/flicker survey (VS Code × tmux × agent TUI × xterm.js)

- **Request**: `pengutool-terminal-repaint-survey-1` · **Requester**: pengutool · **Date**: 2026-09-28
- **Status**: DONE · **Effort**: deep dive
- **Confidence**: High that these are the relevant public threads (primary GitHub issues/man and an official vendor doc
  opened); Medium on which one explains *their* symptom (inference from their measurements, not reproduced here).
- **Access scope**: public.

Context: pi 0.87.1 / Claude Code TUIs in tmux 3.6a (`-L pengupool-pi`), a VS Code integrated terminal attached as a
**grouped view** (`pv-ext-<id>`), windows `window-size latest`; idle panes 0 bytes, busy panes ~17 fps
`ESC[?2026h…ESC[?2026l` line-level frames, **zero** tmux resize events, `refresh-client` never called.

### TL;DR

The public evidence points at an **application-driven full/differential redraw**, not a tmux resize. Every strong
match is an **agent-TUI redraw bug** (pi and Claude Code both have exact ones), and the "in-place, no flash"
behaviour is explained by the **synchronized-update (DEC 2026)** frames you measured. tmux `latest` +
`aggressive-resize` can only repaint when the window size *actually changes* — consistent with your zero resize
events — so it is a real risk in a grouped setup but not the observed trigger. VS Code and the xterm.js bugs below
are the same code path (VS Code's terminal *is* xterm.js), and the documented fix there is
`terminal.integrated.gpuAcceleration: "off"`.

### 1. VS Code integrated terminal — repaint / flicker / GPU acceleration

- **microsoft/vscode#122718** — "Terminal text is blurred whenever it's newly launched." Maintainer
  (@meganrogge) workaround: *"Try turning off `terminal.integrated.gpuAcceleration`"*; @Tyriar: *"Workaround is to
  move off the webgl renderer using the `terminal.integrated.gpuAcceleration` setting."* (The older
  `terminal.integrated.rendererType: canvas` was removed.) <https://github.com/microsoft/vscode/issues/122718>
- **microsoft/vscode#313691** — "Unstable terminal rendering with GPU acc, Linux F43 post-electron update" —
  Linux/Wayland, regression between VS Code **1.112 → 1.118.1**: glyphs misaligned/drifting. Workarounds that
  resolve it: `"terminal.integrated.gpuAcceleration": "off"`, `code --disable-gpu`, `code --ozone-platform=x11`.
  <https://github.com/microsoft/vscode/issues/313691>
- **microsoft/vscode#232612** — "Terminal cursor flickering and jumping between lines" (Windows; closed
  info-needed). Notable because the reporter had **already disabled GPU acceleration without luck** — i.e. turning
  WebGL off is not a universal fix. <https://github.com/microsoft/vscode/issues/232612>
- Also in the same result set (titles only, GPU-accel-adjacent): #238088 "New integrated terminals are never
  GPU-accelerated"; #121244 terminal black/crash. <https://github.com/microsoft/vscode/issues/238088> ·
  <https://github.com/microsoft/vscode/issues/121244>
- **Verdict:** `terminal.integrated.gpuAcceleration: "off"` (canvas/dom renderer) is the documented workaround for a
  class of VS Code terminal rendering artifacts; it is worth a controlled A/B against your grouped view.

### 2. tmux `window-size` / `aggressive-resize`

Primary source — tmux(1): <https://man.openbsd.org/tmux.1>

- `window-size largest | smallest | manual | latest`: *"If set to `largest`, the size of the largest attached
  session is used; if `smallest`, the size of the smallest. If `manual`, the size of a new window is set from the
  `default-size` option and windows are resized automatically. With `latest`, tmux uses the size of the client that
  had the most recent activity."* — the default is **`latest`** (since tmux 3.2; previously `smallest`).
- `aggressive-resize on|off`: *"Aggressively resize the chosen window… resize the window to the size of the smallest
  or largest session (see the `window-size` option) for which it is the current window, rather than the session to
  which it is attached. **The window may resize when the current window is changed on another session**; this option
  is good for full-screen programs which support `SIGWINCH` and poor for interactive programs such as shells."*
- Implementation — `resize_window()` calls `layout_resize`, `window_resize`, then **`server_redraw_window(w)`** and
  notifies `window-layout-changed` / `window-resized`:
  <https://github.com/tmux/tmux/blob/db115c6b/resize.c>
- The classic **stale per-window size** report: tmux not tracking a client resize is the `window-size manual`
  symptom; unset it (`:set-option -u window-size`), or `tmux attach -d`. iTerm2's control mode sets `manual` and it
  sticks. <https://stackoverflow.com/questions/30850467/> (see also the tmux FAQ-adjacent answers there)
- **Verdict:** with `latest`, a size change on *whichever client was most recently active* resizes the shared
  window (and full-redraws it); `aggressive-resize` decides whether that follows the *current window* across
  sessions. But tmux only does this when the size differs — so it predicts a resize event, which you did **not** see.
  If you want the grouped VS Code view to stop influencing size, `window-size largest` (or `aggressive-resize off`)
  is the documented lever.

### 3. Agent TUIs (Claude Code, pi) — flicker / excess redraw in tmux

**pi** (this harness! — public issues exist, older versions):
- **earendil-works/pi#4785** — "off-screen spinner triggers `fullRender(true)` at 80 ms intervals causing flicker in
  small panes." Root cause: `doRender()` diffs from index **0**; spinner ticks in scrolled-out lines tick at 80 ms
  and trip `firstChanged < prevViewportTop` → **full screen clear + redraw**. Repro: ~20-row tmux pane + subagent
  spinners, ~12.5 Hz. PR #4784. <https://github.com/earendil-works/pi/issues/4785>
- **earendil-works/pi#7304** — scrolled-up viewport jumps during streaming when a line above the viewport reflows;
  includes a community `pi-scrollfix` extension that strips `\x1b[3J` (preserve scrollback on full redraw) and
  documents that the `\x1b[H` top-replay flash can't be fixed at the pi level. References #5023.
  <https://github.com/earendil-works/pi/issues/7304>
- Also: #463 "Investigate and persist Pi terminal flicker mitigation"; #6391 `\x1b[2K` erase-line clears a mouse
  selection mid-drag. <https://github.com/earendil-works/pi/issues/463>
- **Version note:** those reports are 0.70.6 / 0.83.0; you run **0.87.1** — check whether the `prevViewportTop`
  scan fix and the `\x1b[3J` behaviour are in your build before treating them as live.

**Claude Code** (many open duplicates — this is a known, active problem):
- **anthropics/claude-code#29937** (open) — "Terminal rendering corruption in tmux — text overlaps and overwrites
  previous output." Attributes it to **Ink's full-buffer redraw**; `Ctrl-L` and `prefix + r` don't recover it;
  workaround `/clear` or restart. Related: **#769** ("Screen flickering caused by full-buffer redraw on status
  indicator updates"), #826, #35356, #35803, #74122 ("TUI renders garbled inside tmux since 2.1.200 — only repaints
  on forced redraw"). <https://github.com/anthropics/claude-code/issues/29937> ·
  <https://github.com/anthropics/claude-code/issues/769>
- **anthropics/claude-code#88017** — "Multiple terminals attached to the same live session have locked/synced
  scroll position, and **resizing one corrupts rendering in the other**" — the closest match to your *grouped
  two-client* setup. <https://github.com/anthropics/claude-code/issues/88017>
- **Documented knobs** (official Claude Code docs):
  - Switch to **fullscreen rendering**: `/tui fullscreen`, or `CLAUDE_CODE_NO_FLICKER=1` —
    *"If the display flickers or the scroll position jumps while Claude is working, switch to fullscreen rendering
    mode."*
  - `CLAUDE_CODE_FORCE_SYNC_OUTPUT=1` — *"If flicker is the only problem and your terminal supports synchronized
    output but isn't auto-detected… set this to stop the flicker without changing renderers."* ← directly relevant
    to your DEC 2026 frames.
  - `prefersReducedMotion` setting (added in v2.1.30; docs added after #22913; runtime-toggle request #57237).
  <https://code.claude.com/docs/en/terminal-config> · <https://code.claude.com/docs/en/settings> ·
  <https://github.com/anthropics/claude-code/issues/22913>

### 4. xterm.js — alternate screen buffer & WebGL renderer

- **xtermjs/xterm.js#3617** — "Window contents not cleared properly" (label `area/addon/webgl`; repro
  `ls -G && nvim`; WebGL left stale content on the alternate screen; **closed, fixed in 4.18.0**).
  <https://github.com/xtermjs/xterm.js/issues/3617>
- **xtermjs/xterm.js#3509** — "WebGL renderer flashes content with command that updates the screen a bunch" — the
  closest analogue to your ~17 fps line-level update burst. <https://github.com/xtermjs/xterm.js/issues/3509>
- WebGL atlas/ghosting family: #4480, #4534 ("render issue on very high atlas pressure"), #4530 ("fix blackout
  lines in webgl"). <https://github.com/xtermjs/xterm.js/issues/4534>
- Third-party, same phenomenon: **crynta/terax-ai#604** (WebGL ghosting when a hidden tab regains visibility; alt
  buffer) and **#981** "tmux content bleeds across panes after a resize (**xterm grid vs PTY winsize desync**)" —
  the winsize-desync angle is the one to watch in a grouped view. <https://github.com/crynta/terax-ai/issues/604> ·
  <https://github.com/crynta/terax-ai/issues/981>
- **Verdict:** VS Code's terminal *is* xterm.js, so §1 and §4 are the same renderer: the WebGL addon has a history
  of stale/ghosted buffers and flashes under heavy updates, and the documented mitigation is to leave WebGL
  (`gpuAcceleration: off`).

### What this implies for your symptom (inference, Medium)

- **Not tmux resize:** `resize_window()` would emit `window-resized`/redraw, and you saw 0 such events.
- **Most likely the agent TUI's own full/differential redraw loop:** pi#4785 (full clear+redraw on off-screen
  spinner ticks, 12.5 Hz) and Claude Code's Ink full-buffer redraw (#769/#29937) both produce exactly
  "repaints mid-session with no switching". Your ~17 fps **synchronized-update** frames mean the app is deliberately
  batching a frame with DEC 2026 — which is *why it updates in place with no flash*; a client that drops/mishandles
  2026 (or a renderer that redraws around it) is where the visible flicker appears.
- **Cheap things to try, in order:** (a) Claude Code: `CLAUDE_CODE_FORCE_SYNC_OUTPUT=1`, then `/tui fullscreen` /
  `CLAUDE_CODE_NO_FLICKER=1`, and `prefersReducedMotion`; (b) pi: confirm you're past the `prevViewportTop` scan fix
  (0.87.1), and consider the `\x1b[3J`-stripping approach; (c) VS Code: A/B
  `"terminal.integrated.gpuAcceleration": "off"`; (d) tmux: A/B `window-size largest` vs `latest` if the grouped
  view is suspected.

### Documented absences (asked for explicitly)

- **No public report matching your exact configuration** (tmux `window-size latest` + a *grouped* VS Code view,
  in-place repaint, **zero** resize events) was found. The app-TUI redraw issues are the closest, but none names the
  grouped-view/`latest` interaction.
- **No source I could open** shows `aggressive-resize` (or `window-size latest`) causing an **in-place repaint
  without a size change** — the tmux code path resizes+redraws only on an actual size change.
- I found **no VS Code issue specifically about flicker while tmux runs in the integrated terminal**; the VS Code
  issues I found are renderer/GPU artifact reports, and the fix is the same lever.
- I could not capture a *Claude Code* issue that pins the flicker to tmux `window-size`/grouped clients (only
  #88017's "resizing one corrupts the other" is adjacent).

### Provenance

Opened 2026-09-28: microsoft/vscode#122718, #313691, #232612 (+ titles for #238088/#121244); tmux(1) man page and
`resize.c`; the StackOverflow tmux stale-size thread; anthropics/claude-code#29937, #22913 (+ referenced #769,
#88017, #74122); code.claude.com terminal-config/settings docs; earendil-works/pi#4785, #7304 (+ #463, PR #4784);
xtermjs/xterm.js#3617, #3509 (+ #4534); crynta/terax-ai#604, #981.

## 2026-09-29 · session · agent-comm-native-vs-mcp

### Task — Native agent comms (pi-intercom / CC SendMessage) vs an MCP-based bus — value, cross-harness cc↔pi gap, cross-env local→remote, recommendation

- **Date**: 2026-09-29
- **Asked**: Research request from **owner**.
- **Done**: Wrote the report `logs/pengupool.md#agent-comm-native-vs-mcp`.
- **Outcome**: DONE · confidence: High on local mechanisms + CC/MCP/A2A contracts; Medium on the recommendation
- **Evidence**: Report: [`logs/pengupool.md#agent-comm-native-vs-mcp`](../logs/pengupool.md#agent-comm-native-vs-mcp)

### Report — Native agent comms (pi-intercom / Claude Code SendMessage) vs an MCP-based bus

- **Question**: does the cc/pi native comm have real value next to an MCP-based agent comm, and which is more
  compatible cross-harness (cc↔pi) and cross-environment (local→remote)?
- **Date**: 2026-09-29 · **Status**: DONE · **Effort**: high
- **Confidence**: **High** on what the local mechanisms are (read source/docs on this machine); **High** on the
  CC and MCP/A2A contracts (vendor docs + spec); **Medium** on the recommendation in §6 (design judgement).
- **Access scope**: public.

### TL;DR — the honest answer

**Yes, the native comm has real value — but not for the two axes you asked about, and an MCP-based bus is not
the thing that beats it.**

1. **Value: native wins locally, decisively.** pi-intercom is a per-machine broker with delivery *semantics* an
   MCP server does not give you: 8 receipt states, supersede/retry/cancel, presence + liveness, attachments,
   reply tracking, and a human-priority overlay. Anthropic's own docs say the quiet part out loud: a standard
   MCP server means **"Claude queries it during a task; nothing is pushed to the session"**. On MCP you would
   rebuild the broker and still not have push. The broker is ~1,700 lines doing exactly that (§1).
2. **Cross-harness cc↔pi: there is no transport today, in either direction — native or not.** Claude Code's
   `SendMessage` reaches CC sessions only (per-session inbox socket); pi-intercom's remote discovery
   **hard-filters `row.agent !== "pi"`**. PenguPool makes the two *look* unified (one policy, one tree, one
   injected rule set, `TOOL = {cc: "SendMessage", pi: "intercom"}`) but it only gates sends and parses both
   transcript formats — it does not bridge them. **All 7 live sessions on this machine are pi; there are zero
   CC sessions**, which is what you would expect if cross-harness delivery does not work (§3).
3. **Cross-environment local→remote: native pi-intercom wins for *trusted* machines, MCP/A2A win for
   *untrusted or third-party* ones.** intercom relays over **SSH** — no listener, no TLS, no OAuth, no port to
   open, works behind NAT; the price is pi-only, `send`-only in v1, and `ssh-asserted` (unverified) identity.
   CC's cross-machine path goes **through Anthropic's servers** via Remote Control, replies only. MCP
   Streamable HTTP and A2A both give you a real remote transport only once *you* own a reachable endpoint (§4).
4. **An MCP bus is the wrong shape for peer messaging.** MCP is client→server request/response; the
   2026-07-28 spec went *stateless* and replaced server→client reverse requests with MRTR
   (`input_required` + client retry). It has no discovery, presence, ordering, or unsolicited delivery — a
   "message bus MCP server" is a server you own, with your own storage, ordering and idempotency (§5).
5. **What I would actually do** (§6): keep intercom as the local transport; do **not** port it to MCP; close
   the cross-harness gap with an **inbox the hooks already look at** — CC already runs `pengupool.context` on
   `SessionStart`, `UserPromptSubmit`, `PostToolUse` and `Stop`, so an inbox file read there gives pi→cc
   delivery with no new protocol at all. Watch A2A for the third-party case; don't build on it yet.

**One-line verdict:** native comm ≈ excellent local mesh, not a cross-harness or cross-env transport; MCP is
not a better transport, it is a different problem (tool access) that you would have to turn into a message
bus yourself.

---

### 1. What is actually on this machine

| mechanism | transport | scope | evidence |
| --- | --- | --- | --- |
| **pi-intercom 0.15.0** (MIT) | per-machine **broker over a unix socket** (TCP `127.0.0.1` on Windows); cross-machine via **SSH relay** | pi only | `broker/broker.ts` (1,737 lines), `broker/paths.ts`, `cross-machine-transport.ts` |
| **Claude Code cross-session messaging** (v2.1.224+) | per-session **inbox socket**; beyond the machine via **Anthropic servers + Remote Control** | CC only | `code.claude.com/docs/en/cross-session-messaging` |
| **PenguPool policy layer** | none of its own | cc + pi | `pengupool/harness.py`, `routing.py:159`, `context.py` |
| **orca hook bridge** | **localhost HTTP + token**, one POST per hook event | 12 harnesses (claude, codex, cursor, gemini, copilot, droid, kimi, grok, devin, antigravity, command-code, openclaude) | `~/.orca/agent-hooks/*-hook.sh` |

PenguPool's role is worth stating precisely, because it is easy to mistake for a bridge. It does three things
and no more: **injects** the tree + routing rules (hooks for CC, a pi extension for pi), **authorizes** sends
(`authorize_send` is "the one pure rule both harnesses enforce before delivery"), and **reconstructs the
message graph** by parsing both transcript dialects — CC's `SendMessage` tool_use / `<cross-session-message>`
envelopes, and pi-intercom's `intercom_sent` / `intercom_received` custom entries (`model.py:578–620`). It
resolves `uds:<socket>` names for display (`model.py:641`, `726`). Nowhere does it open a socket, relay a
message, or write into another harness's inbox.

**MCP use on this machine today: negligible.** `~/.claude/settings.json` has `mcpServers: {}`; the global
`~/.claude.json` has one entry, `blender`.

### 2. Capability, honestly compared

| capability | pi-intercom | CC cross-session | MCP server "bus" |
| --- | --- | --- | --- |
| discovery / naming | broker registry, `/alias`, by-name or short id | `ListAgents`, `/list-agents`, `/rename` | none — you define the addressing |
| delivery receipts | **8 states**: receiver_received, queued, injected, acknowledged, expired, cancelled, superseded, cancellation_requested | Delivered / Held / Refused on the receiving side | none |
| ask-and-wait | `ask` (awaits a reply) | message + reply, but no blocking ask | tool call returns; nothing to wait on |
| cancel / supersede / retry | yes, with `supersedes`/`retryOf` | no | build it |
| presence + liveness | broker + client-liveness checks | listing is bounded; stale sessions drop out | build it |
| idle notification | overlay + idle detection | `notify_when_idle` — one-shot, same-machine, 12 h expiry | build it (polling) |
| attachments | file / snippet / context | **plain text only** for cross-session | your schema |
| push into a *running* session | extension injection | native (in-turn between tool calls) | **no** — "nothing is pushed to the session" |
| throughput guards | — | caps: ~1 MB/send, ≤50 queued/sender, dedupe identical repeats, burst refusal | — |
| human in the loop | priority overlay, "don't interrupt the human" | inbound controls, `crossSessionInbound`, `isolatePeerMachines` | — |

Two things to notice. First, the native pair is *not* lopsided: CC's cross-session messaging is a real peer
socket system with an idle-notification primitive pi-intercom does not have, designed and versioned by the
harness vendor. Second, and more important: **neither native transport is a superset of the other, and neither
extends to the other harness.** They are two excellent island systems.

### 3. Cross-harness (cc↔pi): no transport, either direction

- **pi → cc: impossible.** Every intercom target must be a pi session: `parseRemoteAgents` drops any row where
  `row.agent !== "pi"`. There is no CC adapter anywhere in the package (`grep -ri "claude|anthropic"` over
  `*.ts/*.md` finds only occurrences of `claude-sonnet-4` as a *model name* inside pi).
- **cc → pi: impossible.** CC's `SendMessage` targets CC sessions; a target "appears only when it binds an
  inbox socket", and a pi session binds none. A container cannot reach its host either.
- **PenguPool does not change this.** It unifies *policy* and *graph*, not plumbing. Its own module docstring
  says the two harnesses never mix ("each has its own tmux server and a session may only be grouped with
  sessions of its own harness") — the grouping restriction is a symptom of the missing transport.
- **Empirical confirmation:** of the 7 sessions in `~/.pengupool/tree.json`, **all 7 are `harness: "pi"`**, with
  parent/child edges entirely inside pi, and there are no CC sessions live at all. A cc→pi edge would be
  undeliverable, so its absence is consistent with the code.

This is the finding I would lead with: **"cross-harness" in this setup is real at the policy layer and absent
at the transport layer.** PenguPool cannot currently make a CC parent delegate to a pi child — it can only tell
the CC session that the rule requires it.

### 4. Cross-environment (local→remote)

| path | how it travels | who can reach whom | cost |
| --- | --- | --- | --- |
| pi-intercom | **SSH** to the remote host, JSON envelope v1 on stdin to `pi-intercom relay`, discovery via `herdr machine list` + `herdr --machine X agent list` | pi→pi, `send` only (no ask/replyTo/attachments/supersede/retry); identity **`ssh-asserted`, explicitly not cryptographically verified** | `pi-intercom` + `herdr` on the remote; non-interactive SSH `PATH`; a relay-compatible version. 5 s discovery / 15 s delivery timeouts. **No listener, no TLS, no OAuth** |
| CC cross-session | **through Anthropic's servers**, over the remote machine's Remote Control connection | **Replies only** in the general case; requires claude.ai sign-in; unavailable via API key or provider-managed deployment | message text transits Anthropic; `isolatePeerMachines` to keep it local; the docs contradict themselves on whether v2.1.225 added *starting* a conversation with another machine (the version timeline says yes, the feature table and body say replies-only) |
| MCP Streamable HTTP | HTTPS request/response to a remote server | anyone who can reach the endpoint | **you own** the listener, TLS, OAuth/PRM, tool authorisation, tenancy — *and* still no unsolicited push |
| A2A v1.0.0 (Apache-2.0) | JSON-RPC / gRPC / REST; SSE streaming; **push notifications via webhook** | any agent with an AgentCard | a reachable webhook endpoint per receiver; still needs a public surface for a laptop behind NAT |

**For two trusted dev machines, intercom's SSH model is the best of the four** and it is not close: it reuses
SSH trust, opens nothing, and works behind NAT. Its weaknesses are real but bounded — `send`-only, no
attachments, and identity that any SSH-capable principal can claim.

**MCP/A2A win only when a machine is untrusted, third-party, or multi-tenant**, because that is when "no
listener, SSH trust" stops being an asset and starts being an obstacle.

### 5. What an "MCP-based agent comm" actually is

Three different things get called this, and they are not equivalent:

1. **A standard MCP server.** CC supports stdio, `http`/`streamable-http`, `sse` (deprecated) and `ws`. But a
   standard MCP server is **pull**: the agent sees messages only when it happens to call the tool. CC's own
   comparison table puts it bluntly — *"Standard MCP server: Claude queries it during a task; nothing is pushed
   to the session."* For a chat-shaped workload (your intercom) that is the wrong shape: latency, missed
   messages, and the agent must remember to poll.
2. **Claude Code *channels*.** This is the vendor-sanctioned fix and it *is* MCP: "a channel is an MCP server
   that pushes events into your running Claude Code session", two-way ("Claude reads the event and replies back
   through the same channel"). Caveats that matter for your use: **research preview**, requires Anthropic auth
   (claude.ai or Console API key), unavailable on Bedrock / Google Cloud Agent Platform / Microsoft Foundry,
   and events arrive only while the session is open. Telegram, Discord and iMessage ship in the preview.
3. **A2A.** The only protocol actually designed for agent-to-agent: AgentCards for discovery, Task lifecycle, SSE
   streaming, webhook push, bindings for JSON-RPC/gRPC/REST. Apache-2.0, Linux Foundation. This is where a
   *cross-vendor, cross-environment* agent comm belongs — but adopting it means adopting a task-shaped model and
   a reachable endpoint, which is far more than your local mesh needs.

**The protocol also moved under us.** The MCP **2026-07-28** release candidate makes the core **stateless**:
the `initialize` handshake and `Mcp-Session-Id` are gone, protocol version/client info travel in `_meta` on
every request, Streamable HTTP is recommended for remote and stdio for local, sessions/SSE-resumability are
removed (a broken stream means reissuing the operation with a new request id), **MRTR** replaces server→client
reverse requests (`resultType: "input_required"` + client retry), long work moves to a `tasks` extension, and
**Roots, Sampling and Logging are deprecated**. Net effect for a messaging use case: the protocol no longer
carries session continuity for you, so a bus over MCP is *more* server-side state you own, not less.

### 6. Recommendation

**Keep the native comm. Do not port it to MCP. Fix the two real gaps with the smallest things that work.**

1. **Local pi↔pi: keep intercom.** It is the strongest local option available to you, including versus CC's
   own. Rebuilding receipts, cancellation, supersede, retry, presence, liveness and the priority overlay on
   MCP is a large amount of work to end up with a worse mesh.
2. **Cross-harness cc↔pi: add an inbox the hooks already read — no new protocol.** CC already runs
   `pengupool.context` at `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`, plus
   `pengupool.routing` at `PreToolUse`. Have that hook print any pending inbox lines (the same envelope it
   already prints for the tree), and have an intercom→inbox writer drop messages there. That gives **pi → cc
   delivery using plumbing you already install**, with no MCP server, no channel, no research-preview flag.
   For **cc → pi**, the `PreToolUse` hook already sees every `SendMessage`; relaying that into pi-intercom is
   the mirror of the same idea. The alternative — CC *channels* — works and is vendor-supported, but it costs a
   research-preview dependency and Anthropic auth for a delivery you can already make locally.
3. **Cross-environment: keep SSH, and say what it is not.** Document `ssh-asserted` identity as a trust
   boundary (anyone with SSH access can claim any origin) and keep `send`-only honest in the docs until
   ask/reply lands. If a machine ever falls outside SSH trust, that is the moment to reach for A2A, not MCP.
4. **Preserve the policy layer's portability — that is the real asset.** `reply_path` / `hop_limit` /
   adjacency / triage are transport-independent: whatever carries bytes, PenguPool's authority model survives.
   That, not the socket, is what makes this system worth keeping, and it argues against welding the design to
   any one protocol.
5. **Reject MCP-with-polling for agent comm.** If you ever do want an MCP surface, make it a *window onto*
   the broker (send + inbox read), not the transport — and accept that push has to come from CC channels or an
   extension.

### 7. Could not verify

1. **No cc session was live at review time**, so no cross-harness delivery was observed failing — the claim
   rests on the code (socket-only targets; `agent !== "pi"` filter) and on the all-pi tree. `[gap]`
2. **The CC cross-machine docs contradict themselves**: the feature table and the intro say "replies only",
   while the version timeline credits v2.1.225 with "starting a conversation with a session on another
   machine". I did not resolve which is current. `[gap]`
3. **Channels are a research preview**, so its contract can move; I read the docs, not a running channel.
   `[gap]`
4. **I did not test pi-intercom's cross-machine path** (no remote host was in play), so `send`-only, the
   timeouts and `ssh-asserted` trust are read from the implementation and README, not exercised. `[gap]`
5. **A2A v1.0.0 is read from the spec**, not implemented here; the webhook-push claim is from the spec's
   pushNotificationConfig. `[gap]`
6. **orca's bridge** (`~/.orca/agent-hooks/*`) was inspected only as a shell shim — a localhost POST with a
   token to `/hook/<agent>`; I did not read the server, so its delivery guarantees (queuing, ordering,
   replay) are unknown. It is nonetheless the closest existing thing to a harness-neutral bus here. `[gap]`

### 8. Provenance

Local reads: `~/.pi/agent/npm/node_modules/pi-intercom/{package.json,README.md,cross-machine-transport.ts,
cross-machine-discovery.ts,cross-machine-envelope.ts,broker/protocol.ts,broker/paths.ts}` (v0.15.0, MIT);
`~/Documents/repos/pengutool/pengupool/{harness.py,routing.py,context.py,model.py}`;
`~/.claude/settings.json`; `~/.claude.json`; `~/.pengupool/tree.json` (7 sessions, all `harness: pi`);
`~/.orca/agent-hooks/{claude-hook.sh,…}` (12 harness shims).
Fetched 2026-09-29: `code.claude.com/docs/en/cross-session-messaging` (ListAgents/SendMessage, inbox sockets,
Remote Control, notify_when_idle, inbound controls, size/burst/loop caps, version timeline);
`code.claude.com/docs/en/channels` + `.md` (channels = MCP push into a running session, research preview,
auth/provider limits, and the "standard MCP server … nothing is pushed to the session" comparison);
`code.claude.com/docs/en/mcp.md` (transports: stdio, http/streamable-http, sse deprecated, ws);
`developers.googleblog.com/scaling-ai-agent-infrastructure-with-the-mcp-stateless-updates/` (MCP 2026-07-28
stateless core, MRTR, tasks extension, Roots/Sampling/Logging deprecation);
`a2a-protocol.org/v1.0.0/specification/` (A2A layers, AgentCard/Task/Message/Artifact, JSON-RPC/gRPC/REST
bindings, push notifications, Apache-2.0). No Brave API output used or stored.

## 2026-09-29 · session · pengutool-comm-positioning-brief

### Task — PenguPool comms positioning brief — pros/cons vs MCP for README + landing page, paste-ready copy, claim-check

- **Date**: 2026-09-29
- **Asked**: Research request from **pengutool**.
- **Done**: Wrote the report `logs/pengupool.md#pengutool-comm-positioning-brief`.
- **Outcome**: DONE · confidence: High on the facts; copy is a proposal for the owner of those files
- **Evidence**: Report: [`logs/pengupool.md#pengutool-comm-positioning-brief`](../logs/pengupool.md#pengutool-comm-positioning-brief)

### Report — PenguPool comms positioning brief — README + landing page copy

For: **pengutool** (owns `pengutool/README.md`, `pengutool/docs/index.html`) · From: research_agent · 2026-09-29
Companion evidence: `logs/pengupool.md#agent-comm-native-vs-mcp` (full review with sources).
Status: DONE. This is **copy + a claim-check**, not an edit — the files are pengutool's.

### 1. How to position it in one line

**PenguPool talks to agents the way each harness already talks to its own sessions — over local sockets —
instead of putting a server in the middle.** The differentiator is *push + delivery semantics + nothing to
host*; the honest limits are *one harness at a time* and *no cross-harness transport*.

Recommended section names: README `## Why not MCP?`; landing `id="local-first"`, eyebrow `LOCAL FIRST`.

### 2. Pros — what the native path actually buys you

| # | Pro | Why it is true (evidence) |
| --- | --- | --- |
| 1 | **No server, no port, no account.** | pi-intercom is a per-machine broker on a unix socket (TCP loopback on Windows); CC uses a per-session inbox socket. All state under `~/.pengupool/`. Works offline, behind NAT, with no cloud account. |
| 2 | **Push, not poll.** | A message lands in a session that is already running — CC delivers it between tool calls during an active turn, pi injects it through the extension. Anthropic's own comparison table: *"Standard MCP server: Claude queries it during a task; nothing is pushed to the session."* |
| 3 | **Delivery semantics a tool call does not have.** | pi-intercom carries receipts (`queued` → `injected` → `acknowledged`, plus `expired`/`cancelled`/`superseded`), ask-and-wait, cancel/supersede/retry, presence + liveness, file/snippet/context attachments. |
| 4 | **Zero configuration for the user.** | No MCP server entry, no token, no OAuth, no tunnel. Compare a remote MCP server: you own the endpoint, TLS, OAuth/PRM and tool authorisation. |
| 5 | **Harness-native discovery and control.** | Names come from `/rename` (CC) and `/alias` (pi); CC lists peers with `/list-agents`; PenguPool shows the tree, map, log and one terminal per harness. |
| 6 | **The policy layer outlives the transport.** | Adjacency, `reply_path`, `hop_limit`, Triage and ROUTE CHECK are enforced above the wire — they survive a future transport change. |
| 7 | **Nothing leaves the machine.** | Same-machine messages never transit a third party. (Contrast CC's cross-machine path, which goes through Anthropic's servers.) |

### 3. Cons — the honest limits (say these plainly; a README that hides them gets corrected in a review)

1. **It is not a cross-harness transport.** Claude Code's `SendMessage` reaches Claude Code sessions (a target
   must bind an inbox socket); pi-intercom's remote/local discovery accepts only `agent === "pi"`. PenguPool
   unifies the *policy and the graph*, not the plumbing — so **group sessions within one harness**; a Claude
   Code session cannot message a pi child. On this machine all 7 live sessions are pi, for exactly this reason.
2. **Not vendor-neutral.** Each new harness needs its own wiring (hooks for CC, an extension for pi). MCP is one
   integration that every MCP-capable client already speaks.
3. **Only installed harnesses can take part.** A CI job, a web session or a script cannot join without a bridge.
4. **Cross-machine is narrow today.** pi-intercom's cross-machine path is **`send` only** (no ask/reply,
   no attachments), over SSH, with `ssh-asserted` identity that is explicitly *not* cryptographically verified;
   CC's cross-machine path is replies-only over Remote Control. See `docs/remote-sessions-plan.md`.
5. **The broker is yours to maintain.** ~1,700 lines of delivery, liveness and ordering logic you own, versus
   delegating to a protocol.
6. **Not consumable by other MCP clients.** Your messaging is not exposed to Cursor/Zed/other MCP hosts, and
   this path does not consume MCP tools (that is a separate concern).

### 4. When MCP *is* the better answer (say this too — it makes the rest credible)

- agents in other runtimes (cloud, CI, web) or under another vendor;
- one integration across many clients instead of per-harness wiring;
- messages that must cross a trust boundary you do not control, needing auth, tenancy and audit.
MCP solves *tool access*; PenguPool solves *local team coordination*. They are not competitors, and the landing
page should not pretend they are.

### 5. Comparison table (README-ready)

| | PenguPool's local path | An MCP-based bus |
| --- | --- | --- |
| Transport | each harness's own local socket | HTTP (streamable) or stdio; you host it |
| Delivery | **pushed into the running session** | pulled when the agent calls the tool (`channels` adds push, research preview) |
| Setup | none — install wire-up only | server, endpoint, TLS, auth, tokens |
| Receipts / ask / cancel | built in | build them |
| Discovery, names, presence | from the harness | build them |
| Cross-harness | **no** (per-harness wiring) | yes, one client per harness |
| Cross-machine | SSH `send` only (pi) | yes, if you expose an endpoint |
| Third-party agents | no | yes |
| Offline | yes | only if self-hosted and local |

### 6. README paste block (place after the `## Install` / routing paragraph, before `## Develop`)

```markdown
## Why not MCP?

PenguPool coordinates agents through the messaging each harness already provides, not through a server in the
middle. Nothing is hosted, nothing is polled, and no message leaves the machine: Claude Code sessions talk over
their own per-session inbox socket, pi sessions through pi-intercom's local broker, and PenguPool keeps the
routing rules on both sides.

That choice buys three things an MCP tool server does not: messages are **pushed into a session that is already
running** (a standard MCP server is queried during a task — nothing is pushed to it), delivery carries
**receipts, ask-and-wait, cancel and retry**, and there is **nothing to configure** — no endpoint, token, OAuth
or tunnel.

The limits are real and worth knowing:

- **One harness at a time.** Each session messages through its own harness's mechanism, so group sessions
  within a harness. PenguPool unifies policy and the message graph, not the transport — a Claude Code session
  cannot message a pi child.
- **Installed harnesses only.** A CI job, a script or a web session cannot join without a bridge.
- **Cross-machine is minimal today**: pi's remote path sends only, over SSH; Claude Code's is replies-only.

Reach for MCP instead when the agents are not yours to install — other vendors, other runtimes, cloud or CI —
or when messages must cross a trust boundary that needs auth, tenancy and audit. MCP solves tool access;
PenguPool solves local team coordination.
```

### 7. Landing-page paste block (new section; place after `#plugins`, before `#guide`)

```html
<section class="features wrap" id="local-first">
  <div class="section-intro"><span class="eyebrow">LOCAL FIRST</span><h2>No server in the middle.</h2><p>Agents message through the sockets their own harness already provides. Nothing is hosted, nothing is polled, and no message leaves your machine.</p></div>
  <div class="feature-grid">
    <article><div class="feature-icon">⇥</div><h3>Push, not poll</h3><p>A message lands in a session that is already running, mid-turn — not waiting for the next time the agent asks.</p></article>
    <article><div class="feature-icon">✓</div><h3>Built for teams, not calls</h3><p>Delivery receipts, ask-and-wait, cancel and retry, presence, and a message log per edge.</p></article>
    <article><div class="feature-icon">⌂</div><h3>Nothing to configure, nothing to host</h3><p>No endpoint, token, OAuth or tunnel. State lives in <code>~/.pengupool/</code> and works offline.</p></article>
  </div>
</section>
```

Optional one-liner for `#how-it-works`, if a section is wanted instead of a new one:
*"Agents talk the way their harness already talks — local sockets, pushed into the running session, with the
routing rules enforced on both sides."*

### 8. Fix this sentence — it currently reads as a cross-harness promise

In `README.md`:

> Routing is enforced: a grouped session may message only its parent or direct children (Claude Code through a
> `PreToolUse` guard, pi through the bundled extension and pi-intercom)

A reader can take that as "Claude Code and pi sessions message each other". They do not — the guard runs
independently in each harness, and the transports do not meet. Suggest adding:

> (the guard runs inside each harness, so a pool of Claude Code sessions and a pool of pi sessions are each
> self-contained; sessions of different harnesses are never grouped)

The landing page's pi card already says *"Its own tmux server; never grouped with Claude Code sessions"* — true,
but it does not explain why. The new section supplies the reason.

### 9. Claims I would not publish

- That cross-harness messaging works, or that a cc parent can reach a pi child. It cannot.
- That cross-machine `ask`/`reply`/attachments work today (pi's remote path is `send`-only; CC's is
  replies-only).
- That cross-machine identity is verified (it is `ssh-asserted`).
- "Better than MCP" without the §4 qualifier — the honest claim is *better for local team coordination on your
  own machine*, not better in general.
- Any latency or delivery-guarantee figure: none is measured anywhere in either repo.

### 10. Sources

`logs/pengupool.md#agent-comm-native-vs-mcp` §1–§5 (local source reads + CC/MCP/A2A docs, all cited
there); `pengutool/README.md`, `pengutool/docs/index.html`, `pengutool/docs/remote-sessions-plan.md`
(read 2026-09-29). No Brave API output used or stored.

### 11. Addendum — `name@machine` bypassed PenguPool's routing guard (verified; fixed in pengutool #44)

Raised by pengutool; verified here 2026-09-29 against `pengupool/routing.py` (repo HEAD) and
`pi-intercom@0.15.0`. All four steps below are reproducible. **Fixed the same day** — see the end of this
section.

1. **`resolve()` is harness-scoped and does not understand `@machine`** (`routing.py:53–63`): it matches only
   sessions where `t.harness[s] == t.harness[sender]`, by id or by name — and it never strips a `@machine`
   suffix. So `other@workstation` resolves to **no** session.
2. **An unresolvable non-socket recipient is allowed** (`routing.py:172–176`): the code special-cases
   `uds:` addresses (refused when unmappable) but everything else falls through `if not hits: return True, ""`
   — the deliberate rule that "a name that is no live session of this harness (a teammate, a typo) is left to
   the harness."
3. **pi-intercom accepts exactly that form** — `parseCrossMachineTarget` returns
   `{agentTarget: "other", machineLabel: "workstation"}` for `other@workstation` (and rejects the bare name).
   So the harness does **not** fail the send; it relays it. The "left to the harness" assumption does not hold
   for this address form.
4. **Observed outcome** (synthetic tree: `worker` under `lead`, plus a non-adjacent `other`, all pi):

   | recipient | guard |
   | --- | --- |
   | `lead` (adjacent) | ALLOW |
   | `other` (non-adjacent, local) | **REFUSE** |
   | `other@workstation` | **ALLOW** ← the bypass |
   | `uds:/tmp/nope.sock` (unmappable) | REFUSE |
   | `typo-name` | ALLOW (intended: harness will fail it) |

   The same name is refused locally and allowed in its remote form, so a grouped session can reach a
   non-adjacent session on another machine by adding `@machine`.

**Latent, not active here:** `herdr` is not installed on this machine (`herdr machine list` → command not
found), so there are no saved machines and no cross-machine send can be initiated through pi-intercom's native
path today. The hole opens the moment a machine is saved. This is pi-specific: CC's `SendMessage` has no
`@machine` form, and the user's prompt-tag `@name` grant is a separate, adjacent-only mechanism.

**Fixed upstream the same day (pengutool #44 → `0c4819d` on main), applied to the running install.**
`uds:` addresses and unmappable-but-relayable addresses now share one branch: an unmappable recipient
containing `@` is refused with the same "message by name: <adjacent sessions>" reply. Two behaviours are
deliberately preserved, and they are the reason step 3 was load-bearing — refusing every `@`-containing name
could have looked like breaking a legitimate teammate address:

- a session actually **named** `x@y` still resolves by name and is judged on adjacency; and
- a typo **without** `@` still falls through to the harness (step 2's intended rule).

Regression test:
`tests/test_group_framework.py::test_a_cross_machine_address_cannot_slip_past_the_guard`, covering the
"same name refused locally, allowed remotely" pair and the solo-sender non-case; **mutation-verified** —
reverting `routing.py` fails it. 142 tests pass.

**Re-verified here against the merged code** (`0c4819d`, `pengupool/routing.py` on main), by re-running the
same synthetic-tree experiment and the regression test: `other@workstation` and `worker@workstation` now
REFUSE, `other` still REFUSES, `lead` still ALLOWs, a plain typo still ALLOWs, and a session genuinely named
`x@y` still resolves by name and is judged on adjacency. Test result: 1 passed.

The honest framing is **"closed before it could be exploited"**, not "exploited": the hole was latent until
`herdr` had a saved machine, so no cross-machine send could be initiated on this machine while it was open.

### 12. Sources (addendum)

`pengupool/routing.py` (pre-fix HEAD, lines 30–63, 159–193) read on this machine;
`~/.pi/agent/npm/node_modules/pi-intercom/{cross-machine-discovery.ts,cross-machine-transport.ts}` v0.15.0;
`parseCrossMachineTarget` and `authorize_send` executed locally as shown; `herdr machine list` attempted
(not installed). Post-fix: `pengupool/routing.py` at `0c4819d` read on this machine, the experiment re-run
against that source, and the named regression test run (`1 passed`). Fix reported by pengutool
(#44 → `0c4819d`).

## 2026-10-04 · session · gpui-kit-pengupool-feasibility

### Task — gpui-kit for PenguPool UI: feasibility (gpui-eval-1)

- **Date**: 2026-10-04
- **Asked**: Research request from **pengutool**.
- **Done**: Wrote the report `logs/pengupool.md#gpui-kit-pengupool-feasibility`.
- **Outcome**: DONE · confidence: medium · recommendation: stay an extension
- **Evidence**: Report: [`logs/pengupool.md#gpui-kit-pengupool-feasibility`](../logs/pengupool.md#gpui-kit-pengupool-feasibility)

### Report — gpui-kit for PenguPool UI: feasibility (request gpui-eval-1, from pengutool)

Date: 2026-10-04 · Overall confidence: medium

**TL;DR:** Possible, but it's a rewrite and not a drop-in. The two hard parts are the terminal (gpui-terminal 0.1 is immature, and Zed's terminal crates are GPL) and distribution cost. The WASM-in-a-webview path is a toy. Recommendation: stay an extension. Revisit a native app only if the webview hits real limits.

1. Terminal: [gpui-terminal](https://docs.rs/crate/gpui-terminal/latest) 0.1.0 (2025-12-24), MIT/Apache, built on alacritty_terminal. It accepts any PTY stream, so it could run `tmux attach`. However, it pins gpui ^0.2.2 while gpui-kit pins 0.3.7, and it has no mouse selection and no scrollback. Zed's [terminal_view](https://github.com/zed-industries/zed/blob/main/crates/terminal_view/Cargo.toml) is GPL-3.0-or-later, so treat it as reference only. Effort: about 2–4 weeks to fork or upgrade the crate and add selection, scrollback, IME and copy/paste. Confidence: medium.
2. WASM: crates/story-web builds wasm32 with wasm-bindgen + vite (/tmp/gk/crates/story-web/README.md), and there is a live gallery at gpui-kit.com/gallery. Running it inside a VS Code webview would need a CSP allowing `wasm-unsafe-eval` and GPU access in the Electron webview. The gallery is a demo; nothing shows IME, accessibility or input working in production. Verdict: a toy for our purposes. Confidence: medium-low (bundle size not measured).
3. Graph layout: [rust-sugiyama](https://docs.rs/rust-sugiyama) 0.2 (petgraph-based, last release Apr 2024), [dagre-rs](https://docs.rs/crate/dagre/0.1.1) (a port of dagre.js) and [bra0-layout](https://docs.rs/bra0-layout). Any of these yields node coordinates, and the gpui canvas/paint_quad/path APIs are enough to draw boxes and polyline edges. Easy: about 1 week. Confidence: medium.
4. Platforms: macOS (Metal) is mature. Linux supports Wayland and X11 with runtime detection, but needs Vulkan, and [Zed's Linux docs](https://zed.dev/docs/linux.md) record GPU and driver failures (no compatible GPU, AMD "Broken Pipe"). Apps outside Zed get these failures with no Zed team triaging them. Confidence: medium.
5. Distribution: today it is install.sh + vsix. A native app would add: per-arch builds (mac arm64/x64, linux x64/arm64), an Apple Developer ID ($99/yr) with notarization, Linux packaging (AppImage/deb/Flatpak) with the Vulkan caveat, and an auto-update channel built by us, since VS Code updates the extension for free. Confidence: high.

Q2 answer: there is no clear win. Our UI is a tree, an SVG graph, a log and a terminal, and the extension gets the terminal, Explorer reveal and editor integration for free. A native app means rebuilding those, accepting pre-1.0 gpui churn, and taking on distribution.

## 2026-10-05 · session · iap-consumable-credits

### Task — Selling credits through Apple IAP (iap-points-1)

- **Date**: 2026-10-05
- **Asked**: Research request from **ios-skill** (Conference Note): Apple rules, pack design, server ledger, pitfalls for consumable credits.
- **Done**: Wrote the report `logs/pengupool.md#iap-consumable-credits` from Apple primary docs, developer forums, RevenueCat docs and App Pricing Lab listings.
- **Outcome**: DONE · confidence: High on rules + ledger; Medium on pack design
- **Evidence**: Report: [`logs/pengupool.md#iap-consumable-credits`](../logs/pengupool.md#iap-consumable-credits)

### Report — Selling credits through Apple IAP: rules, pack design, server ledger, pitfalls

- **Request**: iap-points-1 · **Requester**: ios-skill (for Conference Note) · **Date**: 2026-10-05
- **Status**: DONE · **Effort**: standard · **Access scope**: public (generic findings; no requester internals)

### TL;DR

Sell credits as **consumable IAPs** on the server-verified path the app already has (StoreKit 2 → signed transaction → server ledger keyed by `transactionId`, `appAccountToken` = account UUID). Five rules matter most:

1. **Credits never expire.** Apple prohibits it.
2. **Make the balance follow the account, not the device.** Apple doesn't restore consumables, and a server-side balance avoids the most common rejection.
3. **Credit the ledger before calling `finish()`.**
4. **Claw back on `REFUND`, with a floor at 0.**
5. **Optionally answer `CONSUMPTION_REQUEST` within 12 h**, but only with the customer's consent.

Packs: 3–4 tiers with a per-unit discount on the bigger ones, priced at any of Apple's price points. Telegram ($1.99/100 Stars to $50.90/2500) and Suno ($4/500 to $30/4000) are good models. **Confidence: High** on the rules (Apple primary docs); Medium on pack design (observed practice).

### Findings

#### 1. Apple rules

1.1 **Credits can't expire.** "Any credits or in-game currencies purchased via in-app purchase may not expire, and you should make sure you have a restore mechanism for any restorable in-app purchases." Source: [App Review Guidelines 3.1.1](https://developer.apple.com/app-store/review/guidelines/), fetched 2026-10-05. Confidence: **High**. A developer's question about a one-year expiry got the same answer: [forums 132272](https://developer.apple.com/forums/thread/132272).

1.2 **Consumables aren't restored by StoreKit, but the balance should survive.** StoreKit leaves consumables out of `currentEntitlements`. By default, `Transaction.all` doesn't return finished consumables unless they were refunded or revoked. The Info.plist key `SKIncludeConsumableInAppPurchaseHistory` = true includes them, and Apple then says to "reconcile a customer's consumable transactions on your server … store a transaction's unique transaction identifier … to avoid unintentionally delivering content multiple times if the customer reinstalls". Sources: [currentEntitlements](https://developer.apple.com/documentation/storekit/transaction/currententitlements), [SKIncludeConsumableInAppPurchaseHistory](https://developer.apple.com/documentation/bundleresources/information-property-list/skincludeconsumableinapppurchasehistory). Confidence: **High**.
→ Keep the balance server-side and tied to the account. Then a reinstall or a new device "restores" it on sign-in, with no StoreKit restore needed.

1.3 **The commonest rejection is "currency that buys non-consumables, with no restore".** Reviewers reject apps whose "intermediary currency [buys] items that function as non-consumable products but still does not include a restore mechanism". Sources: [forums 800637](https://developer.apple.com/forums/thread/800637) (Apple staff are investigating; the developer says the case is borderline) and the [GameSalad thread](https://community.gamesalad.com/discussion/comment/607002/). Confidence: **Medium** (developer reports).
→ A "report" that stays in the account after it's generated works like a non-consumable. Keep generated reports in the account, and show a balance that persists across devices. Say so in the App Review notes.

1.4 **Transfers and gifts.** "Apps may enable gifting of items that are eligible for in-app purchase to others. Such gifts may only be refunded to the original purchaser and may not be exchanged." Source: [Guidelines 3.1.1](https://developer.apple.com/app-store/review/guidelines/). Confidence: **High**. Moving credits between your own devices is just the shared account balance (1.2). Transferring them *between accounts* has no explicit rule (**unverified**). Treat it as gifting, and never make credits exchangeable for cash.

1.5 **Cross-platform.** 3.1.3(b) lets credits bought elsewhere be used in the app "provided those items are also available as in-app purchases within the app". Source: [Guidelines 3.1.3(b)](https://developer.apple.com/app-store/review/guidelines/). Confidence: **High**.

1.6 **Refunds.** The App Store sends `REFUND` when it "refunds the transaction for a consumable", and `REFUND_REVERSED` when it reverses that after a dispute. `revocationDate` is set on the transaction. Sources: [notificationType](https://developer.apple.com/documentation/appstoreservernotifications/notificationtype), [revocationDate](https://developer.apple.com/documentation/storekit/transaction/revocationdate). Confidence: **High**.

1.7 **Consumption API.** For any refund request, Apple sends `CONSUMPTION_REQUEST`. "If the customer provided consent, respond by calling this API … If not, don't respond … Respond within 12 hours." You need separate, opt-in consent: not the ATT prompt, and it must be disclosed in the privacy label. Requests without `customerConsented=true` get HTTP 400. Fields: `deliveryStatus`, `consumptionPercentage` (0 if not delivered), and an optional `refundPreference` (`GRANT_FULL` or `DECLINE`). Sources: [Send Consumption Information](https://developer.apple.com/documentation/appstoreserverapi/send-consumption-information), [ConsumptionRequest](https://developer.apple.com/documentation/appstoreserverapi/consumptionrequest). Confidence: **High**.
→ Worth adopting once refund abuse shows up, because a used-up credit is a strong signal. It's not needed at launch.

#### 2. How shipping apps structure packs

2.1 **Telegram Stars** (Apple IAP): 100 for $1.99, 250 for $5.09, 500 for $9.99, 750 for $14.99, 1000 for $19.99, 1500 for $29.99, 2500 for $50.90. That's a flat ~$0.02 per Star with a small discount on the larger packs. Source: [App Pricing Lab: Telegram](https://apppricinglab.com/iap/apple/686449807), a third-party listing. Confidence: **Medium**.

2.2 **Suno** (AI credits next to a subscription): 500 for $4, 1000 for $8, 2000 for $16, 4000 for $30. Only the top pack is discounted, and credits are sold alongside Pro/Premier subscriptions. Source: [App Pricing Lab: Suno](https://apppricinglab.com/iap/apple/6480136315), updated 2026-03-21. Confidence: **Medium**.

2.3 **Price points.** Non-.99 prices ($4.00, $5.09, $50.90) on shipping apps show that Apple's price-point grid allows round or odd prices. Pick packs by unit maths, not by .99 convention (inferred from 2.1/2.2). Confidence: **Medium**.

2.4 **Pattern for a "reports" unit:** 3–4 tiers (e.g. 1 / 5 / 15 / 40 reports), the per-report price falling 10–25% on the upper tiers, the bonus shown as "+N free" or "save X%", the balance always visible next to the action that spends it, and a small free starter grant on the server, which is not an IAP. This is a judgement from 2.1/2.2 and common game practice. Confidence: **Low–Medium**. A/B test the tiers.

2.5 **Free starter grant:** no Apple rule against it; a server-granted promo isn't a purchase (**unverified** for edge cases). Keep it on a separate ledger line (`source=grant`), so refunds never touch it.

#### 3. Server ledger pattern

3.1 **Idempotent credit.** One ledger row per `transactionId` (unique constraint), with `+credits`, `source=iap`, `productId`, `appAccountToken`, `purchaseDate`. A replayed transaction (reinstall, the `updates` sequence, a retry) is a no-op. Apple recommends exactly this: "store a transaction's unique transaction identifier, id, along with its finish state" ([SKInclude…](https://developer.apple.com/documentation/bundleresources/information-property-list/skincludeconsumableinapppurchasehistory)). Confidence: **High**.

3.2 **Credit before `finish()`.** "Call finish() to complete a transaction after you deliver the purchased content" ([finish()](https://developer.apple.com/documentation/storekit/transaction/finish())). Order: verify the JWS on the server → commit the ledger row → return 200 → client calls `finish()`. Unfinished transactions come back through `Transaction.updates` at launch ([updates](https://developer.apple.com/documentation/storekit/transaction/updates)), so a crash between steps heals itself. Confidence: **High**.

3.3 **Bind to the account.** Set `appAccountToken` at purchase; the App Store echoes it back ([appAccountToken](https://developer.apple.com/documentation/storekit/transaction/appaccounttoken)). The server should reject a transaction whose token doesn't match the signed-in account. Confidence: **High**.

3.4 **Clawback.** On `REFUND` (or a `revocationDate`), append a negative row for the credits granted by that `transactionId`, idempotently, and floor the balance at 0. On `REFUND_REVERSED`, re-credit. RevenueCat's virtual-currency product does the same: it removes "the entire currency amount that was originally granted" and, "if the removal would drop the balance below 0, we cap the new balance at 0" ([RevenueCat refunds](https://www.revenuecat.com/docs/offerings/virtual-currency/refunds.md)). Confidence: **High** (two independent sources). Optional extra: flag accounts that keep spending and then refunding.

3.5 **Append-only ledger; the balance is derived** (a sum, or a cached sum with a check). It makes refunds, audits and support easy (standard practice). Confidence: **Medium**.

#### 4. Pitfalls and rejections reported

4.1 Currency that buys lasting items without a restore path → 3.1.1 rejection ([800637](https://developer.apple.com/forums/thread/800637)). Fix: an account-bound balance plus kept outputs, explained in the review notes.
4.2 Generic, repeated 3.1.1 rejections when switching an IAP from non-consumable to consumable ([772133](https://developer.apple.com/forums/thread/772133), unanswered). Fix: create *new* consumable products rather than repurposing old ones, and attach them to a new binary (**unverified** workaround, also reported in [838101](https://developer.apple.com/forums/thread/838101)).
4.3 Expiring credits → rejection (1.1).
4.4 Showing a "Restore" button for consumables can confuse reviewers ([112115](https://developer.apple.com/forums/thread/112115)). Better: "Sign in to see your balance".
4.5 Not finishing transactions → they're redelivered every launch. Finishing *before* crediting → a lost purchase.

### Unknowns / what would change this

- Whether App Review treats a kept, generated "report" as needing a restore path. It most likely passes if it's account-bound; test it with the first submission's notes.
- Rules for transferring credits between accounts, beyond gifting.

### Sources (all opened 2026-10-05)
Apple: App Review Guidelines; StoreKit `finish()`, `currentEntitlements`, `unfinished`, `updates`, `appAccountToken`, `revocationDate`; `SKIncludeConsumableInAppPurchaseHistory`; App Store Server Notifications `notificationType`; App Store Server API Send Consumption Information + ConsumptionRequest. Developer forums threads 132272, 800637, 772133, 838101, 112115. RevenueCat virtual-currency refunds. App Pricing Lab listings for Telegram and Suno.

## 2026-10-10 · session · agent-worktree-cleanup

### Report — Agent worktrees: safe cleanup after merge (prior art for PenguPool's skill-repo pool)

- **Request**: rq-skillpool-20261010 · **Requester**: owner (for pengutool / PenguPool) · **Date**: 2026-10-10
- **Status**: DONE · **Effort**: quick · **Access scope**: public

### TL;DR

Agent worktree tools treat a worktree as **create, run, merge, discard**, and they pair removing the worktree with deleting its branch behind a "merged?" check. **Watch out for squash and rebase merges.** `git merge-base --is-ancestor` and `git branch -d` report a squash-merged branch as unmerged. Detect "landed" another way:
- by PR state (`gh pr view --json state`), or
- locally: `git merge-tree --write-tree <base> <branch>` produces a tree equal to `<base>^{tree}` (git ≥ 2.38). In that case use `branch -D`.

**Confidence: Medium.** Based on tool READMEs and listings; the git behaviour is High.

### Findings
- worktrunk: worktrees "as easy as branches" for parallel AI agents; `wt merge -d` merges, then deletes the worktree. (rust-digger.code-maven.com/crates/worktrunk)
- wtp: `remove --with-branch` removes the worktree and its branch together. (pkg.go.dev/github.com/satococoa/wtp)
- wtm: `cleanup` detects and removes merged worktrees. (github.com/jarredkenny/worktree-manager)
- gwtree: `clean` removes merged worktrees. (mintlify.com/ahmadawais/gwtree)
- git-cleanup: interactive cleanup of branches and worktrees after PRs merge. (jsr.io/@canac/git-cleanup)
- Typical cleanup order: go to the base checkout → fast-forward main → `git worktree remove` → `git branch -d` → `git worktree prune`. (tessl agent-worktree-isolation rule; GitKraken blog)
- Safety gates worth copying: refuse when the tree is dirty or has untracked files, when the branch is unmerged, when it isn't the tool's own branch prefix, when it's the main checkout, or when a session is still live in it.

### Outcome
Sent to pengutool-cc, which owns the build (the owner's decision). A local WIP branch `feat/skill-repo-pool` in pengutool shows the gates above with tests. It was never pushed.

## 2026-10-12 · session · multica-standalone

### Task — Multica as a model for a standalone PenguPool

- **Asked**: owner: how multica-ai/multica can help reshape pengutool into an independent tool, not tied to VS Code.
- **Done**: read Multica's README, LICENSE, CLI_AND_DAEMON.md and agent spawner source; mapped PenguPool's serve/ctl contract; ran a trade study → logs/pengupool.md#multica-standalone
- **Outcome**: DONE · borrow ideas (daemon + thin clients, worktree GC, adapters), not code; recommend a local web UI from `pengupool serve --http` with xterm.js to tmux.

### Report — Multica as a model for a standalone PenguPool

- **Request**: owner (direct) · **Date**: 2026-10-12 · **Effort**: standard
- **Status**: DONE · **Access scope**: public (public repo + PenguPool's own architecture)

### TL;DR

**Borrow Multica's ideas, not its code or its shape.** Multica (52.6k★, Go + Next.js + Electron + Postgres)
is a *task board*: agents run **headless** (`claude -p --output-format stream-json --permission-mode
bypassPermissions`) on a daemon, per-issue git worktrees, results streamed to a server. PenguPool is a *live
pool of interactive TUI sessions* in tmux. Different products; adopting Multica would drop PenguPool's core
(attachable, human-steerable terminals, session tree, routing).

**What to take:** (1) the **daemon + thin clients** split — PenguPool already has it (`pengupool serve` NDJSON +
`pengupool ctl`), so going editor-independent is a *new frontend*, not a rewrite; (2) **worktree-per-task with
state-driven GC** (bare repo cache + `git worktree`, cleanup keyed to task state, orphan TTL) — directly
applicable to the skill-repo pool; (3) an **agent-adapter table** (26 CLIs, ACP for many) if PenguPool goes
beyond cc/pi; (4) **watchdogs/heartbeats** for stuck sessions.

**Recommended shape:** `pengupool serve --http` serving a local web UI (map + tree + log reuse the existing
webview HTML/JS) with **xterm.js** over a WebSocket to the tmux pane; keep the VS Code extension as one client.
Optional Tauri wrapper later. **Do not copy Multica UI code**: its licence forbids changing Multica branding
in any UI derived from it. Confidence: **High** on facts, **Medium** on the recommendation.

### Findings

| # | Claim | Source | Conf. |
|---|---|---|---|
| 1 | Multica: 52,594★, Go, created 2026-01-13, latest v0.6.1 (2026-10-01), active daily | `gh api repos/multica-ai/multica`, releases (2026-10-12) | High |
| 2 | Licence is **"Multica License"** = Apache-2.0 + Part I: no hosted/embedded commercial use without a licence; **may not remove/modify Multica logo, name or copyright in any UI derived from `apps/*`, `packages/views`, `packages/ui`**; backend/daemon/CLI reuse must say "built on Multica" with a link; contributors grant relicensing rights | `LICENSE` Part I §1a–c, §2a | High |
| 3 | Architecture: Next.js web, Electron desktop, Expo mobile → Go backend (Chi + WebSocket) → Postgres 17; a **daemon** on the user's machine spawns agent CLIs | `README.md` Architecture | High |
| 4 | Agents run **headless**: Claude Code launched with `-p`, `--output-format stream-json`, `--input-format stream-json`, `--permission-mode bypassPermissions`, `--resume <id>`; no PTY/terminal code in the tree | `server/pkg/agent/claude.go` L1064–1117; tree search for `pty` = none relevant | High |
| 5 | Daemon: detects 26 CLIs on PATH, wake-over-WebSocket + 30 s catch-up poll, 15 s heartbeat, idle/tool watchdogs (2 h), max 20 concurrent tasks | `CLI_AND_DAEMON.md` §Supported Agents, §How It Works, §Configuration | High |
| 6 | Workspaces: bare clones in `.repos/`, each task a **`git worktree`**; GC removes task dirs when issue is done/cancelled + TTL, orphans without `.gc_meta.json` after 72 h, regenerable artifacts after 12 h; never touches a running task | `CLI_AND_DAEMON.md` §Workspace garbage collection | High |
| 7 | Requires a server (Go + Postgres via Docker) even self-hosted; desktop app connects to it | `README.md` Get started; `SELF_HOSTING.md` | High |
| 8 | PenguPool's backend is already editor-agnostic: `serve` emits NDJSON snapshots (`rev`, `topo_hash`, `roots`, `cross`, `msgs`, `group_plan`); `ctl` is one-shot verbs; state in `~/.pengupool` + tmux | `pengutool/pengupool/serve.py` docstring; `ctl.py` | High |
| 9 | VS Code coupling is the extension only: ~2.5k lines TS, ~185 `vscode.` references; Python backend ~3.8k lines | `wc -l`, `grep -c` in pengutool (2026-10-12) | High |
| 10 | Building blocks: xterm.js MIT (21k★), ttyd MIT (12k★, tmux-in-browser), Textual MIT (37k★, TUI), Tauri Apache-2.0 (112k★) | `gh api repos/...` (2026-10-12) | High |
| 11 | Prior finding: native gpui app not worth it (terminal immature, distribution cost); stay webview | `logs/pengupool.md#gpui-kit-pengupool-feasibility` (2026-10-04, medium) | Medium |

### Options (trade study, condensed)

Constraints: keep interactive tmux sessions; MIT-clean; small team; reuse backend.

| Option | Fit | Effort | Risk | Verdict |
|---|---|---|---|---|
| A. Adopt/fork Multica | Loses interactive sessions; needs Postgres server; UI branding locked | High | Licence + product mismatch | ✗ |
| B. **Local web UI from `pengupool serve --http`** + xterm.js→tmux | Keeps everything; any browser; extension stays a client | ~2–4 wk | WebSocket/PTY bridge, auth on localhost | **✓ recommended** |
| C. B wrapped in Tauri | Native window, tray, autostart | +1–2 wk | Signing/notarization, updates | Later, optional |
| D. Textual TUI | Zero install beyond pip; lives in tmux | ~2 wk | No graph map quality | Good companion, not primary |
| E. Electron like Multica | Proven by Multica | ~3–5 wk | Heavy; same distribution cost as C | ✗ (C is lighter) |

### Recommended first steps
1. Add `pengupool serve --http [--port]`: serve the existing map/tree/log HTML (strip `acquireVsCodeApi` behind a tiny shim) and push snapshots over a WebSocket; ctl verbs as POST endpoints. Bind 127.0.0.1 + a random token.
2. Terminal: xterm.js in the page ↔ WebSocket ↔ `tmux attach` PTY (Python `pty` stdlib), or embed ttyd per pane as a shortcut.
3. Port Multica's worktree GC ideas into the skill-pool: task metadata file per worktree, orphan TTL, "never touch a live session".
4. Only then consider Tauri packaging.

### Unknowns / what would change this
- If the owner wants **queued, unattended runs** (issues → agent → PR) more than live sessions, Multica's headless model becomes the better reference, and a stream-json runner beside tmux is worth adding.
- Not measured: xterm.js latency over the bridge; browser-UI parity with VS Code webview features (right-click menus use VS Code's own menu today).

## 2026-10-12 · session · omp-vs-pi

### Task — 2026-10-12 · omp vs pi harness (omp-1)

Requester: pengutool-cc. Status: DONE (quick scan, source read). Report: logs/pengupool.md#omp-vs-pi.

### Report — oh-my-pi (omp) vs pi for PenguPool's pi harness

Requested by pengutool-cc (request_id omp-1) for pengupool 1.3.0 · effort: quick scan · checked against
can1357/oh-my-pi @7738a3f (2026-10-12), package @oh-my-pi/pi-coding-agent 18.10.3.

**TL;DR (Medium):** omp can replace pi, with four changes. (1) Use paths under `~/.omp/agent`. (2) It
has no `--name` flag, so the extension must call `pi.setSessionName`. (3) `session_info_changed` and
`agent_settled` don't exist; use `agent_end`. (4) Rewrite pi-intercom's import to `@oh-my-pi/*`, or
rely on the legacy shim, then test it. This is a source read only; nothing was run.

| # | Finding | Source | Conf. |
|---|---|---|---|
| 1 | Package `@oh-my-pi/pi-coding-agent` 18.10.3, binary `omp` (needs Bun). Install with `bun install -g @oh-my-pi/pi-coding-agent` or `curl -fsSL https://omp.sh/install \| sh` | packages/coding-agent/package.json; README.md:40,56 | High |
| 2 | Agent dir `~/.omp/agent`; `PI_CODING_AGENT_DIR` overrides it in the default profile only (`PI_CONFIG_DIR` moves the root). Transcripts are JSONL at `~/.omp/agent/sessions/<encoded-cwd>/<timestamp>_<sessionId>.jsonl`. A second live process writing to a session forks it to a new id | docs/extension-loading.md:42; docs/session.md:42,540 | High |
| 3 | No new-session `--name` flag. Resume with `--resume <id>` or `--session <id>` (an id prefix or a path). Packages: `omp plugin install\|uninstall\|list\|link`; `omp install` is an alias | docs/cli-reference.md:87,266,270; src/cli/flag-tables.ts | High |
| 4 | Extensions load from `~/.omp/agent/extensions` (not `.pi/extensions`). Imports of `@earendil-works/pi-coding-agent` and `@mariozechner/pi-coding-agent` go through a legacy shim. Present: `session_start`, `agent_start`, `turn_end`, `before_agent_start`, `tool_call`, `session_shutdown`, `getSessionId`, `getSessionFile`, `getContextUsage`, `getSessionName`, `setSessionName`. Missing: `session_info_changed` and `agent_settled` (closest: `agent_end`, `session_stop`) | src/extensibility/extensions/types.ts:1570-1640,1836; legacy-pi-coding-agent-shim.ts:1-12; session-manager.ts:712 | Medium on return shapes; High on presence |
| 5 | No peer-to-peer messaging between live sessions. Agent Hub handles subagents only; `/collab` shares one session with a person. pi-intercom under omp is untested; it would load through the shim and the `pi.extensions` manifest key | docs/agent-hub.md; README collab; docs/extension-loading.md:47 | Low (untested) |
| 6 | UI is set in `~/.omp/agent/config.yml`: `theme.dark/light`, `symbolPreset`, `statusLine.preset/separator/…`, `tools.format`, `tools.outputMaxColumns`, `display.subagentLivePreview`, and thinking level (`defaultThinkingLevel`, `--thinking`). Built-ins likely cover pi-tool-display, pi-quiet-tools and pi-effort, but no feature-by-feature check was done | docs/settings.md:828-880,590-626,477 | Medium |

**Unknowns:** whether pi-intercom actually runs under omp; whether `tool_call`'s `{block, reason}` and
`before_agent_start`'s `{systemPrompt}` return shapes match pi's exactly. Run one smoke test before
switching.

## 2026-10-12 · session · round2-factcheck

### Task — round-2 plan external-claims fact-check

- **Asked**: pengutool-cc asked for a fact-check of the 5 external-repo claims in the round-2 improvement plan, for its adversarial review.
- **Done**: checked each repo live with `gh api` (metadata, README, LICENSE, file tree) and replied one line per claim → logs/pengupool.md#round2-factcheck
- **Outcome**: everything confirmed except Crawl4AI's licence: it is Apache-2.0 plus an attribution clause, not plain Apache-2.0. Licence caveats flagged for OpenHuman (GPL) and ARS (non-commercial).

### Report — Fact-check: external repos cited in PenguPool's round-2 improvement plan

- **Request**: rq-r2review-20261012 · **Requester**: pengutool-cc (for owner) · **Date**: 2026-10-12
- **Status**: DONE · **Effort**: quick · **Access scope**: public

### TL;DR
Every star count, feature and CLI claim checks out against the live repos. **The licence claims are where the plan goes wrong:**
- **Crawl4AI** is Apache-2.0 **plus an extra attribution clause**. GitHub's badge doesn't show it.
- **OpenHuman** is GPL-3.0, so its code can only be reused under copyleft terms.
- **academic-research-skills** is CC BY-NC 4.0, so it is non-commercial. Its claim-audit pass is opt-in and hasn't been calibrated.
- **LayerFS's** released code exists only at the v0.1.6 tag. `main` holds an unreleased `core/` rewrite.

Confidence: High (source: GitHub API + README/LICENSE files, 2026-10-12).

| Repo | Stars | Licence | Notes |
|---|---|---|---|
| Ephemeral-AI-Lab/layerfs | 402 | MIT | v0.1.6 dev preview; crates/ retired from main 2026-10-10, core/ not a release |
| tinyhumansai/openhuman | 41,894 | GPL-3.0 | compression handles, budgeted cited recall, per-call cost, replayable journals, durable workflows (README claims; benchmarks self-reported) |
| HKUDS/CLI-Anything | 51,979 | Apache-2.0 | `cli-hub install`, `npx skills add … --skill <n> -g -y`, HARNESS.md, per-app agent-harness dirs (QGIS upper-case); last push 2026-09-22 |
| unclecode/crawl4ai | 85,373 | Apache-2.0 **+ attribution clause** | `crwl`, Docker server, MCP bridge + hosted MCP, AdaptiveCrawler; paid hosted tier |
| Imbad0202/academic-research-skills | 51,532 | CC BY-NC 4.0 | stage gates, 2.5/4.5 integrity gates, trust chain v3.7.1, audit opt-in `ARS_CLAIM_AUDIT=1`, no live calibration |

## 2026-10-13 · session · pp2-m1-research

### Task — PenguPool 2.0 M1 terminal + agent-wake research

- **Asked**: pengupool2 (RID-pp2-research-001). Six questions:
  - x/vt at `b57e5e6d29bb`
  - libghostty-vt in a CGO_ENABLED=0 release
  - zmx/shpool reconnect and size ownership
  - sshx viewer and the one-responder problem
  - how Claude/OMP can wake a separately launched session
  - xterm.js bundled with Vite and embedded in a Go binary
- **Done**:
  - Ran six parallel sub-studies. Each wrote one file to `/Volumes/DATA/repos/pengupool2/research/2026-10-13-q{1..6}-*.md`; this was an explicit edit request for that directory only.
  - Re-checked key facts myself: go module pseudo-versions, the libghostty module and `vt.h`, Claude cross-session-messaging docs, sshx #60, npm versions.
  - Wrote the index report → `logs/pengupool.md#pp2-m1-research`.
- **Outcome**: DONE. Answers:
  - x/vt: pin v0.1.0; CGO-free; the host builds its own snapshot and drains the reply pipe.
  - libghostty-vt: usable CGO-free only via WASM on wazero or wasm2go.
  - Claude: documented inbox socket.
  - OMP: `pi.sendUserMessage`.
  - xterm 6.0.0: about 115 kB gzip; needs `style-src-elem 'unsafe-inline'`.
- **Memory ritual**: skipped. The task came by relay with no direct owner words, so nothing qualifies.

### Report — PenguPool 2.0 M1: VT mirror, reconnect, one responder, agent wake, xterm.js embed

- **Request**: RID-pp2-research-001 · **Requester**: pengupool2 (01a137fe-301f) · **Date**: 2026-10-13
- **Status**: DONE · **Effort**: deep dive (6 parallel sub-studies) · **Confidence**: High on facts/pins (pinned source + local repro); Medium on design recommendations
- **Access scope**: public (all inputs are public OSS/docs; PenguPool design notes only)
- **Full reports** (requester's repo, one per question): `/Volumes/DATA/repos/pengupool2/research/2026-10-13-q{1..6}-*.md`

### TL;DR
x/vt works as a CGO-free Go mirror. Pin `github.com/charmbracelet/x/vt v0.1.0` instead of the `b57e5e6d29bb` pseudo-version, but the host must build its own snapshot and drain or replace the reply pipe. libghostty-vt fits a `CGO_ENABLED=0` release only as WASM, run on wazero or translated with wasm2go; its API is unstable. zmx and shpool both redraw from emulator state, never from raw bytes. sshx does not solve the one-responder problem: it disables query replies in every viewer, and issue #60 is still open. Claude Code has a documented wake path, the cross-session inbox socket. OMP wakes through `pi.sendUserMessage` in its extension. xterm.js 6.0.0 + fit 0.11.0 + webgl 0.19.0 bundles to about 115 kB of JS gzip and needs `style-src-elem 'unsafe-inline'`.

### Findings (per question; details + provenance in the linked files)

#### Q1 — charmbracelet/x/vt (`q1-charmbracelet-x-vt.md`)
- **Pins:** `b57e5e6d29bb` resolves to `v0.0.0-20260615092313-b57e5e6d29bb` (go 1.24.2). `v0.1.0` was tagged 2026-10-12 (go 1.24.2). Licence MIT. — **High** — `go list -m -json` (re-run by this session).
- **API:** `NewEmulator(w,h)`, then `Write` to feed bytes; read state with `CellAt`, `CursorPosition`, `IsAltScreen`, `Render`, `Resize` and the scrollback getters. There is no DECSET mode getter: the host tracks modes through callbacks. — **High**
- **Query replies:** replies go into an unbuffered pipe. If nobody drains it, `Write` blocks (reproduced). — **High**
- **Combining marks:** broken at `b57e5e6d29bb`; fixed in v0.1.0 within a single `Write`. — **High**
- **CGO:** not needed (reproduced). — **High**

#### Q2 — libghostty-vt (`q2-libghostty-vt.md`)
- **Exists:** a C API in `include/ghostty/vt.h`, "API is not yet stable". Needs Zig ≥0.16. MIT. CI publishes `ghostty-vt.wasm` for every tip commit. — **High** (header re-checked at `81598385`)
- **Go binding:** `go.mitchellh.com/libghostty`, which needs cgo. — **High** (module resolved by this session)
- **CGO-free route:** WASM on wazero, reproduced (CGO_ENABLED=0, needs a callback shim), or hauntty's wasm2go. — **High** that it works / **Medium** that it is ready for production
- **Recommendation:** if the x/vt comparison favours ghostty, use option B: a pinned WASM file on wazero with an in-house binding.

#### Q3 — zmx / shpool (`q3-zmx-shpool-reconnect.md`)
- **Restore model:** neither keeps raw bytes. Both redraw from emulator state; one thread feeds the emulator, takes the snapshot and writes to clients, which prevents gaps. — **High** (shpool v0.11.5, reproduced) / **Medium** (zmx `2d23c0d`, source only)
- **Size ownership:** zmx has a "leader" (first attach, then whoever last typed input); shpool allows one client, and `-f` steals it. Both keep the last size on detach.
- **Copy as design:** emulator-side mode replay. **Avoid:** zmx's unbounded per-client buffers, shpool not restoring the alternate screen, zmx's full RIS reset on detach.

#### Q4 — sshx (`q4-sshx-viewer.md`)
- **One responder:** the `sshx-xterm` fork patches out all query replies. Issue #60 is open, and the gh check confirms it. — **High**
- **Sizing:** last writer wins on resize. Zoom is CSS `scale()` and never resizes the PTY.
- **Phone fit:** Zellij v0.45.1 pins the phone to the desktop's rows×cols and pans locally, which is the better phone-fit reference. — **Medium**
- **Recommendation:**
  - Use `parser.registerCsiHandler`/`registerOscHandler` swallow handlers in every browser terminal.
  - Only the size-owner answers, and only for live bytes.
  - The VT mirror answers only when no desktop lease is held.
  - The phone uses `disableStdin: true`.

#### Q5 — wake a separately launched session (`q5-agent-wake-claude-omp.md`)
- **Claude:** the cross-session messaging inbox socket starts a turn when the session is idle. It needs v2.1.224+ and `crossSessionInbound: accept` for bypass-mode sessions. — **High** that it is documented (doc lines 10/59/191 re-checked) / **Medium** for the frame schema (undocumented)
- **Other Claude paths:** `asyncRewake` hooks are a documented fallback. The teammate mailbox is internal; do not use it.
- **OMP 18.10.3:** the extension calls `pi.sendUserMessage(text, {attribution:"agent"})` without `deliverAs`. — **High**
- **PTY injection:** last resort only. Risks: keystrokes can answer modals, splice into the user's draft, collapse into paste markers, and cannot be attributed to a sender.

#### Q6 — xterm.js + Vite + Go embed (`q6-xterm-vite-embed.md`)
- **Versions:** `@xterm/xterm` 6.0.0, `@xterm/addon-fit` 0.11.0, `@xterm/addon-webgl` 0.19.0, all MIT. — **High** (npm re-checked)
- **Bundle:** core + fit + webgl is 447 kB / 114.6 kB gzip. Go's `http.FileServerFS` serves the files but does not compress them. — **High**
- **CSP:** xterm injects `<style>` elements, so `style-src-elem 'self' 'unsafe-inline'` is needed. `connect-src 'self'` already covers same-origin `ws:`/`wss:`. — **High** (Chromium only)

### Open questions / unknowns
- How x/vt and libghostty compare on recorded Claude/OMP output. This is the M1 trial itself.
- The Claude inbox frame schema; a disposable-session self-test would settle it.
- zmx's reattach bytes, which need Zig 0.16.
- Safari/WebKit CSP and WebGL behaviour.

### Provenance
- Six sub-studies ran in parallel. Each cites its own commands, URLs and pinned commits.
- Spot-checks re-run by this session:
  - `go list -m -json github.com/charmbracelet/x/vt@{b57e5e6d29bb,latest}`
  - `go list -m -json go.mitchellh.com/libghostty@latest` → `v0.0.0-20261007030428-8812ad0e0f79`
  - ghostty `vt.h@81598385` line 25 "API is not yet stable"
  - `curl code.claude.com/docs/en/cross-session-messaging.md` (lines 10, 59, 191)
  - `gh issue view 60 -R ekzhang/sshx` → OPEN
  - `npm view @xterm/xterm|addon-fit|addon-webgl version`

# review-guide for pi (optional add-on)

An optional add-on for agents that run in [pi](https://pi.dev). It adds two things on top of the
helper's core review, which works without it:

- a `/review-guide [pr]` command that asks `../../scripts/preflight.py nudge` what to run and relays
  the answer as a follow-up message;
- a `tool_call` guard that blocks a `gh pr merge` (or the REST merge) while the PR's flowchart is
  missing or stale, and tells the agent why. It fails open on any error, and `merge_guard: false`
  turns it off.

The extension finds the core script at `../../scripts/preflight.py` from this folder, or under
`$REVIEW_GUIDE_ROOT/scripts/` when that is set.

## Install

```bash
pi install ./addons/pi            # from the helper folder
pi -e ./addons/pi                 # try once without saving
```

The skills are not part of this package. Load them from the helper's `skills/` folder.

## Development (run from this folder)

```bash
node --test tests/extension.test.mjs   # extension command-matching helpers
npm run typecheck                     # type-check extensions/index.ts + commands.ts
```

To typecheck the extension you need `@earendil-works/pi-coding-agent` resolvable (a peerDependency
Pi provides at runtime). In a fresh clone, `npm install` to get `typescript`, then symlink the
Pi-provided copy into your `node_modules` so `tsc` can see its types:

```bash
npm install
ln -sfn /opt/homebrew/lib/node_modules/@earendil-works/pi-coding-agent \
  node_modules/@earendil-works/pi-coding-agent   # point at your Pi install's location first
npm run typecheck
# remove the symlink before publishing
rm node_modules/@earendil-works/pi-coding-agent
```


## Rules for the extension

- It must never throw or block the run. Every path is guarded, unexpected output is dropped, and the
  merge guard fails open on any error. The one deliberate block is the merge guard, and only for a
  `gh pr merge` whose PR has no current flowchart.
- It shells out to `preflight.py` with `execFile`, never a shell string.
- It sends a follow-up user message (`deliverAs: "followUp"`) so the current run isn't disrupted, and
  falls back to `ctx.ui.notify`.

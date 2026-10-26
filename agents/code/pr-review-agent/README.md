# review-guide

Gets a pull request ready before reviewers look. One stdlib-only script, `scripts/preflight.py`,
does the filtering and the GitHub plumbing, and four skills drive it, so any agent that can run a
command can use it. The helper's own guide is `AGENTS.md`.

**What it does**

- The review is **manual**. `python3 scripts/preflight.py nudge [pr]` prints what to run for that PR
  (or the current branch). Nothing fires on its own.
- The order is fixed: fix every finding first and add the flowchart **last**, once the head is
  final, so the diagram describes the head that is reviewed and merged. With no PR yet, the
  findings are fixed before the PR is opened.
- **`review-guide-adversarial-review`** (opt-in, `adversarial_review: true`) gets an independent
  reviewer to attack the change's approach, design and assumptions first: the repo's reviewer
  command, a fresh-context sub-agent if your agent can start one, or another model the owner names.
- **`review-guide-selfcheck`** is the author's own cleanup pass: a simplification pass on the changed
  code plus the unslop rules on prose. It edits only the working tree.
- **`review-guide-flowchart`** authors a Mermaid flowchart of what a change *does* into the PR
  description, inside an owned section. The human-written description stays untouched, and the
  diff it diagrams is secret- and PII-filtered first.
- **`review-guide-second-opinion`** is an opt-in advisory pass over a filtered summary of the change.
  It flags; it never gates.
- `preflight.py merge-guard --command "gh pr merge <pr>"` exits 1 when the PR's flowchart is missing
  or stale, so a merge can wait for the review.

## Optional add-ons for one agent

These use features only one agent has. The core review works without them.

| Add-on | What it adds | Where |
| --- | --- | --- |
| Codex as the reviewer | Makes the Codex CLI the adversarial reviewer (`adversarial_reviewer:`) | `addons/codex/` (see its README) |
| pi command and merge guard | A `/review-guide` command and an automatic merge guard inside pi | `addons/pi/` (see its README) |

## Layout

```
pr-review-agent/
├── AGENTS.md             # the helper's guide
├── skills/
│   ├── review-guide-selfcheck/     SKILL.md + references/unslop.md (vendored MIT)
│   ├── review-guide-flowchart/     SKILL.md + references/graph-format.md
│   ├── review-guide-second-opinion/  SKILL.md + references/review-pack.v2.json
│   └── review-guide-adversarial-review/  SKILL.md (opt-in)
├── scripts/
│   └── preflight.py      # stdlib-only Python: config, excludes, redaction, GitHub, Mermaid
├── tests/
│   └── test_preflight.py # pytest
└── addons/               # optional: addons/pi (command + merge guard), addons/codex (reviewer)
```

Skills reference the script relative to themselves (`../../scripts/preflight.py`).

## Per-repo config and opt-out

In the repo you're preparing a PR for, an optional `.github/review-guide.yml`:

```yaml
enabled: true        # false turns review-guide off for this repo
self_check: true     # false turns off only the self-check
adversarial_review: false  # opt in to the independent adversarial review step
adversarial_reviewer: ""   # optional reviewer command; {base} becomes origin/<base>
second_opinion: off  # on | off: ask the owner's decision model (pengupool decide)
merge_guard: true    # false turns off the pre-merge flowchart check (preflight.py merge-guard)
direction: LR        # or TD
max_nodes: 25        # capped at 40
exclude:             # added to the built-in secret/data excludes
  - "generated/"
  - "tests/fixtures/"
```

Set `REVIEW_GUIDE_DISABLE=1` to turn it off everywhere, or `enabled: false` per repo. Nothing blocks
a push. The one deliberate check is `preflight.py merge-guard`: it exits 1 for a `gh pr merge` whose
PR has no current flowchart, and `merge_guard: false` disables it.

## Probing the flowchart state

Run this to check whether a PR's flowchart section is already current before re-diagramming it:

```bash
python3 scripts/preflight.py check <pr-number-or-url>
```

It prints `STATE=CURRENT` and the recorded `SHA` when the section's marker matches the PR head.
Otherwise it prints `STATE=STALE`, the head SHA, and the marker SHA (or `none`), when the section
is missing or out of date. It uses the same marker-versus-head rule as `prepare` and the merge
guard.

## Second opinion (opt-in, advisory)

`second_opinion: on` sends a filtered summary of the change, with a fixed pack of typed questions,
to the owner's decision model: the one PenguPool uses for triage, through `pengupool decide`. The
summary goes wherever that model runs, and the output names the provider and model that answered and
whether it is calibrated. With no decision model set, or outside PenguPool without `--cli`, the step
says so and skips. The answers are flags to look at: nothing here blocks a merge or approves a
change. The questions and thresholds are data in
`skills/review-guide-second-opinion/references/review-pack.v2.json`. The old values `hosted` and
`local` still mean on, with a warning.

## Maintaining this package

### Naming

User-facing names must stay `review-guide`: the marker tags in PR descriptions are
`<!-- review-guide:start sha=… -->` / `<!-- review-guide:end -->`, the per-repo config is
`.github/review-guide.yml`, and the opt-out env var is `REVIEW_GUIDE_DISABLE=1`. Don't reintroduce
`pr-preflight` / `pr-flow` tokens in user-facing strings.

### Conventions

- Skill frontmatter is `name` + `description` (lead with WHEN) + optional `triggers`. Directory
  name matches `name:`.
- Skills reference the bundled script relative to themselves: from `skills/<skill>/SKILL.md` the
  script is `../../scripts/preflight.py` — which `preflight.py`'s docstring calls "the plugin root,
  two directories above this file".
- `references/unslop.md` is vendored MIT from the pstack plugin (see `references/unslop.LICENSE`).
  Keep the license beside it; a test pins its SHA-256. To update it, fetch
  `pstack/skills/unslop/SKILL.md` from `cursor/plugins`, review the diff, and update the SHA-256
  and commit in `tests/test_preflight.py` and the skill's Credits.
- The second-opinion pack (`skills/review-guide-second-opinion/references/review-pack.v2.json`)
  is data, and a recorded measurement is only valid for the pack version and the model that
  produced it. The per-repo `second_opinion` key is `off` (default) or `on`. The step reaches the
  model only through `pengupool decide`: `$PENGUPOOL_CLI` in a PenguPool session, `--cli` outside
  one, never a bare `pengupool` from `PATH`. Its limits (32 KiB state, 12 questions) are checked
  before the call.

### Checks

```bash
python3 -m pytest tests -q          # preflight.py + the pinned unslop copy
```

The pi add-on has its own checks in `addons/pi/README.md`.

### Gotchas

- **`preflight.py` runs under `python3` and is stdlib-only.** Callers pass arguments, never a shell
  string, so paths never go through a shell. Keep it that way.
- **Never commit secrets, credentials, or PII.** The script redacts secret/PII-shaped values and
  rejects them in labels by design; don't bypass the filter.
- **Never let the second opinion gate.** `cmd_second_opinion` returns 0 on every path — no decision
  model, bad state, failed call — and is not reachable from `merge-guard`.

## License

MIT. `references/unslop.md` is vendored unchanged from the pstack plugin (MIT); see
`references/unslop.LICENSE`.

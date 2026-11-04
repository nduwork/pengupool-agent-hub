---
name: runner-inventory
description: |
  Use after a self-hosted runner on nduworkstation was added, removed or moved to another repo, or when the
  runner-stats JSON and the README disagree. Keeps the three places that list runners in sync: the README
  inventory table, the REPO_INSTANCES/REPO_OWNERS maps in scripts/_runner_stats_build.py, and
  ~/actions-runners/runner-stats.json.
triggers:
  - runner-inventory
  - add runner to inventory
  - runner inventory
  - remove runner from inventory
---

# runner-inventory

The inventory is what runner-stats, machine-health (orphaned and reboot-killed runs) and every other session
read to know which runner serves which repo. A runner that is missing from it is invisible to both checks.

## Every task

1. Search for the owner's rules and earlier work: `pengupool search "<words>"`.
2. Do the task, in a worktree on a `pengupool/*` branch, as one commit:
   1. **`scripts/_runner_stats_build.py`:**
      - Add `"<repo>": ["<instance>", …]` to `REPO_INSTANCES`. Instance dirs are relative to
        `~/actions-runners/instances`; the standalone runner takes an absolute path.
      - Add `"<repo>": "<owner>"` to `REPO_OWNERS` only if the owner isn't the default `nduworker`
        (for example a repo under the `nduwork` org).
      - Both maps also drive machine-health's orphaned-run checks.
   2. **`README.md` "Current runner inventory":** add or update the row (repo, runner names and dir,
      count, labels, how it was registered, notes), then fix the **Total** line.
   3. **Verify:**
      - Run `./runner_stats.sh` from the checkout. `total_runners` must equal the README total, and each
        new instance must show `online` and `service_running: true`.
      - Run `python3 -m unittest discover -s tests`.
   4. **Deploy:** after the PR merges, re-sync the deploy copy (README, "Installing LaunchAgents"). The
      daily runner-stats agent runs from that copy, not from the checkout.
3. Reply with the outcome and its evidence. PenguPool records the work; write no log.
4. If the owner stated a lasting rule, propose it (`AGENTS.md` rule 2).

## Worked example (commit 68b06b7)

Adding `nduworkstation-conference-note-cost`:
- One line in `REPO_INSTANCES`: `"conference-note-cost": ["nduworkstation-conference-note-cost"]`. No
  owner line, because it's under `nduworker`.
- One README row: `self-hosted, macOS, ARM64`, `./setup_runners.sh (repo-scoped)`, plus a note that its CI
  uses the runner because GitHub-hosted minutes are billing-blocked.
- `./runner_stats.sh` then reported one more runner, online.

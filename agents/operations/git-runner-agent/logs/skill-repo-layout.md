# skill-repo-layout

Restructuring this repo into the skill-repo layout.

## 2026-10-12 · session

- **Asked:** rebuild this repo following the skill-repo template, via pengutool-cc for the owner, without disturbing the live runners.
- **Scheduler references found:**
  - The four helper LaunchAgents (check-runners, machine-health, runner-stats, publish-timer) run from the deploy copy `~/actions-runners/git-runners-setup`.
  - Runner agents run each instance's `run.sh`, and the standalone runner runs `runsvc.sh`.
  - Nothing references this checkout. Crontab has one unrelated job, and there's no systemd or periodic.
- **Done:**
  - With the owner's decision, the uncommitted Oct 8 work went into its own PR #5.
  - The stray untracked `docs/oh-tidepool-scan-news.workflow.yml` was discarded, as oh-tidepool has no such workflow and no runs. A copy is in that session's scratchpad.
  - Scaffolded with `scaffold.py --task runner-health --harness both` and merged it in.
  - Wrote the `runner-health`, `runner-setup` and `runner-inventory` skills from the scripts, the README and the pi `runner-stats` skill.
  - Top-level scripts unchanged.
- **Outcome:** PR stacked on #5.

## 2026-10-12 · session (rename)

- **Asked:** rename the repo to something more fitting (owner addendum via pengutool-cc). The owner chose `runner-agent`.
- **Done:**
  - `gh repo rename runner-agent`, then switched the `origin` URL in the main checkout (the worktrees share it).
  - Updated the two places that name the repo: the `AGENTS.md` title and `docs/testflight-setup.md`.
  - Paths are unchanged: `/Volumes/DATA/home-repos/git-runners-setup` and `~/actions-runners/git-runners-setup`.
- **External references:** none in workflows. Only docs mention the old name (testflight-keychain README and docs, pengutool skillpool docstrings), and GitHub redirects the URLs.


## 2026-10-12 · session (release + folder organization)

- **Asked (owner, directly):** release runner-agent and move the checkout to `/Volumes/DATA/repos` with the other repos, removing the old folder. Keep the runners unaffected, stopping and restarting them if needed, and organize the runner folders.
- **Plan:**
  - Merge #5 and #6, then tag v1.2.0.
  - Clone to `/Volumes/DATA/repos/runner-agent`.
  - Rename the deploy copy to `~/actions-runners/runner-agent` and reinstall the 4 helper agents from it.
  - Move `~/actions-runner-nduwork` to `instances/nduworkstation-nduwork` (svc.sh uninstall/install while idle).
  - Remove the empty `_tool-cache` and the old checkout and worktrees.

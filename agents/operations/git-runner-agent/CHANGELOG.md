# Changelog

## 2026-10-12

- Renamed the GitHub repo `nduworker/git-runners-setup` to `nduworker/runner-agent` (GitHub redirects the old URL).
- Organized the runner folders. The checkout moves to `/Volumes/DATA/repos/runner-agent` with the other repos. The
  deploy copy is `~/actions-runners/runner-agent`. The standalone nduwork runner moves from `~/actions-runner-nduwork`
  to `~/actions-runners/instances/nduworkstation-nduwork`, still managed by `svc.sh`. The unused empty
  `~/actions-runners/_tool-cache` is removed.
- Restructured into the skill-repo layout. Added the skills `runner-health` (absorbs the pi `runner-stats`
  skill), `runner-setup` and `runner-inventory`, plus `AGENTS.md`, the memory protocol, subject logs and tests.
  The top-level scripts are unchanged.

## 2026-10-08

- Helper LaunchAgents run from the internal deploy copy. Added machine-health checks `xcode_dirs` and
  `publish_dispatch`, and the oh-tidepool 06:00 publish timer (PR #5).

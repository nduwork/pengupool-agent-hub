# GitHub Actions Runner Setup

> **Skill repo.** Agents start from `AGENTS.md`. Method lives in `skills/<task>/SKILL.md` (`runner-health`,
> `runner-setup`, `runner-inventory`), a read-only archive of earlier work in `logs/`
> (indexed in `logs/INDEX.md`), and owner preferences in PenguPool memory. Checks:
> `python3 -m unittest discover -s tests -v`.

This repo packages a lightweight way to run multiple self-hosted GitHub Actions runners on one macOS machine without keeping four full duplicated installs on disk.

## Layout

The setup uses one canonical runner install plus APFS copy-on-write clones for each registered runner instance:

```text
~/actions-runners/                    # everything runner-related, internal disk only (launchd can't reach /Volumes)
  template/                           # canonical runner install (setup_runners.sh re-extracts it)
  downloads/                          # cached runner tarballs
  instances/                          # one registered runner per dir (APFS clones of template/)
    nduworkstation-1 … -9/            #   careerlifty
    nduworkstation-<repo>[-N]/        #   one group per repo (oh-tidepool, conference-note, agenton, pengutool, …)
    nduworkstation-nduwork/           #   nduwork (svc.sh-managed)
  runner-agent/                       # deploy copy of this repo; the helper LaunchAgents run from here
  *.json, *.log                       # helper outputs: runner-stats, machine-health(+state), check, publish-dispatch
```

The checkout itself lives at `/Volumes/DATA/repos/runner-agent` (`~/Documents/repos/runner-agent`),
with the other repos. Nothing runs from it.

Why this works better than four separate full copies:

- Each runner still has its own real local path, which the GitHub runner binaries expect.
- `cp -cR` on APFS creates copy-on-write clones, so disk usage stays low.
- Each instance keeps its own `.runner`, `.credentials`, `_work`, and logs.

## Prerequisites

- macOS on an APFS volume
- `gh` CLI installed and authenticated
- If you see `401 Unauthorized`, re-authenticate with `gh auth login -h github.com`
- Access to administer self-hosted runners for the target repository
- Xcode command line tools

## Files

- `setup_runners.sh`: downloads the runner, prepares the template, clones the instances, and registers them
- `git_runners.sh`: starts, stops, restarts, and checks status via per-runner LaunchAgent plists
- `check_runners.sh`: daily runner liveness + version-drift check
- `runner_stats.sh`: writes a JSON snapshot of every runner (see `skills/runner-health`)
- `machine_health.sh`: boot-time/per-hour kernel-panic + reboot-killed-job watch
- `publish_timer.sh`: daily 06:00 Pacific dispatch of oh-tidepool's `publish-public-data.yml`
- `scripts/`: the Python builders behind `runner_stats.sh` and `machine_health.sh`
- `docs/testflight-setup.md`: pointer to the canonical TestFlight setup + machine-health interface in `nduworker/testflight-keychain` (docs/)

## Quick Start

```bash
cd /path/to/this/repo
chmod +x setup_runners.sh git_runners.sh

export GITHUB_OWNER="nduworker"
export GITHUB_REPO="careerlifty"
export RUNNER_LABELS="self-hosted,macOS,ARM64,nduwork"

./setup_runners.sh
./git_runners.sh start
./git_runners.sh status
```

By default the setup script creates these runner names:

- `nduworkstation-1`
- `nduworkstation-2`
- `nduworkstation-3`
- `nduworkstation-4`
- `nduworkstation-5`
- `nduworkstation-6`
- `nduworkstation-7`
- `nduworkstation-8`
- `nduworkstation-9`

You can override them with `RUNNER_NAMES="runner-a runner-b runner-c runner-d"`, or change the count with `RUNNER_COUNT=9`.

## Configuration

Environment variables supported by `setup_runners.sh`:

- `GITHUB_OWNER`: required GitHub org or user owner
- `GITHUB_REPO`: required target repository name
- `RUNNER_VERSION`: optional, defaults to `2.337.0`
- `RUNNER_ARCHIVE_URL`: optional direct archive URL override
- `RUNNER_ROOT`: optional runner root, defaults to `$HOME/actions-runners`
- `RUNNER_LABELS`: optional comma-separated labels, defaults to `self-hosted,macOS,ARM64`
- `RUNNER_GROUP`: optional runner group
- `RUNNER_WORKDIR_PREFIX`: optional work dir prefix, defaults to `_work`
- `RUNNER_NAMES`: optional space-separated runner names
- `RUNNER_COUNT`: optional number of `nduworkstation-N` runners, defaults to `9` (ignored when `RUNNER_NAMES` is set)
- `REPLACE_EXISTING`: optional, defaults to `true`

Environment variables supported by `git_runners.sh`:

- `RUNNER_ROOT`: optional runner root, defaults to `$HOME/actions-runners`
- `RUNNER_NAMES`: optional space-separated runner names

## Updating The Runner Version

When GitHub releases a new runner version:

```bash
export RUNNER_VERSION="2.337.0"
./setup_runners.sh
./git_runners.sh restart
```

The script refreshes the template install and recreates instance directories from it.

## Start And Stop

```bash
./git_runners.sh start
./git_runners.sh stop
./git_runners.sh restart
./git_runners.sh status
```

`start` installs a LaunchAgent plist per runner in `~/Library/LaunchAgents/` with `RunAtLoad` and `KeepAlive`, so runners come back automatically at login and relaunch after a crash or runner self-update. `stop` removes the plist, so a stopped runner stays stopped.

Each runner writes logs to:

```text
~/actions-runners/instances/<runner-name>/runner.log
```

## Installing LaunchAgents (run from the internal deploy copy)

This checkout lives on `/Volumes/DATA`, which macOS TCC denies to launchd jobs
(`bash: …: Operation not permitted`; all helper agents silently failed from
2026-10-04 to 2026-10-08). Every `install` therefore refuses a `/Volumes` path.
Deploy a copy to the internal disk and install from there; re-run after any change:

```bash
rsync -a --delete --exclude .git --exclude .step-status --exclude __pycache__ \
  ./ ~/actions-runners/runner-agent/
cd ~/actions-runners/runner-agent
./machine_health.sh install; ./check_runners.sh install; ./runner_stats.sh install; ./publish_timer.sh install
```

## Daily publish dispatch (oh-tidepool)

GitHub runs the publish workflow's crons hours late, so `publish_timer.sh` dispatches
`publish-public-data.yml -f require_freshness=true` at 06:00 host-local time
(America/Los_Angeles, DST-aware; a run missed while asleep fires on wake). The
workflow crons stay as a backup; the freshness gate skips a day already published.
Each dispatch writes `~/actions-runners/publish-dispatch.json` (log:
`publish-dispatch.log`), and machine-health alerts on a failed one (e.g. gh auth
expired; it needs the active gh account to have the `workflow` scope).
Disable with `./publish_timer.sh uninstall`.

## Daily Health Check

`check_runners.sh` verifies every runner is alive and running the latest released version:

```bash
./check_runners.sh          # run the check now
./check_runners.sh install  # install a daily 09:00 LaunchAgent
```

It flags any stopped runner or version drift, sends a macOS notification, and logs to `~/actions-runners/check.log`. The LaunchAgent is the macOS-native cron: it catches up a missed run after sleep, which `crontab` does not. To change the time, edit `~/Library/LaunchAgents/com.github.actions.check-runners.plist` and re-run `install`.

## Machine health (kernel panics + reboot-killed jobs)

`machine_health.sh` watches the box itself, not the runners:

```bash
./machine_health.sh          # run the check now
./machine_health.sh install  # RunAtLoad + hourly LaunchAgent
```

It detects and (via macOS notification) alerts on:

- **Kernel panics** — especially the panic that caused the current boot. A panic
  report is flushed during the reboot that follows it, so a `RunAtLoad` check
  fires right after a panic reboot with the reason. Alerts once per panic.
- **Runs left in_progress across a reboot** — impossible on a rebooted host.
- **Runs that failed across the reboot** — GitHub auto-fails a job whose runner
  lost communication, so a job killed by a panic usually shows as
  `completed/failure` spanning the boot rather than lingering `in_progress`.
  A killed run is marked **resolved** (and stops counting as outstanding) once a
  **later successful run of the same workflow** in the same repo exists.
- **A keychain left broken by host death** — the shared `testflight-keychain`
  action's cleanup trap cannot run if the host dies mid-job, which can leave the
  user default keychain pointing at an orphan `testflight-*.keychain-db`. The
  check flags a default that is ours or missing/nonexistent, our entries in the
  keychain search list, and orphan `testflight-*.keychain-db` files. This is a
  generic check that consumes the action's naming/lock contract; the keychain
  context itself is owned by
  [`nduworker/testflight-keychain`](https://github.com/nduworker/testflight-keychain).
- **Xcode dirs on an external volume** — runner jobs run under launchd, which
  macOS TCC denies access to `/Volumes/*`; xcodebuild then hangs forever in
  `mkdirat`/`open` instead of failing. Flags `~/Library/Developer/Xcode/`
  `DerivedData`, `Archives` or `iOS DeviceSupport` resolving to `/Volumes/` or
  not listable. Keep them on the internal disk, never symlinked to `/Volumes/DATA`.

State is kept in `~/actions-runners/machine-health-state.json` (so it never
re-alerts for a known problem); the current picture is written atomically to
`~/actions-runners/machine-health.json` (`ok`, `problems`, `panics_since_boot`,
`last_panic`, `orphaned_runs`, `reboot_killed_runs`, `unresolved_killed_runs`,
`resolved_killed_runs`, `keychain`, `xcode_dirs`, `publish_dispatch`). Logs to `~/actions-runners/machine-health.log`.

Keychain **repair** is explicit and safe:

```bash
./machine_health.sh repair   # reset default→login, drop our search-list entries, delete orphans
```

It takes the **same non-blocking `lockf` lock** the `testflight-keychain` action
holds (`~/Library/Keychains/.testflight-keychain.lock`, `-t 0`), so it never races
a live signing job: if the lock is busy it alerts and skips. A plain `check`
(alert-only) never takes the lock.

Auto-**redispatch** of reboot-killed runs is **off by default** (`REDISPATCH=0`);
a blind re-run could double-upload (e.g. a late TestFlight `pilot`). With
`REDISPATCH=1` the check only *logs* the `gh workflow run` it would issue. Set
`NO_ALERT=1` to suppress notifications, `FORCE_ALERT=1` to alert even for
already-recorded problems (testing).

> History: the first recorded panic was
> `panic-base+socd-2026-09-26-224130.000.panic` — `apcie[2:lan-1gb]` completion
> timeout on the physical 1GbE PCIe port (`ApplePCIEBaseT8132Port`), which
> rebooted the box and killed every in-flight job (18 runners at the time). It
> is hardware/firmware-level; if it recurs, treat it as a service signal. That
> panic also left an orphan `testflight-*.keychain-db` as the user default,
> breaking the next signing job — which is why the keychain check exists.

## Cleanup

To remove all locally registered runners from GitHub and stop them:

1. Run `./git_runners.sh stop`
2. For each runner directory under `~/actions-runners/instances`, run `./config.sh remove --token <remove-token>`
3. Delete `~/actions-runners`

## Notes

- Do not commit live runner directories, `.runner`, or `.credentials` files.
- Do not symlink the entire runner install. The GitHub runner scripts resolve their real path and will break in that layout.
- If jobs queue but do not start, confirm the runner labels in your workflow match the labels passed during registration.
- If `./setup_runners.sh` fails with `401 Unauthorized`, run `gh auth status -h github.com` and re-login if the stored token is invalid.

## Current runner inventory (all on this Mac, macOS arm64)

All runners run locally as launchd KeepAlive services (`git_runners.sh start/status`; standalone `nduwork` uses `svc.sh`). Shared labels across repos are `self-hosted, macOS, ARM64` plus repo-specific labels below.

| Repo | Runner (dir) | Count | Labels | Registered how | Notes |
|------|---------------|-------|--------|----------------|-------|
| `nduworker/careerlifty` | `nduworkstation-1`…`-9` (`~/actions-runners/instances/nduworkstation-N`) | 9 | `self-hosted, macOS, ARM64, nduwork` | `./setup_runners.sh` (repo-scoped) | Original pool; all online |
| `nduworker/conference-note` | `nduworkstation-conference-note` (~/actions-runners/instances/) | 1 | `self-hosted, macOS, ARM64` | `./setup_runners.sh` (repo-scoped) | online |
| `nduworker/conference-note-cost` | `nduworkstation-conference-note-cost` (~/actions-runners/instances/) | 1 | `self-hosted, macOS, ARM64` | `./setup_runners.sh` (repo-scoped) | online; test + Firestore-emulator CI (GitHub-hosted minutes are billing-blocked) |
| `nduworker/oh-tidepool` | `nduworkstation-oh-tidepool`, `-2`, `-3`, `-4` (~/actions-runners/instances/) | 4 | `self-hosted, macOS, ARM64, nduwork` | `./setup_runners.sh` (repo-scoped) | online; workflows switched to it |
| `nduworker/agenton` | `nduworkstation-agenton` (~/actions-runners/instances/) | 1 | `self-hosted, macOS, ARM64, agenton` | `./setup_runners.sh` (repo-scoped) | online; CI and TestFlight |
| `nduworker/nduwork` | `nduworkstation-nduwork` (`~/actions-runners/instances/nduworkstation-nduwork`) | 1 | `self-hosted, macOS, ARM64, nduwork` | `svc.sh` single-instance | online; `OLLAMA_MODEL=qwen3.8:27b` var |
| `nduwork/pengutool` | `nduworkstation-pengutool`, `-2` (~/actions-runners/instances/) | 2 | `self-hosted, macOS, ARM64` | `./setup_runners.sh` (repo-scoped) | online; note: owned by the **`nduwork` org** and **public** |
| `nduwork/pengupool-agent-hub` | `nduworkstation-pengupool-agent-hub`, `-2` (~/actions-runners/instances/) | 2 | `self-hosted, macOS, ARM64` | `./setup_runners.sh` (repo-scoped) | online; private, `nduwork` org; `check.yml` runs on it |

**Total: 21 self-hosted runners, all online.**

> Most repos live under the personal user account `nduworker`; `pengutool` is under the **`nduwork` Organization** and is a **public** repo (unlike the rest). Idle runners consume ~no resources (only a keep-alive listener process), so keeping many instances is fine.

**Important constraint:** `nduworker` is a **personal (User) account**, not an Organization. GitHub only supports shared runner *pools* (org-level runner groups) for organizations — a personal account can only register runners **per repository**. So these runners are repo-scoped and a repo A runner cannot run repo B jobs. A true shared pool would require converting `nduworker` to an org (human action, web UI).

**Toolchain present on the host (for self-hosted macOS jobs):** Xcode 26.6 (`/Applications/Xcode.app`, override via `XCODE_PATH`), xcodegen, fastlane, Homebrew Ruby 4.0 (`/opt/homebrew/bin/bundle`; avoid the broken system `/usr/bin/bundle`/Ruby 2.6), python3.13 (`/opt/homebrew/bin/python3.13`; Homebrew blocks system pip via PEP-668 so use a venv), local Ollama (models incl. `qwen3.8:27b`), Docker Desktop (must be launched before buildx).

**Known gaps / human-needed:** `oh-tidepool` GCP deploy needs vars `ENABLE_GCP_DEPLOY=true`, `GCP_PROJECT_ID/GCP_REGION/GCP_ARTIFACT_REPOSITORY/GCP_RUNTIME_SERVICE_ACCOUNT` (`HOST_*` too) and secrets `GCP_WORKLOAD_IDENTITY_PROVIDER`/`GCP_DEPLOYER_SERVICE_ACCOUNT` (none set yet). TestFlight secrets are present on `oh-tidepool` and `conference-note`.

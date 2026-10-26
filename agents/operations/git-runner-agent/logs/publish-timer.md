# publish-timer

oh-tidepool's daily publish dispatch from this host.

## 2026-10-08 · session

- **Asked:** oh-tidepool's "Publish public briefing" runs were hours late, and the owner approved a host timer at 06:00 Pacific.
- **Found:**
  - Every scheduled run had `createdAt == startedAt` since 2026-10-01, so no run ever queued for a runner. The lag is GitHub's scheduler, about 4–7 h.
  - The `[self-hosted, macOS, ARM64, nduwork]` labels resolve to oh-tidepool's 4 runners, all online, and the job's paths (`~/.venvs/oh-tidepool-publish-ci`, `/opt/homebrew`) are internal.
- **Done:**
  - `publish_timer.sh install` from the deploy copy (`com.github.actions.publish-timer`, 06:00 America/Los_Angeles) runs `gh workflow run publish-public-data.yml -R nduworker/oh-tidepool -f require_freshness=true`.
  - The result is written to `~/actions-runners/publish-dispatch.json`, and machine-health flags a failure.
  - gh auth was verified under launchd: active account `nduworker`, with the `workflow` scope.
- **Outcome:** installed, with the first timer-driven run on 2026-10-09. The workflow crons are kept as a backup.
- **Evidence:** PR #5.

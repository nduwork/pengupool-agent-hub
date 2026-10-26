# xcode-tcc-hang

Runner jobs hanging because launchd is TCC-denied `/Volumes/DATA`.

## 2026-10-08 · session

- **Asked:** oh-tidepool reported xcodebuild on oh-tidepool-2/-3 hung at 0% CPU in `IDEOnDiskLogStore … mkdirat`. A TestFlight dry run held the shared keychain lock.
- **Done:**
  - Reproduced with a throwaway LaunchAgent. It hung under both `ProcessType=Background` and `Standard`, and a plain `mkdir` on `/Volumes/DATA` from launchd got EPERM.
  - The same probe with internal DerivedData finished in 4–5 s.
  - With the owner's OK, replaced the `~/Library/Developer/Xcode/{DerivedData,Archives,iOS DeviceSupport}` symlinks with internal dirs. Archives were copied back and verified identical; the originals stay on `/Volumes/DATA`.
  - Killed oh-tidepool's hung CI build (they offered), and conference-note's hung TestFlight job, which held the keychain lock (owner's OK).
  - Added the machine-health `xcode_dirs` check.
- **Outcome:** a live conference-note TestFlight rerun archived internally and compiled normally, and oh-tidepool's retries were unblocked.
- **Open:**
  - Why access worked on Oct 5–6 and failed on Oct 8 is unknown; `log show` and `TCC.db` aren't readable here.
  - The testflight-keychain action should time out the locked command and kill its process group on cancel. That belongs to `nduworker/testflight-keychain`.
- **Evidence:** PR #5. Stacks from `sample` were taken on the host and not kept.

## 2026-10-08 · session (follow-up)

- **Found:** the helper LaunchAgents (machine-health, check-runners, runner-stats) had all failed since about 2026-10-04 (`bash: …/repos/git-runners-setup/…: Operation not permitted`), because `~/repos` points at `/Volumes/DATA`.
- **Done:** deployed an internal copy at `~/actions-runners/git-runners-setup`, reinstalled all agents from it, and verified each one under launchd. Every `install` now refuses a `/Volumes` path.
- **Evidence:** `~/actions-runners/machine-health.log`; PR #5.

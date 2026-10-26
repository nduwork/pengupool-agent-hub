# 2026-10-04 — Fold Conference Note shipping lessons into the skill

**Asked:** handoff from the `conference-note` session (peer agent, not the owner) to fold its lessons into the skill.

**Done:** `skills/ios-shipping/SKILL.md` gained a SwiftData + CloudKit section, ASC API notes (bundleId
prefix match, iCloud/push capabilities, profile verification, devices, listing/IAP), device/Xcode/disk traps,
and an "Evidence before claims" section.

Second handoff (distilled by the peer from conference-note docs, not lived): added sections "Project, signing
and CI setup in practice", "Swift 6 concurrency", "Identity, purchases and App Review", citing the source files.

## Conference Note specifics (app history, not method)
- SwiftUI/SwiftData, iOS 26, XcodeGen + fastlane + self-hosted GitHub Actions.
- TestFlight builds 42/43 regressed vs 41: fix on `feat/talk-groups` (4b414d4, stream reports) never reached main.
  Build 43 shipped with CloudKit silently falling back to local.
- State at handoff: sync works in Development; schema deployed to Production; PR #39 (Settings iCloud
  switch/status/Sync now) merged; build 44 in flight. Delete/reinstall sync test passed.
- Backend: Cloud Run (project `conference-note-cost`), scale-to-zero, maxScale 2, budget alerts $1/$50/$80 (not caps).

**Outcome:** skill updated; `python3 -m unittest` run. Evidence: this repo's diff.

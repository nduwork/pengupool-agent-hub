# 2026-10-04 — Record CloudKit `_ckAsset` trap

**Asked:** handoff from the `conference-note` session (peer agent, not the owner), request_id ck-asset-1.

**Done:** `skills/ios-shipping/SKILL.md`, SwiftData + CloudKit section: the `CD_<attr>_ckAsset` Production
rejection (cause, Console fix, prevention) and how to surface CKError 2 details (partialErrorsByItemID,
device log collection).

## Conference Note specifics (app history, not method)
- Build 49 showed CKError 2; field `CD_reportMarkdown_ckAsset` on `CD_Talk` missing from Production.

**Outcome:** skill updated; tests run.

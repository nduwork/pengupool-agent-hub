---
name: voice-check
description: Checks every synthesized passage against the script and the brief before mixing, and records a verdict. Use after synthesis, before the mix.
triggers:
  - check voice takes
  - verify voice over
  - word match
  - listen verdict
---

# Voice check

Run this after synthesis and before mixing. Check each passage against its script text and the
fixed brief. Record the result in the report at the session's report path.

For each passage, record and verdict each of these:

1. **Word match.** Compare the take with the script. Note every wrong word, dropped word and added
   word, with its position.
2. **Number words in order.** Each number, unit and name is spoken as written and in the script's
   order.
3. **First and last word survive.** The first and last word are present and not clipped at a loud
   edge.
4. **Longest internal gap.** Measure the longest silent gap inside the passage and record it
   against the session's maximum internal gap. A gap in silence over that maximum does not change
   the verdict; `voice-mix` caps it (its rule 5). A gap that forces a cut inside a word fails.
5. **Measured pace.** Words per minute from the take's word count and duration; compare it with the
   brief's band. Measure, do not estimate.
6. **Click at a join.** Listen at every join inside the take and at both edges. Record any click.

## Verdict

Give each passage exactly one:

- **PASS** — every check holds.
- **FAIL** — a named defect that repair or re-voice must fix.
- **LISTEN** — a person must hear this passage before the piece ships. LISTEN is not a pass, and it
  does not become one without that listen.

For any FAIL, name the defect class from `references/artefacts.md` and the passage index, and route
each verdict by class:

- **FAIL** with a named defect class goes to `voice-repair`.
- **LISTEN** goes to the session, for a person to hear. A LISTEN is not a repair ticket, and it
  does not go to `voice-repair`. Only when that listen names a defect does the passage become a
  FAIL and go to `voice-repair`.
- **PASS**, or repaired and re-checked, goes to `voice-mix`.

## Must not

- Call a LISTEN resolved without a person listening to that passage.
- Rewrite the script to match what the engine said.
- EQ or process a clipped word instead of re-voicing it.
- Re-voice more than the defect needs.
- Treat an engine's own report as a substitute for listening and measuring.

## Reference

`references/artefacts.md` lists the breaking-sound classes, their mechanism and the cheapest test.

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
   the verdict; `voice-mix` caps it (its rule 5). A gap that forces a cut inside a word fails. The detector
   is stricter: with `--max-gap` it gives FAIL, because a new take costs less than a cut.
5. **Measured pace.** Words per minute from the take's word count and duration; compare it with the
   brief's band. Measure, do not estimate.
6. **Click at a join.** Listen at every join inside the take and at both edges. Record any click.

## Run the detector

```bash
python3 skills/voice-check/scripts/check_take.py --script <passage.txt> --whisper-model <small model> --confirm-model <larger model> --max-gap <seconds> --hard-words "<name>, <term>" <take1.wav> <take2.wav> <take3.wav> --json <report.json>
```

- It works on takes from any engine: WAV, 16, 24 or 32-bit, mono or stereo. Convert other formats to WAV first.
- Give all takes of one passage in one call, three or more. Each is then compared with the others, which is the
  only way it can see a level or pitch step, a robot-like word or a word said twice in another tone.
  Never mix voices or texts in one call; it prints a WARNING when two takes sound like two voices.
- The word check is for English only. In another language use `--no-words`, and a person compares each take with the script.
- `--hard-words` lists the script's names and rare terms. Whisper misspells them; a wrong word there is LISTEN. Any other
  real word in the place of the script's word ("plants" for "planets") is FAIL. When the two sound exactly alike ("hair"
  for "hare"), the voice is right: list the script's word.
- Exit 0 is all PASS, 1 any FAIL, 2 bad file or setup, 3 LISTEN only. It prints the time of each hit;
  `references/artefacts.md` says what each kind means and what is not covered.
- Run it with `--selftest` once per session. `--selftest <take.wav> ...` plants the faults in your own takes, to show
  that it finds them in this voice.
- **Without Whisper:** run it with `--no-words <take.wav> ...` in place of `--script` and the models. It then checks the
  sound only and never says PASS. A person must compare each take with the script, word by word, before it can pass.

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

- Use a LISTEN take while a PASS take of the same passage exists.
- Call a LISTEN resolved without a person listening to that passage.
- Rewrite the script to match what the engine said.
- EQ or process a clipped word instead of re-voicing it.
- Re-voice more than the defect needs.
- Treat an engine's own report as a substitute for listening and measuring.

## Reference

`references/artefacts.md` lists the breaking-sound classes, their mechanism and the cheapest test.

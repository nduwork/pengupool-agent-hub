---
name: voice-repair
description: Chooses re-voice, edit or re-encode for a named voice-over defect and says which. Use after voice-check fails or a mix target is missed.
triggers:
  - fix voice take
  - re-voice a passage
  - repair audio defect
  - wrong word in voice over
---

# Voice repair

Start from a named defect: a FAIL from `voice-check`, or a missed loudness or true-peak target from
`voice-mix`. A LISTEN is not a named defect; it goes to the session for a person to hear, and only
becomes a repair ticket when that listen names the defect class. Pick one of re-voice, edit or
re-encode, say which and why, and fix only that defect. Re-voice the whole passage, never one line
inside it.

## Re-voice

Use when the defect is in what was said or how the voice produced it:

- A clipped word at a loud edge.
- A measured pace outside the brief's band.
- A wrong word, number or name.
- Wrong emotion, accent or pitch character.
- A pause that forces a cut inside a word.
- Codec damage baked into the take.
- Mouth noise inside a word.

A second take helps only when the fault moves. When the same fault comes back at the same word in four takes, and
in three of every four, that voice stumbles on that word: ask the session for another wording or another voice, and do not spend
the rest of the takes.

With `voice_run.py`, set another `out` in `job.json` for a new take: in the same folder it uses the takes it has.

## Edit

Use when the take is right and the defect is in the seams, level or noise floor:

- Level between passages.
- DC offset.
- Mild sibilance.
- A click that sits in room tone.
- An over-long pause in silence that `voice-mix` did not cap.
- Loudness and true peak.
- One resample.
- An edge that has room tone to fade into.

## Re-encode

Use when the take is clean but the export broke it: a wrong format, rate or bitrate. Encode once
from the clean source; do not stack a second lossy pass.

## After the repair

- Re-run `voice-check` on the repaired passage and record the before and after.
- Re-run the `voice-mix` measurement when the repair touched level or timing.
- Say which repair was used, and on which passage, in the report.

## Must not

- Time-stretch speech. A pace outside the brief's band is a re-voice.
- De-click inside speech; a click in a word is a re-voice.
- Paper over a wrong word with processing.
- Apply more than one repair to the same defect without saying so.
- Keep a repaired file that has not been re-checked.

---
name: voice-brief
description: Fixes one voice-over brief and an ear-ready script before any passage is voiced. Use once per script version, before synthesis.
triggers:
  - voice over brief
  - rewrite for the ear
  - tone and pace
  - script to voice
---

# Voice brief

Do this before synthesis. Read the session inputs in `references/session-inputs.md`; ask once for
anything missing. Write the brief once and keep it fixed for every passage in this script version.

## The brief

State each of these in one or two sentences:

1. **Who speaks to whom.** The character or narrator and the audience.
2. **Tone, in one direction, with named exclusions.** For example, "warm and unhurried, never
   sing-song, urgent or salesy." One direction only; exclusions are what the take must not become.
3. **Pace as a words-per-minute band.** The band comes from the session. It is measured on the
   finished takes, so write the target, not a guess.
4. **Person.** First person or narration, as the piece requires.
5. **Clarity clause.** Every word intelligible at the session's target loudness and output format.
6. **Fidelity clause.** Say every word exactly as written: no paraphrase, no additions, no dropped
   words.
7. **Pronunciation cues only where a word needs one.** Keep them in a separate cue list keyed to
   that word. Never put a cue inside the spoken text.

Record the brief and the script version in the report file at the session's report path.

## Rewrite the script for the ear

- One idea per sentence; keep sentences short enough to say in one breath.
- Write numbers, units and symbols as they are spoken: "twenty-five kilograms", not "25 kg";
  "kilometres per hour", not "km/h". This holds for every engine: `voice-check` compares the words that were
  heard with the words in the script, and a symbol can count as a wrong word.
- Expand abbreviations that a reader would not read aloud.
- Use punctuation for breath: commas for short pauses, periods for full stops. Do not rely on line
  breaks, capitals or asterisks to carry delivery.
- Remove stage directions, camera notes and speaker labels from the spoken text. Keep them in a
  separate direction note.
- Leave the words themselves alone beyond these changes. The fidelity clause binds the take to this
  text.

## Must not

- Write a different brief for a different passage.
- Stack contradictory descriptors ("warm and cold", "fast and slow").
- Ask for an accent, or an impression of a real person.
- Promise that the engine will honour the brief. Verify the take instead, in `voice-check`.

Hand the fixed brief and the script to `voice-passages`.

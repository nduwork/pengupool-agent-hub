---
name: voice-mix
description: Joins checked passages into one finished voice-over mix at the session's loudness, true-peak and format targets. Use after every passage passes or is repaired.
triggers:
  - join voice passages
  - voice over mix
  - loudness and true peak
  - room tone bed
---

# Voice mix

Mix only from takes that PASS, or that were repaired and re-checked. Read the session inputs
first: loudness target, true-peak ceiling, maximum internal gap, sample rate, channels, output
format and paths.

For an Ollama speech model or Qwen3-TTS, `voice_run.py` in `voice-passages` does this whole step.

## Join

1. **Trim every passage the same way, on its own room tone.** Find the room tone at each edge and
   trim there. Apply the same rule to every passage; do not trim one tight and another loose.
2. **Gain-match every passage to the target before the joins.** Every passage reaches the same
   integrated loudness; do not set per-passage targets.
3. **Put an equal-power fade on each edge inside room tone.** The fade must sit in room tone, never
   on speech.
4. **Keep a quiet room tone under the whole track.** No pause between passages is dead silence; the
   bed comes from the takes' own room tone.
5. **Cap an over-long internal pause by cutting silence, never speech.** Cut at a zero crossing
   inside the pause and keep the remaining pause no longer than the session's maximum internal gap.

6. **Lengthen a short pause inside the pause.** Add quiet in the middle of the gap that is there, under the
   room tone; never next to a word.

## Finish

- Limit, then land the integrated loudness on the target after limiting.
- Keep the true peak under the ceiling, leaving headroom for the codec.
- Encode once, at the session's sample rate, channel count and output format.

## Emit

- The mix at the session's mix path.
- The timeline at the session's timeline path: passage index, start and end, gain, fade length,
  room-tone bed, and the measured loudness and true peak.
- When the session wants word times, a JSON list of every script word with its start and end in seconds,
  taken from the finished mix, not from the takes:

```bash
python3 skills/voice-mix/scripts/word_times.py --script <script.txt> --whisper-model <larger model> <mix.wav> --out <words.json>
```

  Add `--hard-words "<name>, <term>"` when the session lists hard words. Exit 1 means the mix does not say the script: that
  is a FAIL, not a file to patch by hand. Exit 2 means a file or the setup is wrong, not the mix.
- Per-frame mouth levels at the timeline path when the session's lip-sync input asks for them.
- The session's disclosure string, recorded in the report at the session's report path.

## Must not

- Compress or time-stretch to hit a duration.
- Normalise passages to different targets.
- Fade on speech instead of room tone.
- Encode twice: no intermediate lossy encode before the final one.
- Report the mix without measuring loudness and true peak on the file that ships.

---
name: voice-passages
description: Splits a fixed voice-over script into passages and keys one synthesis request per passage. Use after the brief is fixed, before synthesis.
triggers:
  - split script into passages
  - voice each passage
  - key takes by text
  - one request per passage
---

# Voice passages

Start from the fixed brief and the ear-ready script from `voice-brief`. Read the session inputs
first; ask once for anything missing. Do not begin synthesis until the engine, voice, output format
and paths are known.

## Split

- A passage is one emotional beat or one scene. Do not split mid-sentence.
- Respect the scene boundaries the session names.
- Keep every passage under the engine's input cap with margin. When the cap is unknown, ask; do not
  guess a character limit.
- Keep the passage text verbatim from the script. No trimming, no rewriting at this step.
- Record the passage map in the report: index, first and last words, and the take path for each.

## Key every take

Give each request a key made of the engine, model (when one is required), voice id, the script
version, the brief version and the passage text. Record the key with the take.

- The script version is part of every key, so a fresh script version changes every key and the whole
  story is re-voiced. Do not carry takes from an older version into it.
- Within one script version, only a changed passage or a changed brief changes the keys it touches,
  so only those passages are re-voiced.
- Store takes at the paths the session names, one file per passage, named by index and key.

## Takes

Some engines read the same text differently every time. Voice each passage as many times as the session
says, check every take, throw out each FAIL and keep the cleanest. Stop at the session's limit and report;
do not lower the check to get a take through.

## One request per passage

Send one synthesis request for each passage, with the same brief, voice and output settings every
time. Do not batch passages into one request, and do not shorten a passage to fit a cap by cutting
words; ask the session how to split it instead.

## Engine option

When the session names an Ollama speech model, follow `references/ollama-phonon.md` for the check and the
request; for Qwen3-TTS, follow `references/qwen-tts.md`. To do the whole job in one run, follow `references/local-run.md`, which also covers the audition when no
voice is fixed. Any other engine the session names is used as the session says. When the session has no
engine, recommend one of these two: Qwen3-TTS on a Mac with Apple silicon, because it takes a tone instruction; else an Ollama speech
model. Neither is used without the session's yes.

## Must not

- Splice an old take into a fresh read.
- Re-voice one line inside a passage; re-voice the whole passage.
- Assume a character cap, a sample rate or a format.
- Change the script to make it fit the engine.

Hand the takes and the passage map to `voice-check`.

# Ollama speech model

Use it once the session says yes. It is local, free, needs no key and is quick to install. Be honest about the sound: a listener
found one of the Phonon voices robot-like in a finished recording, although every check was clean. For more life
and a tone instruction, see `qwen-tts.md`. Any other engine the session names stays valid. For the whole job in one run, see `local-run.md`. If the engine or model
changes, the model name, voices and limits here change with it.

## Before the first passage

Run once, with the session's Ollama host, model and voice:

```bash
python3 skills/voice-passages/scripts/ollama_tts.py check --host <host> --model <model> --voice <voice>
```

It never pulls. Exit codes:

| Exit | Meaning | Do |
| --- | --- | --- |
| 3 | Ollama not reachable | Tell the owner the printed message |
| 4 | Model not installed | Tell the owner; the message names the `ollama pull <model>` the owner runs |
| 5 | Not a speech model | Tell the owner |
| 6 | Voice not offered | Ask the session for another voice; do not pick one |
| 7 | Passage over 4096 characters | Split it in `voice-passages` |
| 8 | Reply is not a WAV file | Treat the take as FAIL; re-voice |
| 9 | Ollama answered an HTTP error | Report the printed status and body |
| 10 | No answer in time | Tell the session; then run it again, or split the passage |

After 3, 4, 5 or 9, offer the session's other engine or stop; do not fall back by yourself.

## One passage

```bash
python3 skills/voice-passages/scripts/ollama_tts.py speak --host <host> --model <model> --voice <voice> --text-file <passage.txt> --out <take.wav>
```

Rules the engine imposes, to carry into the brief and the checks:

1. One request is at most 4096 characters. Split in `voice-passages`; never cut words.
2. Output is a 24 kHz mono 16-bit WAV. Convert once, at the mix, to the session's format.
3. There is no speed or instruction control (the speech docs return an error for them): a brief's tone and pace cannot be requested.
   Pace and tone are verified in `voice-check`; a miss is a re-voice with a different voice, other
   punctuation or longer pauses, not a prompt change.
4. A streamed WAV header can have its size fields unset. Read the take with a tool that ignores
   them, or re-wrap it once before measuring.
5. Languages other than English come from the larger checkpoints, whose licence is non-commercial.
   Check the licence on the model's own page against the session's use before voicing.
6. The speech docs name a minimum Ollama version (compare `ollama --version`), and the model's library
   page names the platforms it runs on. If `check` cannot reach it, that is exit 3, not a reason to
   switch engines silently.

## Writing rules for this engine

The text is the only control. These were measured on this kind of model; test again when the model changes.

1. Read a scene as one passage, not line by line. It leaves no joins to hide.
2. A full stop makes the longest pause. A comma, semicolon, colon or spaced hyphen makes about half of it. An
   em dash makes almost none and rushes the words, so do not use one for a breath.
3. An ellipsis and a blank line pause no longer than a full stop. For a longer pause set `after` in `job.json`.
4. To slow a reading down, lengthen the pauses or audition a slower voice. Shorter sentences do not slow it, and
   can make it quicker.
5. Exclamation marks change little. A question mark lifts the end, but a long question is read fast; keep
   questions short.
6. Contractions change pace and pitch only slightly; use them where the brief's tone wants them, not as a fix.
7. Numbers and units: write them as spoken words, as `voice-brief` says for every engine.
8. The same text gives a different take each time, so voice several and keep the cleanest. A fault that returns
   at the same word in four takes, and in three of every four, belongs to that voice: change the wording or the voice.

Run the script's own test with `python3 -I skills/voice-passages/scripts/ollama_tts.py --selftest`; it
uses a stub server and never touches a real Ollama.

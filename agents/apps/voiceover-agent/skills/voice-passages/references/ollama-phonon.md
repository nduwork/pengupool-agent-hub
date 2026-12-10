# Ollama speech model (optional engine)

Use only when the session names an Ollama speech model as the engine. It is local and needs no key.
Any other engine the session names stays valid; this file is not a default. If the engine or model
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
| 10 | No answer in time | Retry once, or split the passage |

After 3, 4, 5 or 9, offer the session's other engine or stop; do not fall back by yourself.

## One passage

```bash
python3 skills/voice-passages/scripts/ollama_tts.py speak --host <host> --model <model> --voice <voice> --text-file <passage.txt> --out <take.wav>
```

Rules the engine imposes, to carry into the brief and the checks:

1. One request is at most 4096 characters. Split in `voice-passages`; never cut words.
2. Output is a 24 kHz mono 16-bit WAV. Convert once, at the mix, to the session's format.
3. There is no speed or instruction control (the speech docs return an error for them): a brief's tone and pace cannot be requested.
   Pace and tone are verified in `voice-check`; a miss is a re-voice with a different voice or a
   re-split, not a prompt change.
4. A streamed WAV header can have its size fields unset. Read the take with a tool that ignores
   them, or re-wrap it once before measuring.
5. Languages other than English come from the larger checkpoints, whose licence is non-commercial.
   Check the licence on the model's own page against the session's use before voicing.
6. The speech docs name a minimum Ollama version (compare `ollama --version`), and the model's library
   page names the platforms it runs on. If `check` cannot reach it, that is exit 3, not a reason to
   switch engines silently.

Run the script's own test with `python3 -I skills/voice-passages/scripts/ollama_tts.py --selftest`; it
uses a stub server and never touches a real Ollama.

# Ollama speech model (optional engine)

Use only when the session names an Ollama speech model as the engine. It is local and needs no key.
Any other engine the session names stays valid; this file is not a default. If the engine or model
changes, the model name, voices and limits here change with it.

## Before the first passage

Run once, with the session's Ollama host, model and voice:

```bash
python3 skills/voice-passages/scripts/ollama_tts.py check --host <host> --model <model> --voice <voice>
```

It never pulls. On exit 3 (Ollama not reachable), 4 (model missing) or 5 (not a speech model), stop and
tell the owner the printed message; for 4 that message names the `ollama pull <model>` the owner runs.
On 6 the voice is not offered: ask the session for another, do not pick one. After any of these, offer
the session's other engine, or stop; do not fall back by yourself.

## One passage

```bash
python3 skills/voice-passages/scripts/ollama_tts.py speak --host <host> --model <model> --voice <voice> --text-file <passage.txt> --out <take.wav>
```

Rules the engine imposes, to carry into the brief and the checks:

1. One request is at most 4096 characters. Split in `voice-passages`; never cut words.
2. Output is a 24 kHz mono 16-bit WAV. Convert once, at the mix, to the session's format.
3. There is no speed, style or instruction control: a brief's tone and pace cannot be requested.
   Pace and tone are verified in `voice-check`; a miss is a re-voice with a different voice or a
   re-split, not a prompt change.
4. A streamed WAV header can have its size fields unset. Read the take with a tool that ignores
   them, or re-wrap it once before measuring.
5. Languages other than English come from the larger checkpoints, whose licence is non-commercial.
   Check the licence on the model's own page against the session's use before voicing.
6. It runs on the platform the model's page names (Apple Silicon macOS at the time of writing). If
   `check` cannot reach it, that is exit 3, not a reason to switch engines silently.

Run the script's own test with `python3 -I skills/voice-passages/scripts/ollama_tts.py --selftest`; it
uses a stub server and never touches a real Ollama.

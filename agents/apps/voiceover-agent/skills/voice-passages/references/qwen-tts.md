# Qwen3-TTS (local engine that takes a tone instruction)

It runs on a Mac with Apple silicon, offline, free and without a key. It reads with more life than most local models,
and differently every time. Use it once the session says yes. `local-run.md` has the whole job in one run.

## Install

The user does this once; you only give them the commands, and never run them yourself. About 5.5 GB. `<folder>` is any
empty folder, as a full path. `<name>` is a name for the weights; it becomes `model` in `job.json`.

```bash
python3.13 -m venv <folder>/venv    # 3.11 or newer; the python3 of macOS is too old
<folder>/venv/bin/pip install --only-binary :all: mlx-audio==0.6.13 mlx==0.33.0 transformers==5.27.1 huggingface-hub==2.8.0
HF_HOME=<folder>/cache <folder>/venv/bin/hf download mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16 --revision 52f4770fd9726457eae3d3b6aa92047a25a10776 --local-dir <folder>/<name>
shasum -a 256 <folder>/<name>/model.safetensors    # 3a791fb8250fc32ab0259b679d834159d3c8516af62f033ff2b9f42913e3fab6
```

The model's page names the licence (Apache 2.0 for this revision); check it against the session's use. To remove the engine,
the user deletes the folder.

## Check

```bash
python3 skills/voice-passages/scripts/qwen_tts.py check --folder <folder> --model <name> --voice <voice>
```

| Exit | Meaning | Do |
| --- | --- | --- |
| 3 | No engine in this folder | Tell the owner; give the commands above |
| 4 | Weights missing or half downloaded | Tell the owner; the download command goes on where it stopped |
| 5 | Another Qwen3-TTS model | Tell the owner; only CustomVoice has these voices |
| 6 | Voice not offered | Ask the session for another voice; do not pick one |
| 7 | Passage over 4096 characters | Split it in `voice-passages` |
| 8 | No sound | Treat the take as FAIL; re-voice |
| 9 | The engine failed | Report the printed message |
| 10 | Not finished in time | Tell the session; then run it again, or split the passage |

## job.json

- `host`: `<folder>`, the full path. `model`: `<name>`.
- `tone`: one or two sentences on how to read, from the brief: who speaks, to whom, the mood, what to avoid. For example "A warm,
  lively storyteller reading to young children, with natural ups and downs and little pauses, never like an announcer."
  One tone for the whole script. Do not name a real person in it.
- `takes`: 3 or more. `pick`: leave it out until a person has chosen.

## Voices

Suggest Ryan first and Aiden second: they are the two native English voices, and a listener preferred them. Suggest the others when a
script needs several voices, and say that an accent may be heard. The session chooses.

| Voice | | Native language | The maker's description |
| --- | --- | --- | --- |
| Ryan | man | English | dynamic, strong rhythm |
| Aiden | man | English (American) | sunny, clear |
| Serena | woman | Chinese | warm, gentle, young |
| Vivian | woman | Chinese | bright, slightly edgy, young; the least steady here, so allow more takes |
| Sohee | woman | Korean | warm, rich emotion |
| Ono Anna | woman | Japanese | playful, light |
| Eric | man | Chinese (Sichuan) | lively, slightly husky |
| Dylan | man | Chinese (Beijing) | youthful, clear |
| Uncle Fu | man | Chinese | seasoned, mellow |

## A person picks the take

Three takes of one script read at 110, 123 and 152 words per minute. So:

1. The runner does not measure a take against the others. It still checks each for wrong words, breaks and jumps.
2. It builds `voice.wav` from the cleanest take, and `status` asks for a choice. Send the usable takes; a person hears them.
3. Write the chosen numbers into `pick`, one for each passage, also when the one used stays: `[2]`, or `[2, 1]` for two passages.
   `record` then builds the files from those takes and voices nothing new.
4. Two passages can differ in mood and pace. Keep a scene in one passage, and let the person hear the joins.
5. Propose a `pace` of [100, 170]; full scripts came out at 110 to 160.

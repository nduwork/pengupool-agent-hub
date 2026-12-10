---
name: direct-video
description: Generates one mp4 with h3.c from a local MiniMax-H3 snapshot. Use when the assignment asks for a generated video file, not an HTML motion render.
triggers:
  - generate a video
  - text to video
  - local video model
  - h3.c
  - mp4 from a prompt
---

# Direct video

Generate one mp4 from a text prompt. This is not `motion-video-agent`. Do not write an HTML scene
and do not render frames in a browser. Do not claim a cloud API.

The same binary can take a first frame, a first and last frame, or ordered reference images.
Reference images need the Ref2VA checkpoint in the snapshot and cannot be combined with a frame
anchor.

## Rules

1. One identity mechanism per run, and name it: a first frame, a first and last frame, or ordered
   reference images. Never combine a frame anchor with reference images. FL2VA and Ref2VA are
   separate checkpoints; reference images run on the Ref2VA one. A new clip does not remember the
   last clip.
2. Put the subject, the action, the camera, and the object counts in the prompt. Hold the seed
   fixed when comparing two runs.
3. A published take uses `--steps 50 --layers 50 --reuse 1`. A 22-frame `--steps 4` run is a
   preview. Do not publish a preview.
4. After the file is written, reject it if any of these fail: the subject changes mid-clip, the
   object count is wrong, objects pass through each other or float, liquid moves the wrong way,
   wheels slip, a vehicle faces backwards. Do not ask the model to fix those with adjectives.
   Re-roll or stop.

Never combine `--token-reduction` with `--layers 40` and `--reuse 3`.

## The pin

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a
directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit
the clone. Do not use FastMetal.

Run the commands in `references/run.md`.

Do not pass `--show`. Do not raise frames or steps past what the assignment asks. The 22-frame
command in that file is the short documented run, not a claim that every job is 22 frames.

## Size

The limit is 50 MiB. Check `<out>` before reporting `<out>`. Do not rely on a downstream check.

```bash
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>
```

If the `<out>` check exits 0, `<out>` may stay.

If the `<out>` check exits 2, re-encode `<out>` once to `<out>.fit.mp4`, then check `<out>.fit.mp4`:

```bash
ffmpeg -y -i <out> -c:v libx264 -crf 28 -preset veryfast -c:a copy <out>.fit.mp4
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>.fit.mp4
```

- When the `<out>.fit.mp4` check exits 0, move `<out>.fit.mp4` onto `<out>`.
- When the `<out>.fit.mp4` check exits 2, or ffmpeg fails, delete `<out>` and delete `<out>.fit.mp4`.
  Stop. Report the failure. An over-limit file must not remain where a later step can pick that file up.

## Report

The mp4 path and its byte size. One line that the run used h3.c and a local MiniMax-H3 snapshot.
Do not add a chip, a memory size, or a host.

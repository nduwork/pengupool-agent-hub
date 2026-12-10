---
name: direct-video
description: Generates one mp4 with h3.c from a local MiniMax-H3 snapshot. Use when the assignment asks for a generated video file, not an HTML motion render. It checks the file is under 50 MiB before reporting it.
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

The same binary can take a first frame, a last frame, or ordered reference images. Reference images
need the Ref2VA checkpoint in the snapshot and cannot be combined with a frame anchor.

## The pin

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a
directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit
the clone. Do not use FastMetal.

Run the commands in `references/run.md`.

Do not pass `--show`. Do not raise frames or steps past what the assignment asks. The 22-frame
command in that file is the short documented run, not a claim that every job is 22 frames.

## Size

The limit is `50 * 1024 * 1024` bytes (52428800). Check the file you will hand back. Do not rely
on a downstream check.

```bash
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>
```

If that exits 0, the file may stay.

If it exits 2, re-encode once to a sibling temp, then replace the original only when the temp is
under the limit:

```bash
ffmpeg -y -i <out> -c:v libx264 -crf 28 -preset veryfast -c:a copy <out>.fit.mp4
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>.fit.mp4
```

- Temp under the limit: move it onto `<out>`.
- Temp still at or over the limit, or ffmpeg fails: delete `<out>` and delete `<out>.fit.mp4`.
  Stop. Report the failure. An over-limit file must not remain where a later step can pick it up.

## Report

The mp4 path and its byte size. One line that the run used h3.c and a local MiniMax-H3 snapshot.
Do not add a chip, a memory size, or a host.

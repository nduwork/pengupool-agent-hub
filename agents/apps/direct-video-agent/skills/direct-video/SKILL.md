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
2. Text-only or frame-anchored prompt: state the subject, the action, the camera, and the object
   counts.
3. Reference-image prompt: describe the scene and the action only. Do not describe appearance,
   wardrobe, ethnicity, age, or body. What the prompt states wins; the reference fills only what
   the prompt leaves empty. If a reference changes, its description in the prompt changes with it,
   or is absent.
4. Do not write counting words such as "hundreds of", "packed full", or "every space". Write
   explicit variety instead: mixed kinds, varied sizes, irregular spacing, real gaps. Negative
   list: no repeating pattern, tiling, cloned, duplicated, wallpaper, symmetrical, mirrored,
   evenly spaced, rows.
5. A published take uses `--steps 50 --layers 50 --reuse 1`. Hold the seed fixed when comparing two
   runs. A 22-frame `--steps 4` run is a preview. Do not publish a preview.
6. Steps do not add detail. The published step count protects composition and motion; it adds no
   facial or fine detail beyond what the frame can hold. For detail, change resolution or framing,
   not steps or seeds.
7. Prefer slow, steady camera wording. Fast camera wording tends to spend the frame on
   displacement and leave less texture. When a shot needs speed, prefer saying it once and giving
   the surroundings enough description to carry through.
8. Describe where a move ends at the same length as where it starts. A descent with eight lines of
   sky and one of ground arrives flat.
9. When a piece is longer than one run, prefer continuing from the last frame of a clean short
   clip. Only what is visible in that handoff frame tends to survive, so prefer a frame that
   carries the subject and the style.
10. A single run of 56 frames or more can diverge on some prompts. Chain 22 → 56 → the rest from
    clean last frames instead of one long run.
11. Never write `@Image1` or `@Audio1` tags. Never write an instruction that treats an image as both
    an anchor and a reference ("attach it as the first frame but say it is a reference only");
    anchors and references cannot mix. Never add steps to fix a face.
12. After the file is written, reject it if any of these fail: the subject changes mid-clip, the
    object count is wrong, objects pass through each other or float, liquid moves the wrong way,
    wheels slip, a vehicle faces backwards. Do not ask the model to fix those with adjectives.
    Re-roll or stop.

Never combine `--token-reduction` with `--layers 40` and `--reuse 3`.

## The pin

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a
directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit
the clone. Do not use FastMetal.

If the engine or the snapshot changes, its flags and checkpoint names change with it: read the
build's own `./h3 --help` before reusing a command. Width, height and frames come from the assignment;
the values in `references/run.md` are the documented example.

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

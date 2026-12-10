---
name: direct-video
description: Generates one mp4 from a text prompt with the pinned local model FastVideo/FastMetal-5B-QAD. Text-to-video only. Use when the assignment asks for a generated video file, not an HTML motion render. It checks the file is under 50 MiB before reporting it.
triggers:
  - generate a video
  - text to video
  - local video model
  - fastmetal
  - mp4 from a prompt
---

# Direct video

Generate one mp4 from a text prompt. This is not `motion-video-agent`. Do not write an HTML scene
and do not render frames in a browser.

Text-to-video only. Do not claim image-to-video. The lab post says image-to-video is a later step.
Do not pass an image.

## The pin

Use `FastVideo/FastMetal-5B-QAD` (Apache-2.0, MLX). Do not vendor the weights and do not commit a
checkpoint.

Do not use `Wan-AI/Wan2.1-T2V-14B`. That model is about 64.31 GiB on disk and about 230 seconds
per DiT step on an M4 Max.

The measured run for this pin is height 704, width 1280, 81 frames. The lab post measured that
shape at a 9.34 GiB peak and 151.42 seconds end-to-end on an Apple M4 Max with 36 GB of unified
memory. Say that. Do not write an M4 Pro seconds figure. No M4 Pro timing was published for this
run.

Do not raise height, width, or frame count past that measured run. The generator's own defaults
are a different shape. Pass 704, 1280, and 81 on the command line. The model card also lists 121
frames; that count was not the 9.34 GiB measurement, so do not use it.

Numbers and links are in `references/sources.md`.

## Install

Do this in a scratch directory the assignment names, outside any git tree. `<cache>` is that
directory. Do not use a home path.

```bash
git clone https://github.com/FastVideo/FastVideo.git
cd FastVideo
uv pip install -e '.[mlx]'
hf download FastVideo/FastMetal-5B-QAD --local-dir <cache>
```

## Generate

From the FastVideo clone, with `<out>` an mp4 path outside any git tree:

```bash
python examples/inference/basic/mlx_wan22_generate.py \
  --mlx-checkpoint <cache> \
  --text-encoder-root <cache> \
  --vae-root <cache>/vae \
  --height 704 --width 1280 --num-frames 81 \
  --output-path <out> \
  --prompt "<the assignment prompt>"
```

Do not add a flag that raises height, width, or the frame count.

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
ffmpeg -y -i <out> -c:v libx264 -crf 28 -preset veryfast -an <out>.fit.mp4
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>.fit.mp4
```

- Temp under the limit: move it onto `<out>`.
- Temp still at or over the limit, or ffmpeg fails: delete `<out>` and delete `<out>.fit.mp4`.
  Stop. Report the failure. An over-limit file must not remain where a later step can pick it up.

## Report

The mp4 path, its byte size, and the model id. One line that the run was text-to-video at
704×1280, 81 frames. One line that the 151.42 second figure is the M4 Max measurement, not a
timing from this machine unless you measured this machine and name it.

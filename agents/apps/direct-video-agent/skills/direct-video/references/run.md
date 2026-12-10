# Run

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit the clone. Do not use FastMetal.

Scratch directory, outside any git tree. Do not use a home path.

```bash
git clone https://github.com/antirez/h3.c.git
cd h3.c
make -j8
./h3 --info -d <model>
```

## Setup

- A quantized single-file package rendered at 256 square can swap the subject. That is a
  configuration defect, not a prompt problem: pass `--use-reference-rope`.
- Ordered reference images need the Ref2VA subtree present. FL2VA alone stops with an error.

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 4 --layers 50 --reuse 1 \
  -o <out>
```

Do not pass `--show`. Do not raise frames or steps past what the assignment asks. The 22-frame command is the short documented run, not a claim that every job is 22 frames.

That short run is a preview. A published take uses the reference schedule:

```bash
./h3 \
  -d <model> \
  -p "<subject, action, camera, object counts>" \
  --width 512 --height 512 \
  --frames 22 --steps 50 --layers 50 --reuse 1 \
  --seed <n> \
  -o <out>
```

Hold `--seed` fixed when comparing two runs.

One identity mechanism per run: a first frame, a first and last frame, or ordered reference images.
FL2VA and Ref2VA are separate checkpoints, a frame anchor cannot be mixed with reference images, and
a new clip does not remember the previous one.

A published identity run uses the same `--steps 50 --layers 50 --reuse 1` schedule. Do not publish the `--steps 4` preview.

Published, first frame:

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 50 --layers 50 --reuse 1 \
  --seed <n> \
  --first-frame <first> \
  -o <out>
```

Published, first and last frame. Do not pass a last frame without a first frame, and do not combine either anchor with a reference image.

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 50 --layers 50 --reuse 1 \
  --seed <n> \
  --first-frame <first> \
  --last-frame <last> \
  -o <out>
```

Published, ordered reference images. They run the Ref2VA path, so the snapshot must also contain the Ref2VA checkpoint. Without it h3 stops with an error instead of generating.

```bash
./h3 \
  -d <model> \
  -p "<scene and action only>" \
  --width 512 --height 512 \
  --frames 22 --steps 50 --layers 50 --reuse 1 \
  --seed <n> \
  --ref-image <image-1> \
  --ref-image <image-2> \
  -o <out>
```

Do not claim a cloud API. Never combine `--token-reduction` with `--layers 40` and `--reuse 3`.

Reject the take if the subject changes mid-clip, the object count is wrong, objects pass through each
other or float, liquid moves the wrong way, wheels slip, or a vehicle faces backwards. Do not try to
fix those with adjectives in the prompt. Re-roll or stop.

After `<out>` is written, the limit is 50 MiB. Check `<out>`. Do not rely on a downstream check.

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

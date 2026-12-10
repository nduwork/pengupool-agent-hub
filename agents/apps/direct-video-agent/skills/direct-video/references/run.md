# Run

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit the clone. Do not use FastMetal.

Scratch directory, outside any git tree. Do not use a home path.

```bash
git clone https://github.com/antirez/h3.c.git
cd h3.c
make -j8
./h3 --info -d <model>
```

## Known defects

- A quantized single-file package rendered at 256 square can swap the subject. That is a
  configuration defect, not a prompt problem: pass `--use-reference-rope`.
- Ordered reference images need the Ref2VA subtree present. FL2VA alone stops with an error.

## Preview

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

## Published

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

Identity-mechanism, anchor, take-rejection and size rules (50 MiB check and re-encode) are in
`SKILL.md`: apply them to every `<out>` written by the commands above.

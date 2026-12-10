# Run

Engine: https://github.com/antirez/h3.c (MIT). Weights: a MiniMax-H3 Hugging Face snapshot in a directory the assignment names, outside any git tree. Do not vendor the weights. Do not commit the clone. Do not use FastMetal.

Scratch directory, outside any git tree. Do not use a home path.

```bash
git clone https://github.com/antirez/h3.c.git
cd h3.c
make -j8
./h3 --info -d <model>
```

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 4 --layers 50 --reuse 1 \
  -o <out>
```

Do not pass `--show`. Do not raise frames or steps past what the assignment asks. The 22-frame command is the short documented run, not a claim that every job is 22 frames.

A first frame:

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 4 --layers 50 --reuse 1 \
  --first-frame <first> \
  -o <out>
```

A last frame:

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 4 --layers 50 --reuse 1 \
  --last-frame <last> \
  -o <out>
```

Both anchors may be passed together. Do not combine either anchor with a reference image.

Ordered reference images run the Ref2VA path, so the snapshot must also contain the Ref2VA
checkpoint. Without it h3 stops with an error instead of generating.

```bash
./h3 \
  -d <model> \
  -p "<the assignment prompt>" \
  --width 512 --height 512 \
  --frames 22 --steps 4 --layers 50 --reuse 1 \
  --ref-image <image-1> \
  --ref-image <image-2> \
  -o <out>
```

Do not claim a cloud API.

After the file is written, its size must be under 50 * 1024 * 1024 bytes. If it is not, re-encode once. If it is still over, delete it and stop. An over-limit file must not remain.

```bash
ffmpeg -y -i <out> -c:v libx264 -crf 28 -preset veryfast -c:a copy <out>.fit.mp4
```

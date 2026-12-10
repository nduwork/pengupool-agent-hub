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

The same binary can take a first frame, a last frame, or ordered reference images. Do not claim a cloud API.

After the file is written, its size must be under 50 * 1024 * 1024 bytes. If it is not, re-encode once. If it is still over, delete it and stop. An over-limit file must not remain.

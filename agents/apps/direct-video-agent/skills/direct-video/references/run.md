# Run

Pin: FastVideo/FastMetal-5B-QAD. Text-to-video only. Do not substitute another checkpoint. Do not pass an image.

Scratch directory, outside any git tree. Do not use a home path.

```bash
git clone https://github.com/FastVideo/FastVideo.git
cd FastVideo
uv pip install -e '.[mlx]'
hf download FastVideo/FastMetal-5B-QAD --local-dir <cache>
```

```bash
python examples/inference/basic/mlx_wan22_generate.py \
  --mlx-checkpoint <cache> \
  --text-encoder-root <cache> \
  --vae-root <cache>/vae \
  --height 704 --width 1280 --num-frames 81 \
  --output-path <out> \
  --prompt "<the assignment prompt>"
```

Do not raise height, width, or frame count past 704, 1280, and 81.

After the file is written, its size must be under 50 * 1024 * 1024 bytes. If it is not, re-encode once. If it is still over, delete it and stop. An over-limit file must not remain.

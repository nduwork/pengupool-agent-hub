# Install, generate, and size

Pin `FastVideo/FastMetal-5B-QAD`. Do not substitute another checkpoint. Text-to-video only.
Do not pass an image. Do not vendor the weights and do not commit a checkpoint.

Height 704, width 1280, 81 frames. Do not raise height, width, or frame count.

`<cache>` and `<out>` are paths the assignment names, outside any git tree. Do not use a home path.

## Install

```bash
git clone https://github.com/FastVideo/FastVideo.git
cd FastVideo
uv pip install -e '.[mlx]'
hf download FastVideo/FastMetal-5B-QAD --local-dir <cache>
```

## Generate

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

The limit is `50 * 1024 * 1024` bytes (52428800).

```bash
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>
```

Exit 0: the file may stay.

Exit 2: re-encode once, then replace the original only when the temp is under the limit.

```bash
ffmpeg -y -i <out> -c:v libx264 -crf 28 -preset veryfast -an <out>.fit.mp4
python3 -c 'import os,sys; n=os.path.getsize(sys.argv[1]); print(n); sys.exit(0 if n < 50*1024*1024 else 2)' <out>.fit.mp4
```

| Result | Do |
| --- | --- |
| Temp under the limit | Move it onto `<out>` |
| Temp still at or over the limit, or ffmpeg fails | Delete `<out>` and `<out>.fit.mp4`, then stop |

An over-limit file must not remain where a later step can pick it up.

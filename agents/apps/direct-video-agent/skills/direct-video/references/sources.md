# Sources

Opened 2026-12-10.

Model card, Apache-2.0, text-to-video: https://huggingface.co/FastVideo/FastMetal-5B-QAD

The card's resolution line says 704×1280 and 121 frames. The 9.34 GiB peak was not measured at
121 frames. Do not use 121.

Lab post: https://haoailab.com/blogs/fastmetal/

Measured on an Apple M4 Max with 36 GB of unified memory, normal three-step generation:
`FastMetal-5B-QAD`, 704×1280, 81 frames, 151.42 seconds end-to-end, 9.34 GiB MLX peak.
The post does not give an M4 Pro seconds figure. Do not invent one.

The same post: "Image-to-video is a major next step." This helper does not do that step.

The 5B command in that post is `examples/inference/basic/mlx_wan22_generate.py` with
`--height 704 --width 1280 --num-frames 81`. Clone `https://github.com/FastVideo/FastVideo.git`
and install the `mlx` extra. Do not commit the clone or the checkpoint.

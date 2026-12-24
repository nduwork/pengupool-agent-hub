---
name: export-3d
description: Renders approved shots to frames with parallel workers and exports one video under 50 MB. Use after check-3d passes and the stills are approved.
triggers:
  - render the animation
  - export the video
  - video under 50 MB
---

# Render and export

1. **Split.** Divide the frame range into consecutive blocks, one per worker, with no gap and no
   overlap. Time one frame alone and then with two workers; add workers only while total time
   falls and memory holds. Each worker is its own process and writes PNG frames named by absolute
   frame number into one scratch folder.
2. **Render** each block with the frame-range command in `build-3d`'s `references/stack.md`.
   Re-run only a block that failed.
3. **Export** with this helper's script. It needs `ffmpeg` and `ffprobe`:

```bash
python3 <skill folder>/scripts/export.py --frames <scratch>/frames/%05d.png --start <first> --end <last> \
  --fps <fps> --audio <voice or mix> --out <project>/final.mp4
```

Leave out `--audio` for a silent video. The script stops on a missing or empty frame, on audio
longer than the picture, and when `--out` already exists. It encodes in a temp folder, re-encodes
at a lower bitrate when the file is too big, and writes `--out` only when it is under 50 MB.

4. **Never** encode a deliverable another way or copy one out of the temp folder.
5. If the script reports a low bitrate, look at the video at full size. If it looks poor, propose a
   shorter cut or a smaller frame size.
6. Look at the first, middle and last frame, both sides of every block boundary, and the sync of
   the first and last spoken word.

## Verdict

- **PASS**: the script exited 0 and the look found nothing. Send the video to `check-3d`, then
  deliver its path, byte size and check report.
- **FAIL**: name the frame, block or script message, fix that part and export again.

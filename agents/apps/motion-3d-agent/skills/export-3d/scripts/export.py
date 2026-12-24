#!/usr/bin/env python3
"""Encode numbered PNG frames, and optional audio, to one H.264 mp4 under 50 MB, or write nothing.

Usage: export.py --frames DIR/%05d.png --start 1 --end 240 --fps 24 [--audio mix.wav] --out final.mp4
       export.py --selftest
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

LIMIT = 50_000_000  # bytes; a finished video is strictly smaller
AUDIO_BPS = 192_000
LOW_BITS_PER_PIXEL = 0.03  # below this the picture may look poor: a warning only


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"export: {cmd[0]} failed:\n{r.stderr[-2000:]}")
    return r.stdout.strip()


def probe(path, entries, stream):
    return run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", entries,
                "-of", "csv=p=0", path])


def export(frames, start, end, fps, out, audio=None, limit=LIMIT):
    """Returns the finished file's size in bytes."""
    if end < start or fps <= 0:
        sys.exit("export: need --end >= --start and --fps > 0")
    if os.path.exists(out):
        sys.exit(f"export: {out} exists; choose a new name")
    bad = [i for i in range(start, end + 1) if not (os.path.isfile(frames % i) and os.path.getsize(frames % i))]
    if bad:
        sys.exit(f"export: {len(bad)} missing or empty frame(s), first {bad[0]}")
    seconds = (end - start + 1) / fps
    src = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps),
           "-start_number", str(start), "-i", frames]
    sound = ["-an"]
    if audio:
        length = float(probe(audio, "format=duration", "a:0"))
        if length > seconds + 1 / fps:
            sys.exit(f"export: audio is {length:.2f} s, picture is {seconds:.2f} s")
        src += ["-i", audio]
        sound = ["-map", "0:v", "-map", "1:a:0", "-af", "apad", "-c:a", "aac", "-b:a", str(AUDIO_BPS)]
    video = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-frames:v", str(end - start + 1), "-t", str(seconds)]
    with tempfile.TemporaryDirectory() as tmp:
        made = os.path.join(tmp, "out.mp4")
        tail = ["-movflags", "+faststart", made]
        run(src + sound + video + ["-crf", "16"] + tail)
        for share in (0.95, 0.85):  # too big: two passes at the bitrate that fits, then once lower
            if os.path.getsize(made) < limit:
                break
            rate = int(limit * 8 * share / seconds) - (AUDIO_BPS if audio else 0)
            if rate <= 0:
                sys.exit(f"export: {seconds:.0f} s cannot fit under {limit} bytes; shorten it")
            two = ["-b:v", str(rate), "-passlogfile", os.path.join(tmp, "pass")]
            run(src + ["-an"] + video + two + ["-pass", "1", "-f", "null", os.devnull])
            run(src + sound + video + two + ["-pass", "2"] + tail)
            w, h = map(int, probe(made, "stream=width,height", "v:0").split(",")[:2])
            if rate / (w * h * fps) < LOW_BITS_PER_PIXEL:
                print(f"WARN low bitrate ({rate // 1000} kb/s for {w}x{h}): look at it at full size")
        size = os.path.getsize(made)
        if size >= limit:
            sys.exit(f"export: still {size} bytes after re-encoding, limit {limit}; nothing written")
        part = out + ".part"  # the copy may cross disks; the rename is atomic
        shutil.copyfile(made, part)
        os.replace(part, out)
    return size


def selftest():
    def refused(*a, **k):
        try:
            export(*a, **k)
        except SystemExit as e:
            return str(e)
        raise AssertionError("not refused")

    with tempfile.TemporaryDirectory() as d:
        frames, wav, out = f"{d}/%05d.png", f"{d}/a.wav", f"{d}/out.mp4"
        make = ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i"]
        run(make + ["nullsrc=s=320x240:r=24,geq=random(1)*255:128:128", "-frames:v", "48", "-start_number", "10", frames])
        run(make + ["sine=d=1", wav])
        full = export(frames, 10, 57, 24, f"{d}/full.mp4", wav)
        assert probe(f"{d}/full.mp4", "stream=nb_frames", "v:0").strip(",") == "48"
        assert probe(f"{d}/full.mp4", "stream=codec_name", "a:0").strip(",") == "aac"
        limit = full // 3  # forces the re-encode
        assert export(frames, 10, 57, 24, out, wav, limit) == os.path.getsize(out) < limit
        assert "exists" in refused(frames, 10, 57, 24, out)
        assert "nothing written" in refused(frames, 10, 57, 24, f"{d}/no.mp4", limit=2000)
        assert "cannot fit" in refused(frames, 10, 57, 24, f"{d}/no.mp4", wav, limit=2000)
        assert "audio is" in refused(frames, 10, 20, 24, f"{d}/no.mp4", wav)
        os.remove(frames % 30)
        assert "first 30" in refused(frames, 10, 57, 24, f"{d}/no.mp4")
        assert not os.path.exists(f"{d}/no.mp4") and not [f for f in os.listdir(d) if f.endswith(".part")]
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--frames", required=True, help="numbered pattern, e.g. frames/%%05d.png")
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--end", type=int, required=True)
    p.add_argument("--fps", type=float, required=True)
    p.add_argument("--audio")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    print(f"{a.out}: {export(a.frames, a.start, a.end, a.fps, a.out, a.audio)} bytes")

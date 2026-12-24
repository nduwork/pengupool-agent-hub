#!/usr/bin/env python3
"""Check rendered frames: missing, broken, blank, frozen, flickering. Needs ffmpeg.

Usage: frames.py <folder> --start N --end N [--size 1280x720] [--still a-b ...]
       frames.py --selftest
Frames are %05d.png. --still names ranges where nothing should move.
Exit 0: no exact rule broke (a WARN may be printed). 1: one broke. 2: bad input.
"""
import argparse
import os
import struct
import subprocess
import sys
import tempfile
import zlib

import advice

W, H = 64, 36


def header(path):
    """(width, height) of a whole PNG, or a reason it is not one."""
    with open(path, "rb") as f:
        data = f.read(24)
        f.seek(max(0, os.path.getsize(path) - 12))
        end = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or end != b"\x00\x00\x00\x00IEND\xaeB`\x82":
        return "not a whole PNG: the render was cut off"
    return struct.unpack(">II", data[16:24])


def judge(folder, start, end, size=None, still=()):
    out, path = [], lambda f: os.path.join(folder, f"{f:05d}.png")
    first = None
    for f in range(start, end + 1):
        if not os.path.exists(path(f)):
            out.append(("FAIL", "22 files", f, "missing"))
            continue
        got = header(path(f))
        if isinstance(got, str):
            out.append(("FAIL", "22 files", f, got))
            continue
        first = first or got
        want = size or first
        if got != want:
            out.append(("FAIL", "22 files", f, f"{got[0]}x{got[1]}, not {want[0]}x{want[1]}"))
    if out:
        return out  # decoding would stop or shift at the gap
    src = ["ffmpeg", "-v", "error", "-start_number", str(start), "-i", os.path.join(folder, "%05d.png"), "-frames:v", str(end - start + 1)]
    small = subprocess.Popen(src + ["-vf", f"scale={W}:{H}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    exact = subprocess.Popen(src + ["-f", "framemd5", "-"], stdout=subprocess.PIPE, text=True)  # pixels, not files: PNGs hold a time
    raw, sums = small.communicate()[0], exact.communicate()[0]
    sums = [line.split(",")[-1].strip() for line in sums.splitlines() if line and line[0] != "#"]
    n, step = end - start + 1, W * H * 3
    if small.returncode or exact.returncode or len(raw) != n * step or len(sums) != n:
        raise ValueError("ffmpeg could not decode every frame")
    pics = [raw[i * step:(i + 1) * step] for i in range(n)]
    light = [sum(p) / step for p in pics]
    change = [sum(abs(x - y) for x, y in zip(a[::3], b[::3])) / (step / 3) for a, b in zip(pics, pics[1:])]
    for i, p in enumerate(pics):
        f = start + i
        if max(max(p[k::3]) - min(p[k::3]) for k in range(3)) < 6:
            out.append(("FAIL", "23 blank", f, f"one even colour, level {light[i]:.0f}"))
            continue
        pink = sum(1 for k in range(0, step, 3) if p[k] > 200 and p[k + 1] < 60 and p[k + 2] > 200) / (W * H)
        if pink > 0.01:
            out.append(("WARN", "24 look", f, f"{pink:.0%} magenta: a missing image or shader"))
        for share, word in ((sum(v > 252 for v in p) / step, "burnt out"), (sum(v < 4 for v in p) / step, "black")):
            if share > 0.35:
                out.append(("WARN", "24 look", f, f"{share:.0%} {word}"))
        held = any(a <= f <= b for a, b in still)
        if i and sums[i] == sums[i - 1] and not held:
            out.append(("WARN", "25 motion", f, "same pixels as the frame before"))
        if 0 < i < n - 1:
            mid = (light[i - 1] + light[i + 1]) / 2
            if abs(light[i] - mid) > 2.5 and abs(light[i - 1] - light[i + 1]) < abs(light[i] - mid) / 2:
                out.append(("WARN", "26 flicker", f, f"brightness jumps by {light[i] - mid:+.1f} for one frame"))
            elif min(change[i - 1], change[i]) > 1.5 + 4 * max([change[j] for j in (i - 3, i - 2, i + 1, i + 2) if 0 <= j < len(change)], default=0):
                out.append(("WARN", "26 flicker", f, "something appears for one frame"))
    return out


def report(found):
    groups = {}
    for level, rule, f, what in found:
        groups.setdefault((level, rule), []).append((f, what))
    return [line for (level, rule), hits in sorted(groups.items())
            for line in (f"{level} {rule}: frame {hits[0][0]} ({len(hits)} frame(s)): {hits[0][1]}", *advice.lines(rule, None, *hits[0], level=level))]


# --- selftest ---
def png(path, pixel, w=160, h=90):
    rows = b"".join(b"\x00" + b"".join(bytes(pixel(x, y)) for x in range(w)) for y in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 1)) + chunk(b"IEND", b""))


def selftest():
    def ball(f, gain=1.0, spot=False):
        def pixel(x, y):
            if (x - 20 - 4 * f) ** 2 + (y - 45) ** 2 < 200:
                return (220, 60, 50)
            if spot and x > 110:
                return (20, 20, 160)
            return tuple(int(v * gain) for v in (140, 200, 230 - y))
        return pixel
    cases = {"clean": None, "missing": "22 files", "cut off": "22 files", "wrong size": "22 files", "blank": "23 blank",
             "magenta": "24 look", "frozen": "25 motion", "bright frame": "26 flicker", "one-frame object": "26 flicker"}
    for name, rule in cases.items():
        with tempfile.TemporaryDirectory() as d:
            for f in range(1, 13):
                p = os.path.join(d, f"{f:05d}.png")
                png(p, ball(f))
                if f == 6 and name != "clean":
                    if name == "missing":
                        os.remove(p)
                    elif name == "cut off":
                        with open(p, "r+b") as h:
                            h.truncate(os.path.getsize(p) - 20)
                    elif name == "wrong size":
                        png(p, ball(f), 80, 45)
                    else:
                        png(p, {"blank": lambda x, y: (0, 0, 0), "magenta": lambda x, y: (255, 0, 255) if x < 30 else ball(6)(x, y),
                                "frozen": ball(5), "bright frame": ball(6, 1.1), "one-frame object": ball(6, spot=True)}[name])
            hit = {r for _, r, *_ in judge(d, 1, 12)}
            assert (rule in hit) if rule else not hit, f"{name}: wanted {rule}, got {hit}"
            print(f"ok  {rule or 'clean frames pass'}" + (f": caught {name!r}" if rule else ""))
    print(f"frames selftest: clean frames pass, {len(cases) - 1} planted faults caught")
    return 0


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--size")
    ap.add_argument("--still", nargs="*", default=[])
    a = ap.parse_args()
    try:
        found = judge(a.folder, a.start, a.end, tuple(map(int, a.size.split("x"))) if a.size else None,
                      [tuple(map(int, s.split("-"))) for s in a.still])
    except (ValueError, OSError) as e:
        print(f"BAD INPUT: {e}")
        return 2
    print("\n".join(report(found)) or "PASS: frames are whole and steady")
    return 1 if any(x[0] == "FAIL" for x in found) else 0


if __name__ == "__main__":
    sys.exit(main())

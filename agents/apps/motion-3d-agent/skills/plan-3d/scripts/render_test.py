#!/usr/bin/env python3
"""The look real in Blender: all five materials and a map, built and rendered with the commands of the runner. Needs Blender and ffmpeg; takes less than a minute.

Usage: render_test.py"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import types
import zlib

sys.dont_write_bytecode = True
import movie  # noqa: E402

LAYERS = [("Paste", ("paste", "#808080")), ("Metal", ("metal", "#C9CDD3", 0.2)), ("Molten", "molten"), ("Rock", ("rock", "#8A5A44")), ("Gel", ("gel", "#1030FF", 1.0))]
SCENE = f'''import templates as T

STEPS = [("", None), ("", "Gel")]
PARTS = {[(p, c, "map.png") if p == "Paste" else (p, c) for p, c in LAYERS]!r}


def build(mute=False):
    return T.layers(__file__, "Ball", PARTS, STEPS, place="studio", mute=mute)
'''


def main():
    size, line = (320, 180), 48
    with tempfile.TemporaryDirectory() as d:
        w, h = 64, 32  # a green map, twice as wide as high
        chunk = lambda kind, b: struct.pack(">I", len(b)) + kind + b + struct.pack(">I", zlib.crc32(kind + b))  # noqa: E731
        with open(os.path.join(d, "map.png"), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress((b"\0" + b"\x10\xc0\x20" * w) * h)) + chunk(b"IEND", b""))
        row = {"claim": "test", "source": "https://example.org/", "title": "test", "quote": "a short passage that only this test needs", "shown": "true", "measure": "radius", "unit": "%"}
        facts = [{**row, "part": p, "number": n, "words": p} for (p, _), n in zip(LAYERS, (100, 85, 70, 55, 10))]
        voice = {"fps": 24, "frames": 2 * line, "size": size, "cues": {}, "mouth": [0.0] * 2 * line, "lines": [[1, line, ""], [line + 1, 2 * line, ""]]}
        for name, text in (("scene.py", SCENE), ("facts.json", json.dumps(facts)), ("voice.json", json.dumps(voice))):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        m, blend, log = types.SimpleNamespace(scratch=d), os.path.join(d, "scene.blend"), os.path.join(d, "log")
        picks = (line // 2, 2 * line - 4)
        for cmd in (movie.script(m, os.path.join(movie.BUILD, "to_blender.py"), os.path.join(d, "scene.py"), "--out", blend), movie.pictures_of(m, blend, d, "-f", ",".join(map(str, picks)))):
            code, out = movie.run(cmd, log)
            assert code == 0, out[-3000:]

        def share(frame, test):
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(d, f"{frame:05d}.png"), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
            assert len(raw) == 3 * size[0] * size[1], f"picture {frame} is not whole"
            return sum(bool(test(*raw[i:i + 3])) for i in range(0, len(raw), 3)) / (size[0] * size[1])
        green, blue = share(picks[0], lambda r, g, b: g > 1.5 * max(r, b) and g > 40), share(picks[1], lambda r, g, b: b > 1.5 * max(r, g) and b > 90)
        assert max(share(f, lambda r, g, b: min(r, b) > 200 and g < 60) for f in picks) == 0, "magenta: a picture was not found"
        assert green > 0.02, f"the map does not show on the outside: {green:.3f} of the picture"
        assert blue > 0.04, f"the rock round a small core hides it in its own view: {blue:.3f} of the picture"
        print(f"render test passed: the map fills {green:.0%} of the first picture, the core {blue:.0%} of the second")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""A free placeholder voice from macOS `say`, with the time of every word that needs a label.

Usage: voice_draft.py lines.json <project folder> [--voice <name>] [--rate 165] [--fps 24]
       voice_draft.py --selftest
lines.json: [{"say": "The *crust* is the thin skin we live on.", "after": 0.5}, ...]
*Starred* words become cues. Writes voice.wav (never publish it: the licence of the system voices does
not cover that) and voice.json: {"fps", "frames", "lines": [[first frame, last frame, text]], "cues":
{"crust": frame}, "mouth": [0..1 per frame]}, all that scene.py needs.
Run it outside the Blender sandbox: it starts `say`. For the real voice write the same voice.json with
`write` below, from the finished file and its own word times.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

from motion import mouth

RATE, LEAD, TAIL = 22050, 0.5, 1.0  # samples a second; seconds of quiet at both ends
MARK = b"DRFT"  # the name of an empty part at the end of every draft file
DRAWN = 0.08  # a phrase said alone draws out its last word by about this much


def spoken(text, voice, rate, folder):
    """The samples of one line, without the quiet around it."""
    path = os.path.join(folder, "line.wav")
    subprocess.run(["say", *(["-v", voice] if voice else []), "-r", str(rate), "-o", path, "--file-format=WAVE", f"--data-format=LEI16@{RATE}", "--", text], check=True)
    with wave.open(path) as w:
        return trim(np.frombuffer(w.readframes(w.getnframes()), "<i2"))


def trim(s):
    loud = np.flatnonzero(np.abs(s.astype(int)) > 250)
    if not len(loud):
        raise ValueError("voice_draft: a line came out silent; is that voice installed?")
    return s[loud[0]:loud[-1] + 1]


def assemble(lines, speak):
    """-> (samples, [(start, end, text)], {word: start}), times in seconds. speak(text) gives samples."""
    out, spans, cues, t = [np.zeros(int(LEAD * RATE), "<i2")], [], {}, LEAD
    for line in lines:
        plain = line["say"].replace("*", "")
        s = speak(plain)
        for m in re.finditer(r"\*([^*]+)\*", line["say"]):
            before = line["say"][:m.start()].replace("*", "").strip()
            word = m.group(1)
            if word in cues:
                raise ValueError(f"voice_draft: {word!r} is starred twice")
            # the words before it, said alone, last about as long as they do in the sentence
            cues[word] = t + (max(0, min(len(speak(before)), len(s)) / RATE - DRAWN) if before else 0)
        gap = np.zeros(int(line.get("after", 0.45) * RATE), "<i2")
        spans.append((t, t + len(s) / RATE, plain))
        out += [s, gap]
        t += (len(s) + len(gap)) / RATE
    return np.concatenate(out + [np.zeros(int(TAIL * RATE), "<i2")]), spans, cues


def write(wav, spans, cues, fps, path):
    """voice.json for a finished 16-bit wav, with times in seconds. Frame 1 is time 0."""
    with wave.open(wav) as w:
        count = int(np.ceil(w.getnframes() / w.getframerate() * fps))
    at = lambda t: int(round(t * fps)) + 1  # noqa: E731
    data = {"fps": fps, "frames": count, "lines": [[at(a), at(b), text] for a, b, text in spans],
            "cues": {k: at(t) for k, t in cues.items()}, "mouth": [round(float(x), 3) for x in mouth(wav, fps, count)]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
        f.write("\n")
    return data


def save(samples, path):
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(samples.tobytes())
    with open(path, "r+b") as f:  # a mark that says what this file is, whatever it is renamed to
        f.seek(0, 2)
        f.write(MARK + b"\0\0\0\0")
        size = f.tell() - 8
        f.seek(4)
        f.write(size.to_bytes(4, "little"))


def is_draft(path):
    with open(path, "rb") as f:
        f.seek(max(0, os.path.getsize(path) - 8))
        return f.read(4) == MARK


def selftest():
    def tone(text):  # a tenth of a second for each word
        n = int(0.1 * RATE) * len(text.split())
        return (8000 * np.sin(np.arange(n) * 0.2)).astype("<i2")
    samples, spans, cues = assemble([{"say": "one *two* three", "after": 0.3}, {"say": "*four* five"}], tone)
    assert abs(cues["two"] - (LEAD + 0.1 - DRAWN)) < 0.01 and abs(cues["four"] - (LEAD + 0.6)) < 0.01, cues
    with tempfile.TemporaryDirectory() as d:
        save(samples, os.path.join(d, "v.wav"))
        assert is_draft(os.path.join(d, "v.wav"))
        v = write(os.path.join(d, "v.wav"), spans, cues, 24, os.path.join(d, "v.json"))
    m = v["mouth"]
    assert len(m) == v["frames"] and max(m[:10]) == 0 and max(m[13:18]) > 0.5 and m[-1] == 0, m
    assert v["cues"] == {"two": round((0.6 - DRAWN) * 24) + 1, "four": round(1.1 * 24) + 1}
    try:
        assemble([{"say": "*a* b"}, {"say": "*a*"}], tone)
        raise AssertionError("a word starred twice was let through")
    except ValueError:
        print("voice_draft selftest: cues, mouth and length are right; a double cue is refused")
    return 0


def main():
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("lines")
    ap.add_argument("folder")
    ap.add_argument("--voice")
    ap.add_argument("--rate", type=int, default=165)
    ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()
    with open(a.lines, encoding="utf-8") as f:
        lines = json.load(f)
    with tempfile.TemporaryDirectory() as d:
        samples, spans, cues = assemble(lines, lambda text: spoken(text, a.voice, a.rate, d))
    wav = os.path.join(a.folder, "voice.wav")
    save(samples, wav)
    v = write(wav, spans, cues, a.fps, os.path.join(a.folder, "voice.json"))
    print(f"voice_draft: {v['frames']} frames, cues {v['cues']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

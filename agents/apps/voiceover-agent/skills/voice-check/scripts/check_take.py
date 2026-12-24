#!/usr/bin/env python3
"""Find breaking sound and wrong words in voice takes, and print the time of each hit.

  check_take.py --script passage.txt --whisper-model small.en --confirm-model medium.en take.wav ... [--json out.json]
  check_take.py --no-words take.wav ...     (no Whisper: sound checks only; the verdict is then never PASS)
  check_take.py --selftest                  (plants each fault; needs no engine and no Whisper)
  check_take.py --selftest take.wav ...     (plants them in your own takes; give three or more of one text and voice)
Verdict: FAIL for faults that are certain, LISTEN for measures that can be wrong either way, else PASS.
Give three or more takes of the same text by the same voice in one call: each is then also compared with the others.
--max-gap <seconds>: a longer silence inside a take is a FAIL. --hard-words "<name>, <term>": Whisper often misspells
these, so a wrong word there is LISTEN. The word check is for English only. Whisper must already be installed with that model file; nothing is downloaded.
Exit: 0 all PASS, 1 any FAIL, 2 bad input or setup, 3 no FAIL but some LISTEN.
"""
import argparse, functools, hashlib, importlib.util, io, json, math, os, re, shutil, struct, subprocess, sys, tempfile, unicodedata

try:
    import numpy as np
except ImportError:
    np = None

FAIL = {"clipping", "dropout", "cut-start", "cut-end", "silent", "long-gap", "missing-word", "extra-word", "wrong-word"}
UNITS = {"km": "kilometers", "cm": "centimeters", "mm": "millimeters", "kg": "kilograms", "mph": "miles per hour"}
FILLERS = {"uhm", "hmmm"}  # what normal() makes of "um", "uh", "hmm" and the like; Whisper often leaves them out
# what Whisper's normaliser deletes without a word, put into words first: else a take without it would pass
SPOKEN = [(r"\s*(?:km\s?/\s?h|\bkph)\b", " kilometers per hour"), (r"\s*\bm\s?/\s?s\b", " meters per second"), (r"[()\[\]<>]", " "),
          (r"\s*°\s*C\b", " degrees Celsius"), (r"\s*°\s*F\b", " degrees Fahrenheit"), ("°", " degrees "), (r"(?i)(?<=\d)[\s-]*mm\b", " millimeters"),
          (r"(?<!\w)[-\u2212\u2013](?=\d)", "minus "), (r"#(?=\d)", "number "), ("&", " and "), (r"\+", " plus "), ("=", " equals "), ("@", " at "),
          ("\u00d7", " times "), ("\u00f7", " divided by "), (r"(?i)\b(?:um|uh)\b", "uhm"), (r"(?i)\b(?:hmm|mm|mhm|mmm)\b", "hmmm")]
_plain = None
HOP = 0.005  # seconds between measuring frames, before rounding to whole samples; for a time use grid()


def grid(sr):
    """Samples from one measuring frame to the next, and the seconds that really are: at 44100 Hz not exactly HOP."""
    hop = int(HOP * sr)
    return hop, hop / sr


def stop(why):
    print(why, file=sys.stderr)
    end = SystemExit(2)
    end.why = why  # for the report of voice_run.py
    raise end


def use_whisper_python():
    """Whisper lives in the interpreter that the `whisper` command names; if this one lacks it, start again there."""
    if np is not None and (importlib.util.find_spec("whisper") or "--no-words" in sys.argv):
        return
    exe = shutil.which("whisper")
    if exe and not os.environ.get("CHECK_TAKE_CHILD"):
        with open(exe, "rb") as f:
            py = (f.readline(4096).decode(errors="replace").strip()[2:].split() or [""])[0]
        if not re.fullmatch(r"python[\d.]*", os.path.basename(py)) or not os.path.exists(py):  # a shell would run this file as its own script
            stop(f"{exe} does not name the Python that Whisper is installed in. Start this script with that Python")
        os.environ["CHECK_TAKE_CHILD"] = "1"
        os.execv(py, [py, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
    if np is None:
        stop("needs numpy; this script installs nothing")


def read_wav(path):
    """One channel as floats, from 16, 24 or 32-bit WAV. Ignores size fields, which a streamed WAV leaves unset."""
    with open(path, "rb") as f:
        b = f.read()
    at, fmt, data = 12, -1, -1
    while at + 8 <= len(b) and data < 0:  # from part to part: a title or comment may hold the letters "data" too
        fmt, data = at if b[at:at + 4] == b"fmt " else fmt, at if b[at:at + 4] == b"data" else -1
        size = int.from_bytes(b[at + 4:at + 8], "little")
        at += 8 + size + size % 2
    if b[:4] != b"RIFF" or fmt < 0 or data < 0:
        raise ValueError(f"{path}: not a WAV file")
    ch, sr = int.from_bytes(b[fmt + 10:fmt + 12], "little"), int.from_bytes(b[fmt + 12:fmt + 16], "little")
    bits, code = int.from_bytes(b[fmt + 22:fmt + 24], "little"), int.from_bytes(b[fmt + 8:fmt + 10], "little")
    code = int.from_bytes(b[fmt + 32:fmt + 34], "little") if code == 0xFFFE else code  # the long header form
    if (code, bits) not in ((1, 16), (1, 24), (1, 32), (3, 32)) or not ch or sr < 16000:
        raise ValueError(f"{path}: needs a 16, 24 or 32-bit WAV of 16 kHz or more, got format {code}, {bits} bits, {ch} channels, {sr} Hz")
    size = int.from_bytes(b[data + 4:data + 8], "little")
    body = b[data + 8:data + 8 + size] if 0 < size <= len(b) - data - 8 else b[data + 8:]
    wide = bits // 8
    body = body[:len(body) // (wide * ch) * wide * ch]
    if bits == 24:  # put each sample in the top three bytes of four
        four = np.zeros((len(body) // 3, 4), np.uint8)
        four[:, 1:] = np.frombuffer(body, np.uint8).reshape(-1, 3)
        x = four.view("<i4")[:, 0] / 2.0 ** 31
    else:
        x = np.frombuffer(body, "<f4").astype(float) if code == 3 else np.frombuffer(body, f"<i{wide}") / 2.0 ** (bits - 1)
    x = x.reshape(-1, ch)
    if len(x) < 0.2 * sr:
        raise ValueError(f"{path}: holds less than 0.2 s of sound")
    return x[:, np.abs(x).max(0).argmax()].copy(), sr  # the louder channel; an average could hide a fault


def frames(x, n, hop):
    count = max(0, (len(x) - n) // hop + 1)
    return np.lib.stride_tricks.as_strided(x, (count, n), (x.strides[0] * hop, x.strides[0])) if count else np.zeros((0, n))


def db(v):
    return 20 * np.log10(np.maximum(v, 1e-6))


def runs(mask, least):
    edge = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return [(a, b) for a, b in zip(edge[::2], edge[1::2]) if b - a >= least]


def pitch(x, sr):
    """Pitch in Hz every HOP, 0 where unvoiced; and how periodic each frame is."""
    n, hop, size = int(0.04 * sr), grid(sr)[0], 1 << int(np.ceil(np.log2(0.08 * sr)))
    f = np.array(frames(x, n, hop), dtype=np.float32)
    level = np.sqrt((f ** 2).mean(1)) if len(f) else np.zeros(0)
    w = np.hanning(n).astype(np.float32)
    ac = np.fft.irfft(np.abs(np.fft.rfft((f - f.mean(1, keepdims=True)) * w, size)) ** 2)
    aw = np.fft.irfft(np.abs(np.fft.rfft(w, size)) ** 2)
    ac = ac / np.maximum(ac[:, :1], 1e-9) / np.maximum(aw / aw[0], 1e-3)
    lo, hi = int(sr / 450), int(sr / 65)
    k = ac[:, lo:hi] - 0.04 * np.log2(np.arange(lo, hi) / lo)
    j = k.argmax(1) + lo
    strength = ac[np.arange(len(j)), j]
    return np.where((strength > 0.6) & (level > 0.01), sr / j, 0.0), strength, level


def sound_hits(x, sr):
    """-> [(kind, start, end, detail)] from the waveform alone, times in seconds."""
    hits, (hop, tick) = [], grid(sr)
    if not len(x) or np.abs(x).max() < 0.003:
        return [("silent", 0.0, len(x) / sr, "no speech in the file")]
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    loud = np.percentile(e, 95)
    rel = db(e / loud)
    add = lambda kind, a, b, why: hits.append((kind, round(float(a), 3), round(float(b), 3), why))  # noqa: E731

    for a, b in runs(np.abs(x) >= 0.999, 3):
        add("clipping", a / sr, b / sr, f"{b - a} samples at full scale")
    if rel[0] > -20:
        add("cut-start", 0, tick, f"starts at {rel[0]:.0f} dB against speech level")
    if db(np.sqrt((x[-hop:] ** 2).mean()) / loud) > -20:
        add("cut-end", len(x) / sr - tick, len(x) / sr, "ends inside loud sound")

    # a hole: near-digital silence for 4 ms or more with speech right up to both sides. For a long one the
    # last and first 20 ms must be loud as a whole, because a real pause fades
    level_of = lambda y: np.sqrt((y ** 2).mean())  # noqa: E731
    near8, near20 = int(0.008 * sr), int(0.02 * sr)
    for a, b in runs(np.abs(x) < 0.0004, int(0.004 * sr)):
        if a < near20 or b + near20 > len(x):
            continue
        sharp = min(np.abs(x[a - near8:a]).max(), np.abs(x[b:b + near8]).max()) > 0.35 * loud
        if sharp and (b - a < 0.08 * sr or min(level_of(x[a - near20:a]), level_of(x[b:b + near20])) > 0.4 * loud):
            add("dropout", a / sr, b / sr, f"{(b - a) / sr * 1000:.0f} ms hole inside speech")

    # damage to the whole file: tops cut flat, too few steps, noise under the pauses, an echo a few milliseconds long
    top = np.abs(x).max()
    flat = runs(np.abs(x) >= top - 1.5 / 32768, 4)
    if len(flat) >= 20 and top < 0.999:
        add("flat-tops", flat[0][0] / sr, flat[-1][1] / sr, f"{len(flat)} peaks cut flat below full scale")
    step = np.diff(np.unique(np.round(x * 32768)))
    if len(step) > 9 and np.median(step) >= 16:
        add("coarse-steps", 0, len(x) / sr, f"about {16 - math.log2(np.median(step)):.0f} bits of detail")
    if len(rel) > 100 and np.percentile(rel, 3) > -45:
        add("noise-floor", 0, len(x) / sr, f"hum, hiss or room only {-np.percentile(rel, 3):.0f} dB under the speech")
    ring, late = echo(x, sr)
    if ring > 30:
        add("echo", 0, len(x) / sr, f"the sound returns after {late * 1000:.0f} ms, which is metallic")

    # a click: one bend in the waveform far sharper than all bends around it
    d2 = np.abs(np.diff(x, 2))
    pad, near = int(0.012 * sr), int(0.0006 * sr)
    for i in np.flatnonzero(d2 > max(0.02, 0.5 * loud)):
        a, b = max(0, i - pad), min(len(d2), i + pad)
        if d2[i] == d2[a:b].max():
            around = np.r_[d2[a:max(a, i - near)], d2[min(b, i + near):b]]
            before = x[max(0, i - int(0.02 * sr)):max(1, i - near)]
            if np.sqrt((before ** 2).mean()) < 0.1 * loud:
                continue  # quiet, then a sharp start: the release of a "p", "b", "t" or "k"
            if len(around) and d2[i] > 5 * np.percentile(around, 99):
                add("click", i / sr, (i + 1) / sr, f"{d2[i] / np.percentile(around, 99):.0f} times sharper than around it")

    # a noise burst: loud and equally strong from 100 Hz to 8 kHz; "s" and "f" have no low part
    n = int(0.02 * sr)
    spec = np.abs(np.fft.rfft(frames(x, n, hop) * np.hanning(n), axis=1)) ** 2 + 1e-12
    fr = np.fft.rfftfreq(n, 1 / sr)
    bands = [(100, 600), (600, 1500), (1500, 3000), (3000, 5000), (5000, min(8000, sr / 2))]
    density = np.stack([10 * np.log10(spec[:, (fr >= a) & (fr < b)].mean(1)) for a, b in bands], 1)
    level = db(np.sqrt((frames(x, n, hop) ** 2).mean(1)) / loud)
    f0, strength, _ = pitch(x, sr)
    k = min(len(f0), len(density))
    white = (np.ptp(density[:k], axis=1) < 8) & (level[:k] > -22) & (strength[:k] < 0.5)
    for a, b in runs(white, 10):
        add("noise-burst", a * tick, b * tick, "loud sound with a flat spectrum")

    at = np.flatnonzero((f0[:k] > 0) & (level[:k] > -20))
    size, when = lasting(level[at], 120, 600)
    if abs(size) > 9:
        add("level-step", at[when] * tick, at[when] * tick, f"{size:+.0f} dB from here on")

    # pitch: a leap inside one unbroken voiced stretch, or a wobble faster than a voice makes
    st = np.where(f0 > 0, 12 * np.log2(np.maximum(f0, 1) / 100), np.nan)
    for a, b in runs(f0 > 0, 8):
        s = st[a:b]
        for i in range(10, len(s) - 12):  # 40 ms of steady pitch, a leap within 15 ms, 40 ms of steady pitch
            p, q2 = s[i - 8:i], s[i + 3:i + 11]
            jump = abs(np.median(q2) - np.median(p))
            octave = min(abs(jump - 12), abs(jump - 19)) < 1.5  # creak and tracker slips, not a leap
            if jump > 5 and not octave and max(np.ptp(p), np.ptp(q2)) < 2 and level[min(a + i, k - 1)] > -18:
                add("pitch-jump", (a + i) * tick, (a + i + 3) * tick, f"{jump:.0f} semitones in 15 ms")
                break
        if b - a >= 60:
            smooth = np.convolve(s, np.ones(3) / 3, "valid")
            w = smooth - np.convolve(np.pad(smooth, 15, "edge"), np.ones(31) / 31, "valid")
            turns = [t for t in range(1, len(w) - 1) if (w[t] - w[t - 1]) * (w[t + 1] - w[t]) < 0]
            turns = [t for n, t in enumerate(turns) if n == 0 or abs(w[t] - w[turns[n - 1]]) > 0.8]
            fast = np.array([6 <= v - u <= 14 for u, v in zip(turns, turns[1:])], bool)  # 7 to 17 swings a second
            for u, v in runs(fast, 6)[:1]:
                add("warble", (a + turns[u]) * tick, (a + turns[v]) * tick, f"pitch swings {v - u} times in {(turns[v] - turns[u]) * tick:.2f} s")

    # one sound held: the spectrum shape does not change; one sound repeated: it returns whole
    shape = density[:k] - density[:k].mean(1, keepdims=True)
    fine = np.log(spec[:k, (fr >= 100) & (fr < 6000)])
    fine = fine - fine.mean(1, keepdims=True)
    fine /= np.linalg.norm(fine, axis=1, keepdims=True) + 1e-9
    held = np.zeros(k, bool)
    if k > 12:
        held[6:-6] = (np.abs(shape[12:] - shape[:-12]).max(1) < 3) & (level[6:k - 6] > -20)
    for a, b in runs(held, 90):
        add("stretched", a * tick, b * tick, f"one sound held for {(b - a) * tick:.2f} s")
    for lag in range(14, 61, 1):  # 70 to 300 ms
        if k <= 2 * lag:
            break
        same = (fine[lag:] * fine[:-lag]).sum(1)
        mean = np.convolve(same, np.ones(lag) / lag, "valid")
        flat = np.convolve((fine[7:] * fine[:-7]).sum(1), np.ones(lag) / lag, "valid")[:len(mean)]
        lv = np.convolve(level[:k], np.ones(lag) / lag, "valid")[:len(mean)]
        for a, b in runs((mean[:len(flat)] > 0.975) & (flat[:len(mean)] < 0.985) & (lv[:len(flat)] > -20), 1)[:1]:
            add("repeated", a * tick, (a + 2 * lag) * tick, f"{lag * tick * 1000:.0f} ms of sound comes twice")
            return hits
    return hits


def lasting(v, side, span):
    """The largest change of level that stays: median of `span` values after a point less the median before it. -> size, index"""
    best = (0.0, 0)
    for i in range(side, len(v) - side + 1, max(1, side // 10)):
        d = float(np.median(v[i:i + span]) - np.median(v[max(0, i - span):i]))
        best = max(best, (d, i), key=lambda t: abs(t[0]))
    return best


def echo(x, sr):
    """An echo cuts evenly spaced notches into the average spectrum. -> their strength against chance, delay in seconds"""
    n = int(0.1 * sr)
    f = frames(x, n, n // 4)
    if len(f) < 8:
        return 0.0, 0.0
    e = (f ** 2).mean(1)
    s = np.log(np.abs(np.fft.rfft(f[e > e.max() / 300] * np.hanning(n), 2 * n, axis=1)) ** 2 + 1e-10).mean(0)
    s = s[:int(min(6000, 0.4 * sr) / (sr / 2 / n))]
    s = s - np.convolve(np.pad(s, 20, "edge"), np.ones(41) / 41, "valid")
    c = np.abs(np.fft.rfft(s * np.hanning(len(s)), 8 * len(s)))
    late = np.arange(len(c)) / (8 * len(s) * (sr / 2 / n))
    c, late = c[(late > 0.0025) & (late < 0.03)], late[(late > 0.0025) & (late < 0.03)]
    return float(c.max() / np.median(c)), float(late[c.argmax()])


def picture(x, sr):
    """-> loudness in 20 bands, loudness, pitch; every second frame of grid(), in dB against speech level."""
    hop, n = 2 * grid(sr)[0], int(0.03 * sr)
    f = frames(x, n, hop)
    spec, fr = np.abs(np.fft.rfft(f * np.hanning(n), axis=1)) ** 2, np.fft.rfftfreq(n, 1 / sr)
    edge = np.geomspace(90, min(8000, sr / 2), 21)
    band = np.stack([10 * np.log10(spec[:, (fr >= a) & (fr < max(b, a + 40))].mean(1) + 1e-9) for a, b in zip(edge, edge[1:])], 1)
    level, f0 = 10 * np.log10((f ** 2).mean(1) + 1e-10), pitch(x, sr)[0][::2]
    top, k = np.percentile(level, 95), min(len(f0), len(level))
    return np.maximum(band[:k] - top, -50).astype(np.float32), level[:k] - top, f0[:k]


def said_twice(x, sr, allowed=0):
    """A stretch of 0.22 to 0.75 s that comes again at once. Whisper writes such a repeat down only once.
    `allowed`: how many times the script itself repeats a word."""
    (band, level, _), step = picture(x, sr), 2 * grid(sr)[1]
    band = band - 0.5 * band.mean(1, keepdims=True)
    found = []
    for lag in range(22, 76):
        if len(band) < 2 * lag:
            break
        d = np.r_[0, np.cumsum(np.sqrt(((band[lag:] - band[:-lag]) ** 2).mean(1)))]
        loud = np.r_[0, np.cumsum(level > -28)]
        strong = np.r_[0, np.cumsum(level > -15)]
        s = np.arange(len(band) - 2 * lag + 1)
        ok = (loud[s + 2 * lag] - loud[s] > 1.2 * lag) & (strong[s + lag] - strong[s] >= 8)
        far = np.where(ok, (d[s + lag] - d[s]) / lag, 99)
        found.append((float(far.min()), int(far.argmin()), lag))
    hits = []
    for far, s, lag in sorted(found):
        if far < 5.3 and all(abs(s - h[0]) > 75 for h in hits):
            hits.append((s, lag))
    return [("said-twice", round(s * step, 3), round((s + 2 * lag) * step, 3), "the same sound comes twice in a row; was a word repeated?") for s, lag in hits[allowed:]]


def warp(a, b):
    """The frame of b that best matches each frame of a, when both say the same text at their own pace."""
    n, m, wide, back = len(a), len(b), 500, []
    last_row = np.full(m + 1, np.inf)
    last_row[0] = 0
    for i in range(n):
        lo, hi = max(0, i * m // n - wide), min(m, i * m // n + wide)
        d = np.sqrt(((b[lo:hi] - a[i]) ** 2).mean(1))
        straight, stay = last_row[lo:hi], last_row[lo + 1:hi + 1] + 2
        cand, run = np.minimum(straight, stay) + d, np.cumsum(d + 2)
        row = np.minimum.accumulate(cand - run) + run
        back.append((lo, np.where(row < cand - 1e-6, 2, stay < straight).astype(np.uint8)))
        last_row = np.full(m + 1, np.inf)
        last_row[lo + 1:hi + 1] = row
    match, i, j = np.zeros(n, int), n - 1, m - 1
    while i >= 0:
        lo, way = back[i]
        match[i], way = j, way[j - lo] if j > 0 else 1
        i, j = i - (way != 2), j - (way != 1)
    return match


def other_voice(takes):
    """Two takes whose average tone differs more than takes of one voice do -> their places in the list, or nothing."""
    tone = []
    for band, level, f0 in (picture(*t) for t in takes):
        mean = band[(level > -20) & (f0 > 0)]
        tone.append(mean.mean(0) - mean.mean() if len(mean) else None)
    far = [(float(np.sqrt(((a - b) ** 2).mean())), n, m) for n, a in enumerate(tone) for m, b in enumerate(tone[:n]) if a is not None and b is not None]
    return max(far)[:0:-1] if far and max(far)[0] > 2.8 else ()


def compare(takes):
    """Each take against up to three others of the same text and voice; what only this take does is a place to listen to.
    takes: [(samples, rate)] -> one list of hits for each. Needs three takes, else there is no majority."""
    if len(takes) < 3:
        return [[] for _ in takes]
    seen, out = [picture(*t) for t in takes], []
    for n, (band, level, f0) in enumerate(seen):
        level_off, pitch_off, extra, hole, strange, hits, step = [], [], [], [], [], [], 2 * grid(takes[n][1])[1]
        for other in [o for k, o in enumerate(seen) if k != n][:3]:
            j = warp(band, other[0])
            both = (level > -22) & (other[1][j] > -22)
            voiced = both & (f0 > 0) & (other[2][j] > 0)
            level_off.append(np.where(both, level - other[1][j], np.nan))
            pitch_off.append(np.where(voiced, 12 * np.log2(np.maximum(f0, 1) / np.maximum(other[2][j], 1)), np.nan))
            extra.append(np.convolve(np.r_[False, j[1:] == j[:-1]] & (level > -25), np.ones(40), "same")[:len(level)])
            steady = np.min([other[1][np.clip(j + q, 0, len(other[1]) - 1)] for q in range(-3, 4)], 0)
            hole.append((level < -30) & (steady > -20))
            shape, near = band - band.mean(1, keepdims=True), other[0][j] - other[0][j].mean(1, keepdims=True)
            strange.append(np.where((level > -18) & (other[1][j] > -22), np.sqrt(((shape - near) ** 2).mean(1)), 0))
        add = lambda kind, a, b, why: hits.append((kind, round(float(a * step), 3), round(float(b * step), 3), why))  # noqa: E731
        for kind, off, side, span, least, unit in (("level-step", level_off, 40, 120, 4.2, "dB"), ("pitch-step", pitch_off, 30, 90, 3.2, "semitones")):
            many = np.sum(~np.isnan(off), 0) >= 2
            at = np.flatnonzero(many)
            size, when = lasting(np.nanmedian(np.array(off)[:, at], 0), side, span) if len(at) else (0, 0)
            each = [lasting(o[at][~np.isnan(o[at])], side, span)[0] * np.sign(size) for o in off]
            if abs(size) > least and min(each) > 0.7 * least:
                add(kind, at[when], at[when], f"{size:+.1f} {unit} from here on, against the other takes")
        more = np.median(extra, 0)
        if more.max() >= 13:
            add("extra-sound", max(0, more.argmax() - 20), more.argmax() + 20, f"about {more.max() * 10:.0f} ms that the other takes do not have; was something said twice?")
        for a, b in runs(np.median(hole, 0) >= 1, 4):
            add("short-hole", a, b, "nearly silent where the other takes speak")
        odd = np.convolve(np.median(strange, 0), np.ones(10) / 10, "same")[:len(level)]
        if odd.max() >= 13:
            add("strange-sound", max(0, odd.argmax() - 5), odd.argmax() + 5, "a tone unlike the other takes at this word; robot-like or another sound?")
        out.append(hits)
    return out


def gaps(x, sr, most):
    """Silences inside the take that are longer than the session allows."""
    hop, tick = grid(sr)
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    quiet = runs(db(e / np.percentile(e, 95)) < -35, 1) if len(e) else []
    return [("long-gap", round(float(a * tick), 3), round(float(b * tick), 3), f"{(b - a) * tick:.2f} s of silence; the session allows {most} s")
            for a, b in quiet if a > 0 and b < len(e) and (b - a) * tick > most]


def transcribe(x, sr, model):
    """-> [(word, start, end, probability)], without the words that Whisper makes up in the quiet after the last sound"""
    y = np.interp(np.arange(0, len(x) / sr, 1 / 16000), np.arange(len(x)) / sr, lowpass(x, sr)).astype(np.float32)
    r = model.transcribe(y, language="en", fp16=False, word_timestamps=True, condition_on_previous_text=False)
    out = []
    for w in (w for s in r["segments"] for w in s["words"]):
        if out and not w["word"].startswith(" "):  # Whisper cuts "6,371" into "6" and ",371"
            out[-1] = (out[-1][0] + w["word"], out[-1][1], float(w["end"]), min(out[-1][3], float(w["probability"])))
        else:
            out.append((w["word"].strip(), float(w["start"]), float(w["end"]), float(w["probability"])))
    hop, tick = grid(sr)
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    sound = runs(db(e / np.percentile(e, 95)) > -40, 4)
    # its start is often put a little early, at the end of the last real word; a real last word starts 0.2 s or more before the end
    while out and sound and out[-1][1] >= sound[-1][1] * tick - (0.12 if out[-1][3] < 0.5 else 0):
        out.pop()
    return out


def align(want, got):
    """Fewest edits between two word lists -> [(want from, want to, got from, got to)] for every stretch that differs."""
    cost = np.zeros((len(want) + 1, len(got) + 1), int)
    cost[:, 0], cost[0] = np.arange(len(want) + 1), np.arange(len(got) + 1)
    for i in range(1, len(want) + 1):
        for j in range(1, len(got) + 1):
            cost[i, j] = min(cost[i - 1, j - 1] + (want[i - 1] != got[j - 1]), cost[i - 1, j] + 1, cost[i, j - 1] + 1)
    i, j, edits, out = len(want), len(got), [], []
    while i or j:
        if i and j and cost[i, j] == cost[i - 1, j - 1] + (want[i - 1] != got[j - 1]):
            i, j = i - 1, j - 1
            if want[i] != got[j]:
                edits.append((i, i + 1, j, j + 1))
        elif i and cost[i, j] == cost[i - 1, j] + 1:
            i -= 1
            edits.append((i, i + 1, j, j))
        else:
            j -= 1
            edits.append((i, i, j, j + 1))
    for e in edits[::-1]:
        if out and out[-1][1] == e[0] and out[-1][3] == e[2]:
            out[-1] = (out[-1][0], e[1], out[-1][2], e[3])
        else:
            out.append(e)
    return out


def normal(text):
    """Words in one plain form, so "25" and "twenty-five", or "km" and "kilometres", are the same."""
    global _plain
    if _plain is None:
        from whisper.normalizers import EnglishTextNormalizer
        _plain = EnglishTextNormalizer()
    for sign, words in SPOKEN:
        text = re.sub(sign, words, text)
    return [part for w in _plain(text).replace("cannot", "can not").split() for part in UNITS.get(w, w).split()]


def unspoken(script):
    """The signs of a script that the word check cannot see, such as "\u2248": a take without them would pass."""
    return sorted({ch for ch in script if ch in "^\u00a7\u00b6" or unicodedata.category(ch) in ("Sm", "So") and ch not in "+=<>\u00b0\u00d7\u00f7\u2212"})


def bones(words):
    """The consonants of some words as they sound: "Okafor" and "ockeffer" give the same."""
    w = re.sub(r"[^a-z]", "", "".join(words).lower())
    for a, b in (("ph", "f"), ("ch", "k"), ("ck", "k"), ("[cq]", "k"), ("gh", ""), ("z", "s"), ("[aeiouyhw]", ""), (r"(.)\1+", r"\1")):
        w = re.sub(a, b, w)
    return w


@functools.lru_cache(None)
def word_list():
    from whisper.tokenizer import get_tokenizer
    try:
        with open("/usr/share/dict/words", encoding="utf-8") as f:
            more = {w.strip() for w in f}
    except OSError:  # then only Whisper's own vocabulary, which lacks rarer words
        more = set()
    return get_tokenizer(False).encoding, {w.lower() for w in more}, {w for w in more if w.islower()}


def real_word(w, names=True):
    """Whether this is an English word, and not a spelling that Whisper made up. `names`: whether a name such as "Hugh" counts."""
    tokens, more, plain = word_list()
    more = more if names or not plain else plain
    return w.isdigit() or (names or not plain) and len(tokens.encode(" " + w)) == 1 or w in more or any(re.sub(end, new, w) in more for end, new in (("s$", ""), ("es$", ""), ("ed$", ""), ("d$", ""), ("ing$", ""), ("ing$", "e")))


def alike(want, got, hard):
    """Whether Whisper may only have misspelt what was said: a listed hard word, or a made-up word with the same sound.
    A real word in the place of another ("plants" for "planets") is a wrong word, and so is "horse" for a listed "hare":
    a listed ordinary word may only be heard as a word with the same consonants ("hair"). A listed name may be heard as anything."""
    if len(want) == len(got) > 1:
        return all(w == g or alike([w], [g], hard) for w, g in zip(want, got))
    if set(want) <= hard:
        return bones(want) == bones(got) or not all(real_word(w, names=False) for w in want) or not all(map(real_word, got))
    return len(bones(want)) >= 3 and bones(want) == bones(got) and not all(map(real_word, got))


def spread(texts):
    """Normalised parts of a list of words, and for each part where it came from: (word, place in that word)."""
    got = [(part, (n, k)) for n, t in enumerate(texts) for k, part in enumerate(normal(t))]
    got, where = [g[0] for g in got], [g[1] for g in got]
    whole = normal(" ".join(texts))
    if whole != got and where:  # a whole sentence normalises better ("4.5 billion"); carry the places across
        place, j = [], 0
        for a, b, c, d in align(whole, got) + [(len(whole), len(whole), len(got), len(got))]:
            place += list(range(j, c)) + [min(c, len(where) - 1)] * (b - a)
            j = d
        got, where = whole, [where[n] for n in place]
    return got, where


def differences(words, script, hard=()):
    """-> [(kind, script parts, heard parts, places of the script parts, places of the heard parts)], and the place of the next heard part"""
    hard = {w for h in hard for w in normal(h)}
    (want, source), (got, where) = spread(script.split()), spread([w[0] for w in words])
    for a, b, c, d in align(want, got):
        if "".join(want[a:b]) != "".join(got[c:d]):
            kind = "missing-word" if c == d else "extra-word" if a == b else "wrong-word"
            if b - a == d - c == 1 and want[a] in (got[c] + "ed", got[c] + "d", got[c] + "t") and want[b:] and want[b][0] in "td":
                kind = "unclear-word"  # "reached the" runs together in natural speech too
            elif kind == "wrong-word" and alike(want[a:b], got[c:d], hard):
                kind = "unclear-word"  # a person decides
            if a < b and FILLERS.issuperset(want[a:b]):
                kind = "unclear-word"  # Whisper leaves out an "um" that was said
            yield kind, want[a:b], got[c:d], source[a:b], where[c:d], where[c][0] if c < len(where) else len(words)


def word_faults(words, script, hard=()):
    """Heard words against the script, both normalised, so "25" and "twenty-five" are the same; each hit shows the word as
    the script writes it. `hard`: names and terms that Whisper is expected to misspell."""
    end, hits, said = words[-1][2] if words else 0.0, [], script.split()
    for kind, _, got, source, where, after in differences(words, script, hard):
        a, b = (words[where[0][0]][1], words[where[-1][0]][2]) if where else words[after][1:3] if after < len(words) else (end, end)
        shown = " ".join(said[source[0][0]:source[-1][0] + 1]).strip(".,;:!?()\"\u201c\u201d*\u2014- ") if source else ""
        hits.append((kind, round(a, 3), round(b, 3), f"script {shown!r}, heard {' '.join(got)!r}"))
    return hits


def word_hits(x, sr, script, model, confirm=None, hard=()):
    """Words against the script, then the sound after the last word. -> hits, words

    One Whisper model alone mishears run-together words ("reached the"), so with `confirm`, a second model,
    a word fault stands only when both hear one; what only the first hears is a word to listen to."""
    words = transcribe(x, sr, model)
    hits = word_faults(words, script, hard)
    if hits and confirm:
        again = transcribe(x, sr, confirm())
        first, other = hits, word_faults(again, script, hard)
        near = lambda h: any(h[1] - 0.5 < o[2] and o[1] < h[2] + 0.5 for o in other if o[0] != "unclear-word")  # noqa: E731
        hits = [h if near(h) else ("unclear-word", *h[1:3], h[3] if h[0] == "unclear-word" else h[3] + "; the second model did not") for h in hits]
        words = min(((words, first), (again, other)), key=lambda t: (sum(h[0] in FAIL for h in t[1]), len(t[1])))[0]  # the better transcript
    hits += [("unclear-word", round(a, 3), round(b, 3), f"Whisper is unsure of {w!r} ({p:.2f})") for w, a, b, p in words if p < 0.1]
    plain = normal(script)
    hits += said_twice(x, sr, sum(a == b for a, b in zip(plain, plain[1:]))) + hard_start(x, sr, script)
    return hits + (after_last(x, sr, words[-1][2], words[-1][0]) if words else []), words


def hard_start(x, sr, script):
    """A first word such as "what" or "some" swells; at once at full level, its start was cut off. A vowel or a "p", "t"
    or "k" may start hard by nature, so those are not judged."""
    if not re.match(r"[^a-z0-9]*(?:[flmnrsvwyz]|h[aeiou]|th|sh|wh)", script.lower()):
        return []
    hop, tick = grid(sr)
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    e = db(e / np.percentile(e, 95))
    full = int(np.argmax(e > -12))
    quiet = np.flatnonzero(e[:full] < -38)
    if not len(quiet) or (full - quiet[-1]) * tick > 0.011:
        return []
    return [("hard-start", round(float(quiet[-1] * tick), 3), round(full * tick, 3), "the first word starts at full level; is its beginning missing?")]


def release_length(word):
    """The longest sound, in seconds, that may follow the closed part of this word's last stop: the "k" of "rock"
    or the "ks" of "rocks". 0 when the word is not spelled with a stop at its end."""
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    if re.search(r"([ptkbdgc]e?s|x|ch|[dn]ge)$", w):
        return 0.25
    return 0.15 if re.search(r"([ptkbdgcq]|[ptkbdgc]e|que|[0-9])$", w) else 0.0


def after_last(x, sr, end, word=""):
    """Sound that comes back after the last word has died away. The release of a final stop is part of the word."""
    hop, tick = grid(sr)
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    rel = db(e / np.percentile(e, 95))
    start = int(max(0, end - 0.1) / tick)
    quiet = runs(rel[start:] < -38, 12)
    if not quiet:
        return []
    shut, first = start + quiet[0][0], start + quiet[0][1]
    sounds = []
    for a, b in runs(rel[first:] > -38, 1):  # pieces less than 40 ms apart are one sound
        if sounds and first + a - sounds[-1][1] < 8:
            sounds[-1] = (sounds[-1][0], first + b)
        else:
            sounds.append((first + a, first + b))
    sounds = [q for q in sounds if q[1] - q[0] >= 4]
    if sounds and (sounds[0][0] - shut) * tick <= 0.15 and (sounds[0][1] - sounds[0][0]) * tick <= release_length(word):
        sounds = sounds[1:]
    return [("tail-noise", round(a * tick, 3), round(b * tick, 3), "sound after the last word") for a, b in sounds[:1]]


def lowpass(x, sr):
    n = 63
    t = np.arange(n) - n // 2
    h = np.sinc(2 * 7600 / sr * t) * np.hamming(n)
    return np.convolve(x, h / h.sum(), "same") if sr > 16000 else x


def reading(x, sr, count):
    """How the take is read. Only for ranking takes and voices: none of this proves that a voice sounds human."""
    f0, _, _ = pitch(x, sr)
    st = 12 * np.log2(f0[f0 > 0] / np.median(f0[f0 > 0])) if (f0 > 0).any() else np.zeros(1)
    st = st[np.abs(st) < 10]
    hop, tick = grid(sr)
    e = np.sqrt((frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    quiet = runs(db(e / np.percentile(e, 95)) < -35, int(0.12 / tick))
    inner = [(b - a) * tick for a, b in quiet if a > 0 and b < len(e)]
    spoken = np.flatnonzero(db(e / np.percentile(e, 95)) > -35)
    falls = []
    for a, b in quiet:  # pitch at the end of a phrase against the whole take
        end = f0[max(0, a - 50):a]
        if (end > 0).sum() >= 10:
            falls.append(12 * np.log2(np.median(end[end > 0][-10:]) / np.median(f0[f0 > 0])))
    return {"pitch_hz": round(float(np.median(f0[f0 > 0])) if (f0 > 0).any() else 1.0, 1), "pitch_spread_semitones": round(float(st.std()), 2),
            "phrase_end_semitones": round(float(np.mean(falls)), 1) if falls else 0.0, "words_per_minute": round(count / max(0.1, (spoken[-1] - spoken[0]) * tick) * 60),
            "pauses": len(inner), "longest_pause": round(max(inner, default=0), 2)}


def verdict(hits, words_checked=True):
    if any(h[0] in FAIL for h in hits):
        return "FAIL"
    return "LISTEN" if hits or not words_checked else "PASS"


def whisper_file(name):
    name = {"large": "large-v3", "turbo": "large-v3-turbo"}.get(name, name)  # as Whisper stores them
    return os.path.join(os.getenv("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "whisper", name + ".pt")


def whisper_fault(name):
    """Why this Whisper model cannot be used, or nothing. Whisper itself would replace a damaged file by a download."""
    try:
        import whisper
    except ImportError:
        return "the openai-whisper command is not installed; ask the owner, do not install it"
    if not os.path.exists(whisper_file(name)):
        return f"Whisper model {name} is not installed at the usual place; ask the owner, do not download it"
    with open(whisper_file(name), "rb") as f:
        found = hashlib.sha256(f.read()).hexdigest()
    if whisper._MODELS.get(name, "").split("/")[-2:-1] != [found]:
        return f"the file of Whisper model {name} is damaged or not the one Whisper expects; tell the owner, do not download it"
    return ""


def load_whisper(name):
    fault = whisper_fault(name)
    if fault:
        stop(f"check_take: {fault}")
    import whisper
    return whisper.load_model(name)


def voice(sr, sec, f0=120.0):
    """A plain vowel-like test sound with a drifting pitch and moving tone, for the selftest."""
    t = np.arange(int(sec * sr)) / sr
    f = f0 * 2 ** (np.sin(math.tau * 0.7 * t) * 2 / 12)
    ph = math.tau * np.cumsum(f) / sr
    c = 700 + 500 * np.sin(math.tau * 1.7 * t)
    x = sum(np.sin(h * ph) * np.exp(-((h * f - c) / 600) ** 2) / h ** 0.3 for h in range(1, 30))
    x *= 0.6 + 0.4 * np.sin(math.tau * 3 * t) ** 2
    fade = np.minimum(1, np.minimum(t, sec - t) / 0.05)
    breath = np.random.default_rng(3).normal(0, 0.004, len(t))
    return (0.3 * x / np.abs(x).max() + breath) * fade ** 2


def plants(x, sr, others):
    """Faults planted in real speech: name, the damaged take, the hit that must appear. `others`: takes of the same text."""
    rng, loud = np.random.default_rng(5), np.percentile(np.abs(x), 95)
    band, level, f0 = picture(x, sr)
    near = np.convolve((f0 > 0) & (level > -12), np.ones(30), "same") - np.abs(np.arange(len(level)) - len(level) / 2) / len(level) * 20
    i = int(near.argmax()) * 2 * grid(sr)[0]  # inside a word, near the middle
    word = x[i:i + int(0.35 * sr)]
    half = lambda g: np.r_[x[:i], x[i:] * g]  # noqa: E731
    out = [("hiss", x + rng.normal(0, loud * 0.05, len(x)), "noise-floor"),
           ("hum", x + loud * 0.05 * np.sin(math.tau * 50 / sr * np.arange(len(x))), "noise-floor"),
           ("8 bits", np.round(x * 48) / 48, "coarse-steps"), ("flat tops", np.clip(x, -loud / 2, loud / 2), "flat-tops"),
           ("echo", x + 0.5 * np.r_[np.zeros(int(0.012 * sr)), x[:-int(0.012 * sr)]], "echo"),
           ("3 s of silence", np.r_[x[:i], rng.normal(0, 1e-4, 3 * sr), x[i:]], "long-gap"),
           ("said twice", np.r_[x[:i], word, word, x[i + len(word):]], "said-twice")]
    if others:
        quick = np.interp(np.arange(0, len(x) - i - 1, 2 ** (4 / 12)), np.arange(len(x) - i), x[i:])
        out += [("12 dB down", half(0.25), "level-step"), ("6 dB up", half(2), "level-step"),
                ("4 semitones up", np.r_[x[:i], quick], "pitch-step"), ("said twice", np.r_[x[:i], word, word, x[i + len(word):]], "extra-sound")]
    return out


def all_sound(x, sr, others=()):
    return sound_hits(x, sr) + said_twice(x, sr) + gaps(x, sr, 1.5) + (compare([(x, sr), *others])[0] if others else [])


def selftest_on(paths):
    """The same faults planted in takes that you give: real speech, of one text and one voice."""
    takes, missed = [read_wav(p) for p in paths], 0
    for n, (x, sr) in enumerate(takes):
        others = [t for k, t in enumerate(takes) if k != n][:3] if len(takes) > 2 else []
        before = {h[0] for h in all_sound(x, sr, others)}
        bad = [name for name, y, kind in plants(x, sr, others) if kind not in {h[0] for h in all_sound(y, sr, others)}]
        missed += len(bad)
        print(f"{paths[n]}: untouched {sorted(before) or 'clean'}; not found after planting: {bad or 'none'}")
    return 1 if missed else 0


def stops(run, *args):
    """Whether this ends with exit 2 and a printed message."""
    told, sys.stderr = sys.stderr, io.StringIO()
    try:
        run(*args)
    except SystemExit as e:
        return e.code == 2 and bool(sys.stderr.getvalue())
    finally:
        sys.stderr = told
    return False


def long_take(sr):
    """102 s in which a voice speaks for 0.5 s every 1.02 s -> the sound, and the true start of each word"""
    x, word = np.random.default_rng(1).normal(0, 1e-4, 102 * sr), voice(sr, 0.6)[int(0.05 * sr):int(0.55 * sr)]
    at = [0.3 + 1.02 * n for n in range(99)]
    for t in at:
        x[round(t * sr):round(t * sr) + len(word)] += word
    return x, at


def selftest():
    sr, rng = 24000, np.random.default_rng(1)
    for rate in (44100, 22050, 48000):  # 5 ms are no whole number of samples at the first two; the times must not drift
        x, at = long_take(rate)
        silences = gaps(x, rate, 0.3)
        assert len(silences) == 98 and max(abs(g[2] - t) for g, t in zip(silences, at[1:])) < 0.02, (rate, silences[-1], at[-1])
        assert abs(after_last(x, rate, at[-2] + 0.5, "sea")[0][1] - at[-1]) < 0.02, rate
        x[rate * 60:rate * 60 + rate // 10] = np.random.default_rng(2).normal(0, 0.12, rate // 10)
        burst = [h for h in sound_hits(x[:rate * 61], rate) if h[0] == "noise-burst"]
        assert len(burst) == 1 and abs((burst[0][1] + burst[0][2]) / 2 - 60.04) < 0.03, (rate, burst)
        band, level, f0 = picture(x, rate)
        assert abs(np.flatnonzero(level > -20)[-1] - np.flatnonzero(f0)[-1]) < 6 and abs(np.flatnonzero(f0)[-1] * 2 * grid(rate)[1] - at[-1] - 0.45) < 0.06, rate
    gap = rng.normal(0, 1e-4, sr // 4)
    base = np.concatenate([gap, voice(sr, 1.2), gap, voice(sr, 1.0, 140), gap])
    t0 = 0.8  # inside the first phrase
    i = int(t0 * sr)
    kinds = lambda x: {h[0] for h in sound_hits(x, sr)}  # noqa: E731
    assert not kinds(base), sound_hits(base, sr)

    def planted(kind, x, when=t0, slack=0.12):
        got = [h for h in sound_hits(x, sr) if h[0] == kind]
        assert got, (kind, sound_hits(x, sr))
        assert min(abs(h[1] - when) for h in got) < slack, (kind, got)
    x = base.copy(); x[i] += 0.5; planted("click", x)
    x = base.copy(); x[i:i + 240] = 0; planted("dropout", x)
    x = base.copy(); x[i:i + 4800] = 0; planted("dropout", x)
    x = np.clip(base * 6, -1, 1); planted("clipping", x, slack=1)
    x = base.copy(); x[i:i + 2400] = rng.normal(0, 0.12, 2400); planted("noise-burst", x)
    x = np.concatenate([gap, voice(sr, 1.2)[:14400], voice(sr, 1.2, 200)[14400:], gap]); planted("pitch-jump", x, 0.85)
    t = np.arange(sr) / sr
    ph = math.tau * np.cumsum(120 * 2 ** (1.5 * np.sin(math.tau * 9 * t) / 12)) / sr
    x = np.concatenate([gap, sum(np.sin(h * ph) / h for h in range(1, 12)) * 0.1 * np.minimum(1, np.minimum(t, 1 - t) / 0.05), gap])
    planted("warble", x, 0.25)
    held = sum(np.sin(math.tau * 120 * h * t) / h for h in range(1, 12)) * 0.1
    x = np.concatenate([base[:i], held, base[i:]]); planted("stretched", x)
    x = np.concatenate([base[:i], base[i - 6000:i], base[i:]]); planted("repeated", x, t0 - 0.1, 0.3)
    planted("cut-start", base[int(0.6 * sr):], 0)
    x = base[:i]; planted("cut-end", x)
    x = base.copy(); x[-2400:-1200] = rng.normal(0, 0.05, 1200)
    assert after_last(x, sr, 2.7)[0][0] == "tail-noise" and not after_last(base, sr, 2.7)
    def ending(word, *sounds):  # sounds: (seconds of quiet before it, its length)
        y = [base[:int(2.7 * sr)]]
        for wait, long in sounds:
            y += [rng.normal(0, 1e-4, int(wait * sr)), rng.normal(0, 0.02, int(long * sr))]
        return bool(after_last(np.concatenate(y + [gap, gap]), sr, 2.7, word))
    for word in ("thick.", "light.", "sleep", "lake.", "red", "big", "2028"):  # a last stop opens again: natural
        assert not ending(word, (0.09, 0.06)), word
    assert not ending("rock.", (0.09, 0.03), (0.02, 0.04))  # a release in two pieces
    for word in ("rocks.", "box", "touch", "boats"):
        assert not ending(word, (0.09, 0.2)), word
    for word in ("core.", "iron", "warm", "metal", "glass", "sky", "sea"):  # these end without one
        assert not ending(word) and ending(word, (0.09, 0.06)), word
    assert ending("thick", (0.09, 0.06), (0.1, 0.05)) and ending("thick", (0.3, 0.06)) and ending("thick", (0.09, 0.3))
    assert kinds(np.zeros(sr)) == {"silent"}
    same = [np.r_[gap, voice(sr, 2.4 * q), gap, voice(sr, 1.6, 140), gap] for q in (1, 1.04, 0.97)]
    others = [(y, sr) for y in same[1:]]
    assert not sound_hits(same[0], sr) + compare([(same[0], sr), *others])[0]
    for name, y, kind in plants(same[0], sr, others):
        if kind not in ("said-twice", "extra-sound"):  # a held vowel is its own repeat; the next test has different sounds
            assert kind in {h[0] for h in all_sound(y, sr, others)}, (name, all_sound(y, sr, others))
    high = np.diff(voice(sr, 2.4), prepend=0) * 8  # the same words from a thinner voice
    assert not other_voice([(same[0], sr), *others]) and other_voice([(same[0], sr), others[0], (high, sr)]) in ((0, 2), (1, 2))
    def tune(*notes):  # each note a sound of its own
        t = np.arange(int(0.3 * sr)) / sr
        return np.concatenate([gap] + [sum(np.sin(math.tau * 130 * h * t) * np.exp(-((130 * h - f) / 300) ** 2) for h in range(1, 40)) * 0.1 * np.minimum(1, np.minimum(t, 0.3 - t) / 0.03) for f in notes] + [gap])
    once, twice = tune(400, 2500, 900, 3500, 1500), tune(400, 2500, 900, 900, 3500, 1500)
    assert not said_twice(once, sr) and said_twice(twice, sr) and not said_twice(twice, sr, 1)  # 1: the script repeats it
    assert not compare([(once, sr)] * 3)[0] and compare([(twice, sr), (once, sr), (once, sr)])[0][0][0] == "extra-sound"
    ramp = np.r_[gap, voice(sr, 1.0)]
    assert not hard_start(ramp, sr, "What is it?") and hard_start(np.r_[gap, voice(sr, 1.2)[int(0.3 * sr):]], sr, "What is it?")
    assert not hard_start(np.r_[gap, voice(sr, 1.2)[int(0.3 * sr):]], sr, "Attack.")
    with tempfile.TemporaryDirectory() as d:  # files as other engines write them
        path = os.path.join(d, "a.wav")
        def wav(bits, ch, body, code=1):
            with open(path, "wb") as f:
                f.write(b"RIFF\xff\xff\xff\xffWAVEfmt " + struct.pack("<IHHIIHH", 16, code, ch, sr, sr * ch * bits // 8, ch * bits // 8, bits) + b"data\xff\xff\xff\xff" + body)
            return read_wav(path)[0]
        deep = np.repeat(np.round(base * 2 ** 23).astype("<i4"), 2)
        assert np.abs(wav(24, 2, deep.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()) - base).max() < 1e-6
        assert np.abs(wav(16, 2, np.stack([base * 0, base * 32767], 1).astype("<i2").tobytes()) - base).max() < 1e-4
        assert np.abs(wav(32, 1, base.astype("<f4").tobytes(), 3) - base).max() < 1e-6
        note = b"LIST" + struct.pack("<I", 13) + b"metadata, by\0\0"  # letters "data" in a comment, and an odd length
        with open(path, "wb") as f:
            f.write(b"RIFF\xff\xff\xff\xffWAVE" + note + b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + note + b"data\xff\xff\xff\xff" + (base * 32767).astype("<i2").tobytes())
        assert len(read_wav(path)[0]) == len(base) and np.abs(read_wav(path)[0] - base).max() < 1e-4
        real, py = (shutil.which, importlib.util.find_spec, os.execv), os.path.join(d, "python3.12")
        started, shutil.which, importlib.util.find_spec = [], lambda n: path, lambda n: None
        os.execv = lambda p, args: started.append(p)
        open(py, "w").close()
        child = os.environ.pop("CHECK_TAKE_CHILD", None)
        try:  # the first line of the `whisper` command must name a Python; a shell or env must not be started
            for first in ("#!/bin/sh", "#!/usr/bin/env python3", "\x7fELF", ""):
                with open(path, "w") as f:
                    f.write(first + "\n")
                assert stops(use_whisper_python) and not started, first
            with open(path, "w") as f:
                f.write(f"#!{py}\n")
            use_whisper_python()
            assert started == [py]
        finally:
            shutil.which, importlib.util.find_spec, os.execv = real
            os.environ.pop("CHECK_TAKE_CHILD", None)
            if child:
                os.environ["CHECK_TAKE_CHILD"] = child
        open(path, "wb").write(b"ID3 not a wav")
        empty = path + ".wav"
        with open(empty, "wb") as f:
            f.write(b"RIFF\xff\xff\xff\xffWAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + b"data\0\0\0\0")
        good = path + ".good.wav"
        with open(good, "wb") as f:
            f.write(b"RIFF\xff\xff\xff\xffWAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, sr, sr * 2, 2, 16) + b"data\xff\xff\xff\xff" + (base * 32767).astype("<i2").tobytes())
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--no-words", good, "--json", os.path.join(d, "none", "r.json")], capture_output=True, text=True)
        assert r.returncode == 2 and "does not exist" in r.stderr, r
        for args in (["--no-words", path], ["--no-words", path + "x"], ["--no-words", empty]):
            r = subprocess.run([sys.executable, os.path.abspath(__file__), *args], capture_output=True, text=True)
            assert r.returncode == 2 and "cannot use this file" in r.stderr and "Traceback" not in r.stderr, r
    assert verdict([("clipping", 0, 0, "")]) == "FAIL" and verdict([("warble", 0, 0, "")]) == "LISTEN"
    assert verdict([]) == "PASS" and verdict([], False) == "LISTEN"
    try:
        from whisper.normalizers import EnglishTextNormalizer  # noqa: F401
    except ImportError:
        print("check_take selftest: planted sound faults found; word check SKIPPED, no Whisper here")
        return
    class Fake:  # a transcript with one word dropped, one changed, one added
        at, sure = 0.2, 0.9  # seconds for each word; its probability
        def __init__(self, text): self.text = text
        def transcribe(self, y, **k):
            return {"segments": [{"words": [{"word": " " + w, "start": self.at * n, "end": self.at * (n + 1), "probability": self.sure} for n, w in enumerate(self.text.split())]}]}
    said = "The twenty-five birds can not fly."
    word = lambda heard: [h[0] for h in word_hits(base, sr, said, Fake(heard))[0] if h[0] != "tail-noise"]  # noqa: E731
    assert word("The 25 birds cannot fly.") == [], word("The 25 birds cannot fly.")
    assert word("The 25 cannot fly.") == ["missing-word"] and word("The 25 birds can not fly fly.") == ["extra-word"]
    assert [h[0] for h in word_faults([(w, 0, 0, 1) for w in "We reach the end.".split()], "We reached the end.")] == ["unclear-word"]
    assert not word_faults([("6,371", 0, 0, 1), ("km.", 0, 0, 1)], "Six thousand, three hundred and seventy-one kilometres.")
    assert not word_faults([(w, 0, 0, 1) for w in "It is 4.5 billion years old.".split()], "It is four and a half billion years old.")
    assert word("The 25 words can not fly.") == ["wrong-word"]
    heard = lambda text, script, *hard: [h[0] for h in word_faults([(w, 0, 0, 1) for w in text.split()], script, hard)]  # noqa: E731
    assert not heard("At 39,000 km per hour.", "At 39,000 km/h.") and heard("Dr. Ockeffer ran.", "Dr. Okafor ran.") == ["unclear-word"]
    for said_, meant in (("plants", "planets"), ("molted", "melted"), ("salad", "solid")):  # real words: a wrong fact, not a spelling
        if said_ != "molted" or word_list()[1]:
            assert heard(f"The {said_} are here.", f"The {meant} are here.") == ["wrong-word"], said_
    assert heard("Metachondria move salad rock.", "Mitochondria move solid rock.") == ["unclear-word", "wrong-word"]
    alike_ = "A hair can run on the open plane.", "A hare can run on the open plain."  # the same sound: only the session can tell, with hard_words
    assert heard(*alike_) == ["wrong-word"] * 2 and heard(*alike_, "hare", "plain") == ["unclear-word"] * 2
    assert heard("A horse ran.", "A hare ran.", "hare") == heard("The planet is dry.", "The plain is dry.", "plain") == ["wrong-word"]
    assert heard("A black hole. The sky is blue.", "A black hole. The sky is black.", "black hole") == ["wrong-word"]
    assert heard("Then one spoke.", "Then Nguyen spoke.", "Nguyen") == ["unclear-word"]  # a name may be heard as anything
    assert word_faults([(w, 0, 0, 1) for w in "Then ohairs ran.".split()], "Then O'Hara's ran.", ["O'Hara's"])[0][3].startswith('script "O\'Hara\'s", heard')
    assert heard("Salad ockeffer.", "Solid Okafor.", "Okafor") == ["wrong-word"]
    assert heard("Dr. Smith ran.", "Dr. Okafor ran.") == ["wrong-word"] and heard("Dr. Oker fall ran.", "Dr. Okafor ran.", "Okafor") == ["unclear-word"]
    assert heard("It went to sea.", "It went by sea.") == ["wrong-word"] and heard("Dr. ran.", "Dr. Okafor ran.", "Okafor") == ["missing-word"]
    first, second = Fake("The 25 bird can not fly."), Fake("The 25 birds can not fly.")
    kinds2 = lambda c: [h[0] for h in word_hits(base, sr, said, first, lambda: c)[0] if h[0] != "tail-noise"]  # noqa: E731
    better = word_hits(base, sr, "Look at Okafor.", Fake("Look but Ockeffer."), lambda: Fake("Look at Ockeffer."), ["Okafor"])
    assert verdict(better[0]) == "LISTEN" and better[1][1][0] == "at"  # one model slipped on "at": the other one's words are used
    assert kinds2(second) == ["unclear-word"] and kinds2(first) == ["wrong-word"]
    # what Whisper's normaliser would delete: the right take is clean, a take without it is not
    for script, right, short in (("The whale (a mammal) swims.", "The whale, a mammal, swims.", "The whale swims."), ("It is [very] big.", "It is very big.", "It is big."),
                                 ("It is 5 mm long.", "It is five millimeters long.", "It is five long."), ("Salt & pepper.", "Salt and pepper.", "Salt pepper."),
                                 ("It was -5 degrees.", "It was minus five degrees.", "It was five degrees."), ("Turn 90\u00b0 left.", "Turn 90 degrees left.", "Turn 90 left."),
                                 ("Rule #1 is this.", "Rule number one is this.", "Rule one is this."), ("2 + 2 = 4", "Two plus two equals four.", "Two two four.")):
        assert not [k for k in heard(right, script) if k != "unclear-word"] and set(heard(short, script)) & FAIL, (script, heard(right, script), heard(short, script))
    assert unspoken("About \u2248 5 \u00b1 1, ~2 ^ 3") == ["^", "~", "\u00b1", "\u2248"] and not unspoken("A \u201cb\u201d (c) \u2014 -5 \u00b0C, 2 + 2 = 4 & 50% \u20ac3 *d*.")
    assert not heard("Um, wait.", "Um, wait.") and heard("Wait.", "Um, wait.") == ["unclear-word"] and heard("Um, wait.", "Wait.") == ["extra-word"]
    assert not heard("It ran at 70 mph.", "It ran at seventy miles per hour.") and heard("It ran at 70.", "It ran at 70 mph.") == ["missing-word"]
    late = np.r_[base, rng.normal(0, 1e-4, sr)]  # Whisper writes a word into the quiet after the end
    ghost = Fake("The 25 birds can not fly. It will be done")
    spot = lambda model, x: [h[0] for h in word_hits(x, sr, said, model)[0] if h[0] in FAIL]  # noqa: E731
    for ghost.at in (0.5, 0.41):  # 0.41: it starts 0.08 s before the voice has died away
        ghost.sure = 0.05 if ghost.at < 0.5 else 0.9
        ghost.text = "The 25 birds can not fly. It" if ghost.at < 0.5 else ghost.text
        assert not spot(ghost, np.r_[base[:int(2.54 * sr)], late[-sr:]] if ghost.at < 0.5 else late), ghost.at
    ghost.at, ghost.sure, ghost.text = 0.5, 0.9, "The 25 birds can not fly. It will be done"
    assert spot(ghost, np.r_[base, voice(sr, 1.5), gap]) == ["extra-word"]  # the same words with a voice under them are really there
    with tempfile.TemporaryDirectory() as d:  # a damaged model file: a message, and no download
        import urllib.request
        old, real = os.environ.get("XDG_CACHE_HOME"), urllib.request.urlopen
        os.environ["XDG_CACHE_HOME"], asked = d, []
        urllib.request.urlopen = lambda *a, **k: asked.append(a) or (_ for _ in ()).throw(OSError("no network in this test"))
        try:
            os.makedirs(os.path.join(d, "whisper"))
            with open(whisper_file("tiny.en"), "wb") as f:
                f.write(b"damaged")
            assert stops(load_whisper, "tiny.en") and stops(load_whisper, "base.en") and not asked
            assert whisper_file("turbo").endswith("large-v3-turbo.pt") and whisper_file("large").endswith("large-v3.pt")
        finally:
            urllib.request.urlopen = real
            os.environ.pop("XDG_CACHE_HOME") if old is None else os.environ.update(XDG_CACHE_HOME=old)
    assert align("a b c a b d".split(), "a b c a b x d".split()) == [(5, 5, 5, 6)]
    print("check_take selftest: every planted sound and word fault found; clean speech, natural word endings and misspelt names pass")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("takes", nargs="*")
    ap.add_argument("--script"), ap.add_argument("--whisper-model"), ap.add_argument("--confirm-model"), ap.add_argument("--json")
    ap.add_argument("--max-gap", type=float), ap.add_argument("--hard-words", default="")
    ap.add_argument("--no-words", action="store_true"), ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest_on(a.takes) if a.takes else selftest()
    if not a.takes or not (a.no_words or (a.script and a.whisper_model)):
        ap.error("give takes, and either --script with --whisper-model, or --no-words")
    if a.json and not os.path.isdir(os.path.dirname(os.path.abspath(a.json))):
        stop(f"check_take: the folder of {a.json} does not exist")
    try:
        sounds = [read_wav(p) for p in a.takes]
        script = "" if a.no_words else open(a.script, encoding="utf-8").read()
    except (OSError, ValueError) as e:
        stop(f"check_take: cannot use this file: {e}")
    if not a.no_words and not script.strip():
        stop(f"check_take: {a.script} is empty")
    if unspoken(script):
        stop(f"check_take: write these signs in {a.script} the way they are spoken, or leave them out: {' '.join(unspoken(script))}")
    pair = other_voice(sounds)
    if pair:
        print(f"WARNING: {a.takes[pair[0]]} and {a.takes[pair[1]]} sound like two voices, or one is damaged. Give takes of one voice "
              "and one text in a call; else level-step, pitch-step, extra-sound, short-hole and strange-sound mean nothing.", file=sys.stderr)
    model = None if a.no_words else load_whisper(a.whisper_model)
    confirm = functools.lru_cache(None)(lambda: load_whisper(a.confirm_model)) if a.confirm_model else None
    hard, report = [w for w in a.hard_words.split(",") if w.strip()], []
    for path, (x, sr), beside in zip(a.takes, sounds, compare(sounds)):
        hits, words = sound_hits(x, sr) + beside, []
        if a.max_gap:
            hits += gaps(x, sr, a.max_gap)
        if model:
            more, words = word_hits(x, sr, script, model, confirm, hard)
            hits += more
        else:
            hits += said_twice(x, sr)
        v = verdict(hits, bool(model))
        report.append({"take": path, "verdict": v, "seconds": round(len(x) / sr, 3), "hits": hits, "words": words, "reading": reading(x, sr, len(script.split()) or len(words) or 1)})
        print(v, path)
        for kind, s, e, why in sorted(hits, key=lambda h: h[1]):
            print(f"  {s:8.3f}-{e:.3f}  {'FAIL  ' if kind in FAIL else 'LISTEN'} {kind}: {why}")
    if a.json:
        json.dump(report, open(a.json, "w"), indent=1)
    got = {r["verdict"] for r in report}
    return 1 if "FAIL" in got else 3 if "LISTEN" in got else 0


if __name__ == "__main__":
    use_whisper_python()
    sys.exit(main())

#!/usr/bin/env python3
"""The start and end of every script word in a finished voice file, as plain JSON.

  word_times.py --script script.txt --whisper-model medium.en voice.wav --out words.json
  word_times.py --selftest
words.json: [{"word": "The", "start": 0.51, "end": 0.6}, ...], seconds, one entry for each script word, in order.
A word with "estimated": true shares one heard word with its neighbours ("twenty-five" heard as "25").
Whisper finds the words; where a word starts or ends at a pause, the time is moved to the sound itself.
Exit: 0 written, 1 the file does not say the script (nothing written), 2 bad input or setup.
"""
import argparse, json, os, re, subprocess, sys, tempfile

sys.dont_write_bytecode = True  # this folder is read-only once installed
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "voice-check", "scripts"))
import check_take as c  # noqa: E402

np = c.np
QUIET, PAUSE = -40, 0.09  # dB under speech level; seconds. A shorter gap is the closed part of a "t" or "k"


def pauses(x, sr, least=PAUSE):
    """[(start, end), ...] in seconds of every pause of at least `least` seconds."""
    hop, tick = c.grid(sr)
    e = np.sqrt((c.frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    level = c.db(e / np.percentile(e, 95))
    quiet = level < QUIET
    for a, b in c.runs(~quiet, 1):
        if b - a < 6 and a and b < len(quiet):
            quiet[a:b] = True  # a tick shorter than 30 ms inside a pause is not a word
    return [(a * tick, b * tick) for a, b in c.runs(quiet, int(least / tick))]


def snap(times, x, sr, first=()):
    """Move word edges that touch a pause to where the sound stops and starts. times: [[start, end], ...]; first: the
    numbers of the words that begin a sentence; None: move no word to the other side of a pause"""
    found, last = pauses(x, sr), None
    out = [list(t) for t in times]
    for i in range(len(out) + 1):
        lo = sum(times[i - 1]) / 2 if i else 0.0
        hi = sum(times[i]) / 2 if i < len(times) else len(x) / sr
        near = [p for p in found if p[0] < hi and p[1] > lo and (not i or p[0] > out[i - 1][0] or p == last and out[i - 1][0] < p[1])]  # one pause, one gap
        if near:
            a, b = max(near, key=lambda p: p[1] - p[0])
            if i and (a, b) == last:  # one pause on both sides: Whisper put the word into it. It goes after it, if there is room for its sound
                then = times[i][0] if i < len(times) else times[i - 1][1]
                if then - b > (0.05 if i - 1 in first else max(0.05, a - times[i - 1][0])):
                    out[i - 1] = [b, then]
                    continue
            last = None if first is None else (a, b)
            if i and a > times[i - 1][0]:
                out[i - 1][1] = a
            if i < len(out) and b < times[i][1] + 0.05:
                out[i][0] = b
    return out


def respell(script, words, hard):
    """Put the script's spelling where Whisper only misspelt what was said: "ockeffer" for "Okafor". Works by the place of
    each word, and keeps the rest of a word: the "'s" of "Okafor's"."""
    parts, touched = [c.normal(w[0]) for w in words], set()
    for kind, want, _, _, where, _ in c.differences(words, script, hard):
        if kind == "unclear-word":
            new = want if len(want) == len(where) else [" ".join(want)] + [""] * (len(where) - 1)
            for (n, k), part in zip(where, new):
                parts[n][k] = part
                touched.add(n)
    out = []
    for n, w in enumerate(words):
        text = " ".join(p for p in parts[n] if p) if n in touched else w[0]
        if text or n not in touched:
            out.append((text, *w[1:]))
        else:  # one script word was heard as several: the first of them lasts until the end of the last
            out[-1] = (*out[-1][:2], w[2], out[-1][3])
    return out


def spoken(script):
    """The words of a script that have a sound; a lone dash has none."""
    return [w for w in script.split() if any(ch.isalnum() for ch in w) or c.normal(w)]


def match(script, words, hard=()):
    """Give every script word its heard time. `hard`: names and terms that Whisper misspells.
    -> [{"word", "start", "end"}] or a list of what differs"""
    # "5 mm" stands in two words, and "mm" alone is a hum; the number of words stays the same
    units = lambda texts: re.sub(r"(?i)(?<=\d) mm\b", " millimeters", " ".join(texts)).split(" ")  # noqa: E731
    words = respell(script, [(t, *w[1:]) for t, w in zip(units([w[0] for w in words]), words)], hard)
    norm = lambda t: "".join(c.normal(t))  # noqa: E731
    either = lambda t: (norm(t), "".join(p for p in c.normal(t) if p not in c.FILLERS))  # noqa: E731  Whisper may leave out an "um"
    shown, i, j, out = spoken(script), 0, 0, []
    said = units(shown)
    while i < len(said):
        # the smallest group of script words that equals a group of heard words
        found = next(((m, n) for size in range(2, 16) for m in range(1, size) for n in [size - m]
                      if i + m <= len(said) and j + n <= len(words)
                      and norm(" ".join(w[0] for w in words[j:j + n])) in either(" ".join(said[i:i + m]))), None)
        if not found:
            return [], f"script {' '.join(said[i:i + 4])!r}, heard {' '.join(w[0] for w in words[j:j + 4])!r}"
        m, n = found
        a, b = words[j][1], words[j + n - 1][2]
        share = np.cumsum([0] + [len(w) for w in said[i:i + m]]) / sum(len(w) for w in said[i:i + m])
        for k in range(m):
            out.append({"word": shown[i + k], "start": a + (b - a) * share[k], "end": a + (b - a) * share[k + 1], **({"estimated": True} if m > 1 else {})})
        i, j = i + m, j + n
    return (out, "") if j == len(words) else ([], f"extra words at the end: {' '.join(w[0] for w in words[j:])!r}")


def word_times(x, sr, script, model, hard=()):
    out, wrong = match(script, c.transcribe(x, sr, model), hard)
    if out:
        first = [i for i, w in enumerate(out, 1) if w["word"].rstrip("\"'”’)]")[-1:] in tuple(".!?…")]
        heard = [(w["start"], w["end"]) for w in out]
        for kind in (first, None):  # when a moved word breaks the order, none is moved
            for w, (a, b) in zip(out, snap(heard, x, sr, kind)):
                w["start"], w["end"] = round(float(a), 3), round(float(max(b, a + 0.02)), 3)
            if all(p["start"] < q["start"] for p, q in zip(out, out[1:])):
                return out, wrong
        return [], "the word times are not in order"
    return out, wrong


def selftest():
    sr, rng = 24000, np.random.default_rng(1)
    gap = lambda s: rng.normal(0, 1e-4, int(s * sr))  # noqa: E731
    x = np.concatenate([gap(0.5), c.voice(sr, 0.6), gap(0.4), c.voice(sr, 0.5), gap(0.5)])
    # Whisper often lets a word swallow the pause before it; the true starts are 0.5 and 1.5
    got = snap([(0.3, 1.0), (1.05, 2.0)], x, sr)
    assert abs(got[0][0] - 0.5) < 0.03 and abs(got[1][0] - 1.5) < 0.03 and abs(got[1][1] - 2.0) < 0.03, got
    assert abs(got[0][1] - 1.1) < 0.03, got
    y = x.copy()
    y[int(1.3 * sr):int(1.31 * sr)] += 0.01
    assert abs(snap([(0.3, 1.0), (1.05, 2.0)], y, sr)[1][0] - 1.5) < 0.03
    # a word that Whisper puts into the pause at 1.1 to 1.5 goes after it, when there is more room for it there or it begins a sentence
    for start, first in ((1.05, ()), (0.8, [1]), (1.2, ())):
        got = snap([(0.5, start), (start, 1.45), (1.7, 2.0)], x, sr, first)
        assert np.allclose(got, [(0.5, 1.1), (1.5, 1.7), (1.7, 2.0)], atol=0.03), got
    for first in ((), [1]):  # no room after it: it was spoken before the pause, and Whisper only ends it late
        got = snap([(0.5, 0.8), (0.8, 1.45), (1.45, 2.0)], x, sr, first)
        assert np.allclose(got[1:], [(0.8, 1.1), (1.5, 2.0)], atol=0.03), got
    got = snap([(0.5, 1.0), (1.2, 1.4), (1.45, 2.0)], x, sr)  # no room at all: the next word begins in the pause too
    assert got[1][0] == 1.2 and abs(got[2][0] - 1.5) < 0.03, got
    # a first word that starts in the opening quiet must not hand the same edge to the second word
    got = snap([(0.0, 0.8), (0.8, 1.1), (1.5, 2.0)], x, sr)
    assert abs(got[0][0] - 0.5) < 0.03 and got[1][0] == 0.8, got
    with tempfile.TemporaryDirectory() as d:  # a wrong file is no wrong mix: exit 2, not 1
        text, sound = os.path.join(d, "s.txt"), os.path.join(d, "x.wav")
        with open(text, "w") as f:
            f.write("One.")
        for wav, out in ((sound, "w.json"), (text, "w.json"), (text, os.path.join("none", "w.json"))):
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "--script", text, "--whisper-model", "tiny.en", wav, "--out", os.path.join(d, out)], capture_output=True, text=True)
            assert r.returncode == 2 and "word_times: " in r.stderr and "Traceback" not in r.stderr, r
    try:
        import whisper.normalizers  # noqa: F401
    except ImportError:
        print("word_times selftest: edges snap to the sound; matching SKIPPED, no Whisper here")
        return 0
    w = lambda *t: [(s, n * 1.0, n + 1.0, 0.9) for n, s in enumerate(t)]  # noqa: E731
    class Late:  # a model that hears each word 0.2 s early, as Whisper does after a pause
        def __init__(self, at): self.at = at
        def transcribe(self, y, **k):
            return {"segments": [{"words": [{"word": " go", "start": t - 0.2, "end": t + 0.4, "probability": 0.9} for t in self.at]}]}
    for rate in (44100, 22050, 48000):  # 102 s: the times themselves, not only their order
        x, at = c.long_take(rate)
        out, wrong = word_times(x, rate, " ".join(["go"] * len(at)), Late(at))
        assert not wrong and max(abs(o["start"] - t) for o, t in zip(out, at)) <= 0.02 and max(abs(o["end"] - t - 0.5) for o, t in zip(out, at)) <= 0.02, (rate, wrong, out[-1:], at[-1])
    class Heard:  # a model that gives these times
        def __init__(self, text, *times): self.words = [{"word": " " + w, "start": a, "end": b, "probability": 0.9} for w, (a, b) in zip(text.split(), times)]
        def transcribe(self, y, **k): return {"segments": [{"words": self.words}]}
    x = np.concatenate([gap(0.5), c.voice(sr, 0.6), gap(0.4), c.voice(sr, 0.5), gap(0.5)])
    out, wrong = word_times(x, sr, "\u201cOne.\u201d Two three.", Heard("One. Two three.", (0.5, 0.8), (0.8, 1.45), (1.7, 2.0)))
    assert not wrong and abs(out[1]["start"] - 1.5) < 0.03, (out, wrong)  # it begins a sentence
    assert word_times(x, sr, "One two three four.", Heard("One two three four.", (0.5, 1.1), (1.1, 1.35), (1.35, 1.5), (1.5, 1.65)))[0]  # a move would break the order
    x = np.concatenate([gap(0.4), c.voice(sr, 0.6), gap(1), c.voice(sr, 0.2), c.voice(sr, 0.6), gap(0.5)])
    assert word_times(x, sr, "Below the crust.", Heard("Below the crust.", (0.4, 1.0), (1.7, 1.9), (1.95, 2.8)))[0]  # two words put into the pause
    out, _ = match("The whale (a mammal) swims & dives.", w("The", "whale,", "a", "mammal,", "swims", "and", "dives."))
    assert [o["start"] for o in out] == list(range(7)) and match("The whale (a mammal) swims.", w("The", "whale", "swims."))[1]
    assert len(match("Um, wait here.", w("Wait", "here."))[0]) == 3 and match("Wait here.", w("Um,", "wait", "here."))[1]
    for heard in (("5mm",), ("five", "millimeters"), ("5", "mm")):
        out, wrong = match("It is 5 mm long.", w("It", "is", *heard, "long."))
        assert [o["word"] for o in out] == ["It", "is", "5", "mm", "long."], (heard, out, wrong)
    out, _ = match("It has twenty-five birds - yes.", w("It", "has", "25", "birds", "yes."))
    assert [o["word"] for o in out] == ["It", "has", "twenty-five", "birds", "yes."] and out[3]["start"] == 3
    out, _ = match("About six thousand birds.", w("About", "6,000", "birds."))
    assert [o["start"] for o in out][::3] == [0, 2] and out[1]["estimated"] and 1 < out[2]["start"] < 2
    assert match("One two three.", w("One", "three."))[1] and match("One.", w("One", "two."))[1]
    out, _ = match("Dr. Okafor saw a hare run.", w("Dr.", "Oker", "fall", "saw", "a", "hair", "run."), ["Okafor", "hare"])
    assert [(o["word"], o["start"], o["end"]) for o in out][1:5:3] == [("Okafor", 1, 3), ("hare", 5, 6)] and len(out) == 6, out
    for script, heard, hard in (("Then Okafor's dog ran.", ("Then", "Ockeffer's", "dog", "ran."), "Okafor"), ("A hare-like animal ran.", ("A", "hair-like", "animal", "ran."), "hare"),
                                ("The Okafor-Smith house stood.", ("The", "Ockeffer-Smith", "house", "stood."), "Okafor")):
        out, wrong = match(script, w(*heard), [hard])
        assert not wrong and [(o["word"], o["start"]) for o in out] == [(s, n) for n, s in enumerate(script.split())], (script, out, wrong)
    for n in (0, 2):  # a word without length beside the name stays
        tight = w("saw", "Ockeffer", "run.")
        tight[n] = (tight[n][0], 1 if n == 0 else 2, 1 if n == 0 else 2, 0.9)
        assert [(o["word"], o["start"]) for o in match("saw Okafor run.", tight, ["Okafor"])[0]] == [("saw", tight[0][1]), ("Okafor", 1), ("run.", 2)]
    assert match("A hare ran.", w("A", "horse", "ran."), ["hare"])[1]  # listed, but another word: refused
    assert not match("O'Hare's plane ran.", w("Ohairs", "plane", "ran."), ["O'Hare's"])[1]
    assert match("A hare ran.", w("A", "hair", "ran."))[1]  # not listed: refused
    print("word_times selftest: edges snap to the sound, numbers match, a wrong word is refused")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wav", nargs="?"), ap.add_argument("--script"), ap.add_argument("--whisper-model"), ap.add_argument("--out")
    ap.add_argument("--hard-words", default="", help='"<name>, <term>": words of the script that Whisper misspells')
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not (a.wav and a.script and a.whisper_model and a.out):
        ap.error("give the wav, --script, --whisper-model and --out")
    if not os.path.isdir(os.path.dirname(os.path.abspath(a.out))):
        c.stop(f"word_times: the folder of {a.out} does not exist")
    try:
        x, sr = c.read_wav(a.wav)
        with open(a.script, encoding="utf-8") as f:
            script = f.read()
    except (OSError, ValueError) as e:
        c.stop(f"word_times: cannot use this file: {e}")
    if not spoken(script):
        c.stop(f"word_times: {a.script} holds no words")
    out, wrong = word_times(x, sr, script, c.load_whisper(a.whisper_model), [w for w in a.hard_words.split(",") if w.strip()])
    if wrong:
        print(f"word_times: the file does not say the script: {wrong}", file=sys.stderr)
        return 1
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"word_times: {len(out)} words, {out[0]['start']} to {out[-1]['end']} s")
    return 0


if __name__ == "__main__":
    c.use_whisper_python()
    sys.exit(main())

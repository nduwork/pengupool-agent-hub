#!/usr/bin/env python3
"""One runner from script to finished voice: takes, checks, retakes, joins, mastering, word times.

  voice_run.py status job.json       (prints the one next step; run it after every step)
  voice_run.py audition job.json     (a sample of every voice in "voices"; writes audition/<voice>.wav, all.wav and report.json)
  voice_run.py record job.json       (the whole script in "voice"; writes voice.wav, words.json and report.json)
  voice_run.py --selftest            (no engine, no Whisper; needs ffmpeg)
job.json: start from references/job.example.json, which holds every key and says what belongs there. "lines" is
[{"say": "One line of the script.", "after": 0.6, "new_passage": false}, ...]
"max_gap" is the longest silence a passage may contain, in seconds; "pace" the lowest and highest words per minute of the
finished file. May be left out: "hard_words", names and terms Whisper misspells, where a wrong word is then LISTEN;
"seconds", the shortest and longest finished file; "disclosure", copied into report.json. Only for Qwen3-TTS: "tone", the
instruction every take is read with; "pick", the takes a person chose, one for each passage,
in the words status gives: the name of the take and the start of its checksum, so that a choice fits only the sound that was heard.
"host" chooses the engine: an http address is Ollama, a full folder path is Qwen3-TTS in that folder.
"after" is the shortest pause after that line, in seconds. "new_passage": true starts a new request there.
Takes are kept under a name made of model, voice, text and tone, and used again: after a stop, or after a change that is not heard, such as
"loudness", "after" or "disclosure". So one "out" gives one reading; for another one, set another "out". Files are built as
part-<name> and put in place together, the report last.
Stars around a word (*word*) are removed before speaking. Paths in "out" are relative to job.json.
Exit: 0 done; 1 a passage or the finished file failed (report.json says where); 2 bad job, setup, a tool that failed, or Ollama not reachable; 3 done, but report.json
lists places a person must listen to; 4 to 10 as in ollama_tts.py and qwen_tts.py.
"""
import hashlib, io, json, math, os, re, shlex, shutil, subprocess, sys, tempfile, wave
from contextlib import redirect_stderr, redirect_stdout

sys.dont_write_bytecode = True  # this folder is read-only once installed
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("", "../../voice-check/scripts", "../../voice-mix/scripts"):
    sys.path.insert(0, os.path.join(HERE, d))
import check_take as c, ollama_tts, qwen_tts, word_times  # noqa: E401,E402

np = c.np
NUMBER = (int, float)
KEYS = {"host": str, "model": str, "whisper_model": str, "confirm_model": str, "takes": int, "max_takes": int, "loudness": NUMBER,
        "true_peak": NUMBER, "rate": int, "channels": int, "max_gap": NUMBER, "pace": list, "out": str, "lines": list}
EXTRA = {"voice": str, "voices": list, "sample_lines": int, "hard_words": list, "seconds": list, "disclosure": str, "tone": str, "pick": list}
LATER = ("loudness", "true_peak", "rate", "channels", "max_gap", "hard_words", "disclosure")  # what changes only the steps after the voice
SETUP = ("host", "takes", "max_takes", "whisper_model", "confirm_model")  # what matters only to a run that did not finish
LINE = {"say": str, "after": NUMBER, "new_passage": bool}
TONE = 10 ** (-66 / 20)  # room tone under everything, as a share of full scale before mastering
OTHER = ('{}/voice.wav is a finished recording of another text or voice, or its report is gone, and a new one would replace it. Set another folder in "out", then run status; '
         "the finished file stays")
STOPPED = "Stop. The last run ended with: {}. Tell the session, or the owner if it is about this machine. When that is solved, run: {}"
ANOTHER = 'For another reading of the same text, set another "out" in job.json and run status; this folder stays as it is'
CHOICES = "If the heard word sounds exactly like the script's word, list the script's word in hard_words; else choose another voice, or another word"
EDGE = 0.03  # seconds of quiet kept at both ends of a take
STILL = 0.08  # seconds without a sound over -30 dB that make a pause; the gaps inside words that run together are shorter


def passages(lines):
    out = []
    for n in lines:
        if not out or n.get("new_passage"):
            out.append([])
        out[-1].append({"say": " ".join(n["say"].replace("*", "").split()), "after": float(n.get("after", 0.5))})
    return out


def text_of(passage):
    return " ".join(n["say"] for n in passage)


def free(job):
    """Whether the engine is Qwen3-TTS. It reads freely: no two takes are alike, so none is measured against the others."""
    return not job["host"].strip().lower().startswith("http")


def ready_for(job, voice):
    (qwen_tts if free(job) else ollama_tts).check(job["host"], job["model"], voice)


def speaker(job, voice):
    if free(job):
        return lambda text, path: qwen_tts.speak(job["host"], job["model"], voice, text, path, job.get("tone", ""))
    return lambda text, path: ollama_tts.speak(job["host"], job["model"], voice, text, path)


def take_order(rows):
    """Takes from best to worst: fewest places to listen to, then the most typical pitch and pace."""
    rows = [r for r in rows if r["reading"]]
    if not rows:
        return []
    mid = {k: float(np.median([r["reading"][k] for r in rows])) for k in ("pitch_hz", "words_per_minute")}
    odd = lambda r: sum(abs(12 * np.log2(r["reading"][k] / mid[k])) for k in mid)  # noqa: E731
    return sorted((r for r in rows if r["verdict"] != "FAIL"), key=lambda r: (len(r["hits"]), odd(r)))


def stuck(rows, kinds=c.FAIL):
    """The script word that keeps failing at the same place -> "FAIL in 8 of 10 takes at this word: crust, heard as cross. ...", or nothing."""
    seen = {}
    for n, r in enumerate(rows):
        for kind, start, _, why in r["hits"]:
            word = re.match(r"""script (["'])(.+?)\1, heard (["'])(.*?)\3""", why) if kind in kinds else None
            if word:
                seen.setdefault(word[2], []).append((n, start / r["reading"]["seconds"], word[4]))
    for word, at in seen.items():
        mid = float(np.median([a for _, a, _ in at]))
        near = [(n, heard) for n, a, heard in at if abs(a - mid) < 0.1]
        count = len({n for n, _ in near})
        if count >= 4 and count >= 0.75 * len(rows):
            other = " or ".join(dict.fromkeys(heard or "nothing" for _, heard in near))
            return (f"FAIL in {count} of {len(rows)} takes at this word: {word}, heard as {other}. If the heard word sounds exactly like the script's word, "
                    "the voice is right: list the script's word in hard_words and run status. Else choose another voice, or another word")
    return ""


def best_take(text, name, speak, check, takes, limit, alike=True):
    """Voice the whole passage `takes` times, then again until one is clean, one word keeps failing or stays unclear (then only
    if a take is usable), or the limit is reached. A take that is there already is used again, so `name` must say the text and the voice."""
    rows = []
    while len(rows) < limit and (len(rows) < takes or not any(r["verdict"] == "PASS" for r in rows) and not stuck(rows) and not (take_order(rows) and stuck(rows, {"unclear-word"}))):
        path = f"{name}_take{len(rows) + 1}.wav"
        try:
            old = os.path.exists(path)
            if not old:
                speak(text, part(path))
                os.replace(part(path), path)
            x, sr = c.read_wav(path)
        except (SystemExit, ValueError) as e:
            if isinstance(e, SystemExit) and e.code != 8:
                raise
            hits = [("silent", 0, 0, f"no usable sound: {getattr(e, 'why', e)}")]
            rows.append({"take": os.path.basename(path), "verdict": "FAIL", "hits": hits, "alone": hits, "sound": None, "reading": None, "words": [], "path": path})
            print(f"  {rows[-1]['take']}: FAIL {hits[0][3]}", flush=True)
            continue
        hits, words = check(x, sr, text)
        rows.append({"take": os.path.basename(path), "verdict": c.verdict(hits), "hits": hits, "alone": hits, "sound": (x, sr), "reading": dict(c.reading(x, sr, len(text.split())), seconds=round(len(x) / sr, 3)), "words": words, "path": path})
        print(f"  {rows[-1]['take']}: {rows[-1]['verdict']} {[(h[0], h[1]) for h in hits] or ''}{' (kept from an earlier run)' if old else ''}", flush=True)
        if alike and len(rows) >= max(3, takes):  # enough to see what one take does and the others do not
            whole = [r for r in rows if r["sound"]]
            for r, beside in zip(whole, c.compare([r["sound"] for r in whole])):
                if [h[0] for h in beside] != [h[0] for h in r["hits"][len(r["alone"]):]]:
                    print(f"  {r['take']}, against the others: {[(h[0], h[1]) for h in beside] or 'clean'}", flush=True)
                r["hits"] = r["alone"] + beside
                r["verdict"] = c.verdict(r["hits"])
    order = take_order(rows)
    return (order[0] if order else None), rows


def quiet_runs(x, sr, least):
    hop, tick = c.grid(sr)
    e = np.sqrt((c.frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    return [(a * tick, b * tick) for a, b in c.runs(c.db(e / np.percentile(e, 95)) < -30, int(least / tick))]  # rumble and faint ticks stay under this, the burst of a "t" and creak do not


def no_rumble(x, sr):
    """What the rumble filter in master() leaves: 60 Hz, 12 dB per octave."""
    f = np.fft.rfftfreq(len(x), 1 / sr) / 60
    return np.fft.irfft(np.fft.rfft(x) * f ** 2 / np.sqrt(1 + f ** 4), len(x))


def widen(x, sr, passage, words, hard=()):
    """Make the pause after each line at least "after" long, by adding quiet inside the pause that is there."""
    count, cuts = 0, []
    for line in passage[:-1]:
        count += len(line["say"].split())
        cuts.append((count, line["after"]))
    times, wrong = word_times.match(text_of(passage), words, hard)
    if wrong:
        raise ValueError(wrong)
    # script words here are split on blanks; match() keeps only those with a sound, so count only these
    kept, n = [], 0
    for w in text_of(passage).split():
        n += bool(word_times.spoken(w))
        kept.append(n)
    y = no_rumble(x, sr)  # the pause is measured as in the finished file; from the last line to the first, so its places stay right
    still = quiet_runs(y, sr, STILL)
    for count, after in reversed(cuts):
        i = kept[count - 1]
        lo, hi = (times[i - 1]["start"] + times[i - 1]["end"]) / 2, (times[i]["start"] + times[i]["end"]) / 2
        near = []
        for a, b in word_times.pauses(y, sr, 0.05):
            parts = [(min(b, d) - max(a, s), (min(b, d) + max(a, s)) / 2) for s, d in still if s < b and d > a]
            if a < hi and b > lo and parts and max(parts)[0] > STILL - 0.001:  # short gaps in a "t" or in creak add up, but none of them is a pause
                near.append((b - a, max(parts)[1]))
        if not near:
            print(f"  no pause after line ending {passage and times[i - 1]['word']!r}: left as spoken")
            continue
        long, middle = max(near)
        more = int((after - long) * sr)
        if more > 0:
            m = int(middle * sr)  # of the longest still part: not inside a tick or the end of a word
            x = np.concatenate([x[:m], np.full(more, x[m]), x[m:]])  # held, not zero: a step in the rumble would click
    return x


def join(takes, sr, lead=0.5, tail=1.0):
    """takes: [(samples, pause after)]. One level, faded edges in quiet, one room tone under everything.
    -> the sound, and the seconds where a take starts or ends"""
    out, seams = [np.zeros(int(lead * sr))], []
    for x, after in takes:
        loud = np.flatnonzero(np.abs(x) > 0.004)
        x = x[max(0, loud[0] - int(EDGE * sr)):loud[-1] + int(EDGE * sr)].copy()
        hop = int(0.4 * sr)
        block = (c.frames(np.pad(x, (0, hop)), hop, hop // 4) ** 2).mean(1)
        x *= 0.08 / np.sqrt(block[block > block.max() / 100].mean())
        n = int(0.01 * sr)
        ramp = np.sin(np.linspace(0, math.tau / 4, n))
        x[:n] *= ramp
        x[-n:] *= ramp[::-1]
        start = sum(map(len, out)) / sr
        seams += [start, start + len(x) / sr]
        out += [x, np.zeros(max(0, int(after * sr) - 2 * int(EDGE * sr)))]
    y = np.concatenate(out[:-1] + [np.zeros(int(tail * sr))])
    noise = np.random.default_rng(7).normal(0, 1, len(y))
    tone = np.convolve(noise, np.hanning(24) / np.hanning(24).sum(), "same")  # soft, no hiss
    return y + tone / tone.std() * TONE, seams


def join_faults(y, sr, seams):
    """What joining broke. A click elsewhere was in the take already, where it is a place to listen to."""
    return [h for h in c.sound_hits(y, sr) if h[0] in ("dropout", "clipping", "cut-start", "cut-end") or h[0] == "click" and any(abs(h[1] - s) < 0.05 for s in seams)]


def save(x, sr, path):
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, sr, 0, "NONE", ""))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def measure(path):
    """-> (loudness in LUFS, true peak in dBTP) of a file."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    end = r[r.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", end)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", end)[1])


def master(x, sr, job, path):
    """Rumble filter, plain gain and a peak limiter; then the finished file is measured."""
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "raw.wav")
        save(x, sr, raw)
        gain = job["loudness"] - measure(raw)[0]
        limit = 10 ** ((job["true_peak"] - 0.6) / 20)
        for _ in range(8):
            chain = f"highpass=f=60,volume={gain:.2f}dB,aresample=192000,alimiter=limit={limit:.4f}:level=0:attack=2:release=60,aresample={job['rate']}"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", chain, "-ac", str(job["channels"]), "-c:a", "pcm_s16le", path], check=True)
            loud, peak = measure(path)
            if abs(loud - job["loudness"]) <= 0.2:
                break
            gain += job["loudness"] - loud
    return {"loudness_lufs": loud, "true_peak_dbtp": peak, "ok": abs(loud - job["loudness"]) <= 0.5 and peak <= job["true_peak"]}


def unfit(job):
    """What this machine lacks for this job, or nothing."""
    if not shutil.which("ffmpeg"):
        return "ffmpeg is not installed"
    return c.whisper_fault(job["whisper_model"]) or c.whisper_fault(job["confirm_model"])


def tools(job):
    lacks = unfit(job)  # both models now: the second is loaded only when the first hears a fault
    if lacks:
        c.stop(lacks)
    first = c.load_whisper(job["whisper_model"])
    second = []

    def confirm():
        if not second:
            second.append(c.load_whisper(job["confirm_model"]))
        return second[0]

    def check(x, sr, text):
        hits, words = c.word_hits(x, sr, text, first, confirm, job.get("hard_words", []))
        return c.sound_hits(x, sr) + c.gaps(x, sr, job["max_gap"]) + hits, words
    return check, (confirm, lambda: first)


def strip(row):
    return {k: v for k, v in row.items() if k not in ("words", "path", "alone", "sound")} if row else None


def mark(job, command):
    """What a report was made from. "sound": what is heard; "later": what the steps after the voice use; "setup": the rest."""
    voiced = passages(job["lines"]) if command == "record" else sample(job)
    extra = lambda k: [job[k]] if job.get(k) else []  # noqa: E731  (without it the mark is the one of older reports)
    parts = {"sound": [job["model"], job["voice"] if command == "record" else "", [text_of(p) for p in voiced]] + extra("tone"),
             "later": [[job.get(k) or None for k in LATER], [[n["after"] for n in p] for p in voiced]] + extra("pick"), "setup": [job[k] for k in SETUP]}
    return {k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16] for k, v in parts.items()}


def sample(job):
    """The first lines as one passage, for the audition."""
    return passages([dict(n, new_passage=False) for n in job["lines"][:job.get("sample_lines", 4)]])


def part(path):
    """The name of a file while it is being made."""
    return os.path.join(os.path.dirname(path), "part-" + os.path.basename(path))


def write(value, path):
    with open(part(path), "w", encoding="utf-8") as f:
        json.dump(value, f, indent=1, ensure_ascii=False)
    os.replace(part(path), path)


def finger(path):
    """The first letters of the file's checksum, or None when there is no such file."""
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def aside(path):
    """Not ours to throw away: keep it under a name with its checksum."""
    to = os.path.join(os.path.dirname(path), f"{finger(path)}-{os.path.basename(path)}")
    os.replace(path, to)
    print(f"  {path} is not from the last finished run: kept as {to}")


def file_report(report, out):
    path = os.path.join(out, "report.json")
    if os.path.exists(path) and read_report(out) is None:
        aside(path)
    write(report, path)


def kept(out):
    """Whether this folder holds a finished voice.wav. One without a readable report counts as finished."""
    report = read_report(out)
    return os.path.exists(os.path.join(out, "voice.wav")) and (report is None or report.get("finished", True))


def key(job, voice, text):
    return hashlib.sha256(json.dumps([job["model"], voice, text] + ([job["tone"]] if job.get("tone") else [])).encode()).hexdigest()[:8]


def guarded(work, report, out):
    """Run it. A failure of the engine or of this machine goes into the report, so that status can tell it."""
    try:
        return work()
    except (SystemExit, OSError, ValueError, subprocess.CalledProcessError) as e:
        report["stopped"] = True
        code = e.code if isinstance(e, SystemExit) and e.code != 3 else 2  # 3 means LISTEN here, and "not reachable" in ollama_tts.py
        return finish(report, out, code, getattr(e, "why", None) or f"{type(e).__name__}: {e}")


def record(job, speak=None, check=None, models=()):
    out, before, finished = job["out"], last(job["out"], job, "record"), kept(job["out"])
    if finished and not before:
        c.stop(f"voice_run: {OTHER.format(out)}")
    report = {"job": mark(job, "record"), "finished": finished, "voice": job["voice"], "passages": [], "listen": [], "ask": []}
    os.makedirs(os.path.join(out, "takes"), exist_ok=True)
    if not finished:
        file_report(report, out)  # a voice.wav beside this one is not finished

    def work():
        nonlocal speak, check, models
        if speak is None:
            check, models = tools(job)
            ready_for(job, job["voice"])
            speak = speaker(job, job["voice"])
        return record_parts(job, report, before if finished else None, speak, check, models)
    return guarded(work, report, out)


def record_parts(job, report, before, speak, check, models):
    """`before`: the report of the finished recording in this folder; its reading is kept."""
    out, made, parts = job["out"], [], passages(job["lines"])

    def gone(text, path):
        raise ValueError("this take is gone")

    def no_way(why):
        report["ask"].append(why + (". voice.wav is as it was. Take the change in job.json back, or record again into another \"out\"" if before else ""))
        return finish(report, out, 1, report["ask"][-1])
    for n, p in enumerate(parts, 1):
        print(f"passage {n} of {len(parts)}", flush=True)
        was = before["passages"][n - 1] if before else None
        takes, limit, say = (was["tried"], was["tried"], gone) if was else (job["takes"], job["max_takes"], speak)
        best, rows = best_take(text_of(p), os.path.join(out, "takes", f"p{n:02d}_{key(job, job['voice'], text_of(p))}"), say, check, takes, limit, not free(job))
        usable = take_order(rows)
        name = lambda r: f"{r['take'][:-4]}-{finger(r['path'])[:8]}"  # noqa: E731
        picked = [r for r in usable if name(r) in job.get("pick", [])]
        choices = {"usable": sorted(map(name, usable)), "chosen": len(picked) == 1} if free(job) else {}
        if len(picked) != 1:
            picked = [r for r in usable if not was or r["take"] == was["used"]]
        usable = picked
        report["passages"].append({"passage": n, "text": text_of(p), "used": best and best["take"], "tried": len(rows), "takes": [strip(r) for r in rows], **choices})
        again = stuck(rows)
        if again:
            report["ask"].append(f"passage {n}: {again}")
        if not usable and was:
            return no_way(f"passage {n}: the take used in the finished recording is gone or does not fit the changed job.json")
        if not best:
            return finish(report, out, 1, f"passage {n}: {again or f'all {len(rows)} takes failed; see report.json'}")
        for best in usable:  # the best take whose words can be placed in time
            x, sr = c.read_wav(best["path"])
            try:
                made.append((widen(x, sr, p, best["words"], job.get("hard_words", [])), p[-1]["after"]))
                break
            except ValueError as e:
                wrong = e
        else:
            return no_way(f"passage {n}: no usable take got word times ({wrong}). {CHOICES}")
        report["passages"][-1]["used"] = best["take"]
        report["listen"] += [{"file": best["take"], "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in best["hits"]]
    y, seams = join(made, sr)
    joined = join_faults(y, sr, seams)
    final = part(os.path.join(out, "voice.wav"))
    report["master"] = master(y, sr, job, final)
    report["joins"] = joined
    if joined or not report["master"]["ok"]:
        return finish(report, out, 1, f"the joined file, part-voice.wav, failed: {joined or report['master']}")
    fx, fsr = c.read_wav(final)
    report["listen"] += heard("voice.wav", fx, fsr)
    if models:
        for model in models:
            words, wrong = word_times.word_times(fx, fsr, " ".join(text_of(p) for p in parts), model(), job.get("hard_words", []))
            if not wrong:
                break
        else:
            return no_way(f"the joined file, part-voice.wav, got no word times ({wrong}). {CHOICES}")
        with open(part(os.path.join(out, "words.json")), "w", encoding="utf-8") as f:
            json.dump(words, f, indent=1, ensure_ascii=False)
        report["listen"] += no_pause([n for p in parts for n in p], words)
    report["seconds"] = round(len(fx) / fsr, 3)
    report["words_per_minute"] = c.reading(fx, fsr, sum(len(text_of(p).split()) for p in parts))["words_per_minute"]
    report["disclosure"], report["finished"] = job.get("disclosure", ""), True
    off, names = outside(job, report), ["voice.wav"] + ["words.json"] * bool(models)
    if off:
        return finish(report, out, 1, f"every take used is good, but the finished file misses the session's limits: {off}", names)
    return finish(report, out, 3 if report["listen"] else 0, "; ".join([f"voice.wav, {report['seconds']} s, {report['master']}"] + report["ask"] + ["a person picks the takes; status names them"] * unchosen(report)), names)


def outside(job, report):
    """The session's limits that the finished file does not meet, in words."""
    out = [f"{report[k]} {unit}, wanted {job[key][0]} to {job[key][1]}" for key, k, unit in
           (("pace", "words_per_minute", "words per minute"), ("seconds", "seconds", "seconds")) if key in job and not job[key][0] <= report[k] <= job[key][1]]
    return "; ".join(out)


def no_pause(lines, words):
    """The lines whose first word has no pause before it in words.json: a picture that is cut there would come at a wrong time."""
    at, out = 0, []
    for line, _ in zip(lines, lines[1:]):
        at += len(word_times.spoken(line["say"]))
        word, gap = words[at], words[at]["start"] - words[at - 1]["end"]
        if gap < line["after"] - 0.1:
            out.append({"file": "voice.wav", "start": word["start"], "why": f"word-time: {word['word']!r} begins a line, but in words.json it comes {gap:.2f} s after the word before it and not {line['after']} s: its time is wrong, or the voice ran the lines together"})
    return out


def heard(name, x, sr):
    """What the sound check says about a finished file: mastering can bring out what a raw take hid."""
    return [{"file": name, "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in c.sound_hits(x, sr)]


def finish(report, out, code, say, names=()):
    """Put the new files in place, then the report that knows their checksums. A failed change leaves a finished set as it was,
    and only adds to its report why the change was refused."""
    report["result"], report["exit"] = say, code
    old = read_report(out) or {}
    if names:
        report["files"] = {n: finger(part(os.path.join(out, n))) for n in names}
        for n in names:
            path = os.path.join(out, n)
            there = finger(path)
            if there and there not in (old.get("files", {}).get(n), report["files"][n]):
                aside(path)  # somebody made or changed it
            os.replace(part(path), path)
    file_report({**old, "refused": report} if report.get("finished") and not names else report, out)
    print(say)
    for n in report["listen"]:
        print(f"  LISTEN {n['file']} at {n['start']:.2f} s: {n['why']}")
    return code


def audition(job, speak=None, check=None):
    """The same lines in every voice. Each sample must pass the checks; all.wav says each voice's name first."""
    out = os.path.join(job["out"], "audition")
    os.makedirs(out, exist_ok=True)
    report = {"job": mark(job, "audition"), "voices": [], "listen": []}
    return guarded(lambda: audition_voices(job, report, speak, check or tools(job)[0]), report, out)


def audition_voices(job, report, engine, check):
    out, p, reel, names = os.path.join(job["out"], "audition"), sample(job)[0], [], []
    for n, v in enumerate(job["voices"], 1):
        print(v, flush=True)
        slug = re.sub(r"\W+", "-", v)  # not enough to tell "a b" from "a-b"; the key does
        speak = engine or speaker(job, v)
        best, rows = best_take(text_of(p), os.path.join(out, f"{slug}_{key(job, v, text_of(p))}"), speak, check, job["takes"], job["max_takes"], not free(job))
        row = {"voice": v, "takes": [r["take"] for r in rows], "used": best and best["take"], "tried": len(rows), "failed": sum(r["verdict"] == "FAIL" for r in rows), "same_word": stuck(rows), "listen": sum(r["verdict"] == "LISTEN" for r in rows), "reading": best and best["reading"]}
        report["voices"].append(row)
        if row["same_word"]:
            print(f"  {row['same_word']}")
        if not best:
            continue
        x, sr = c.read_wav(best["path"])
        y, _ = join([(x, 0)], sr, 0.3, 0.5)
        names.append(f"{n}-{slug}.wav")
        row["master"] = master(y, sr, job, part(os.path.join(out, names[-1])))
        report["listen"] += [{"file": best["take"], "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in best["hits"]]
        report["listen"] += heard(names[-1], *c.read_wav(part(os.path.join(out, names[-1]))))
        intro = f"Voice {n}. This is {v}."
        name, _ = best_take(intro, os.path.join(out, f"{slug}_name_{key(job, v, intro)}"), speak, lambda x, sr, t: (c.sound_hits(x, sr), []), 1, 5)
        reel += ([(c.read_wav(name["path"])[0], 0.8)] if name else []) + [(x, 1.5)]
        if not name:
            report["listen"].append({"file": "all.wav", "start": 0, "why": f"sample {n}, {v}, comes without its spoken name"})
    if reel:
        names.append("all.wav")
        report["reel"] = master(join(reel, sr)[0], sr, job, part(os.path.join(out, "all.wav")))
    bad = [r["voice"] for r in report["voices"] if not r["used"]]
    return finish(report, out, 1 if bad else 3 if report["listen"] else 0, f"{len(report['voices']) - len(bad)} voices sampled; no clean take from {bad}" if bad else f"{len(report['voices'])} voices in all.wav", names)


def wrong_keys(job, command):
    """Every missing, misspelt or wrong value in job.json, one line each."""
    if not isinstance(job, dict):
        return ["the file must hold one {...} object"]
    if job.get("voice") and command != "audition":  # these two are only for choosing a voice
        job = {k: v for k, v in job.items() if k not in ("voices", "sample_lines")}
    kind = lambda t: "a number" if t is NUMBER else {str: "text", int: "a whole number", list: "a list", bool: "true or false"}[t]  # noqa: E731
    fits = lambda v, t: isinstance(v, t) and (t is bool or not isinstance(v, bool))  # noqa: E731
    out = [f'"{k}" is missing; it is {kind(t)}' for k, t in KEYS.items() if k not in job]
    open_ = lambda v: isinstance(v, str) and "<" in v  # noqa: E731
    for k, v in job.items():
        t = KEYS.get(k) or EXTRA.get(k)
        if not t:
            out.append(f'"{k}" is not a known key')
        elif any(map(open_, v if isinstance(v, list) else [v])):
            out.append(f'"{k}" still holds a placeholder: {json.dumps(v)}')
        elif not fits(v, t):
            out.append(f'"{k}" must be {kind(t)}, not {json.dumps(v)}')
        elif v in ("", []) and k not in ("voice", "hard_words", "disclosure", "tone", "pick"):
            out.append(f'"{k}" is empty')
    if out:
        return out + line_faults(job, fits, kind)
    out = line_faults(job, fits, kind)
    if free(job) and not os.path.isabs(job["host"]):
        out.append('"host" must be the http address of Ollama, or the full path of the folder with Qwen3-TTS')
    out += [f'"{k}" is only for Qwen3-TTS; take it out for an Ollama speech model' for k in ("tone", "pick") if job.get(k) and not free(job)]
    out += ['"takes" must be 1 or more, and "max_takes" not below it'] if not 1 <= job["takes"] <= job["max_takes"] else []
    out += ['"loudness" is in LUFS, between -40 and -5'] if not -40 <= job["loudness"] <= -5 else []
    out += ['"true_peak" is in dBTP, between -10 and 0'] if not -10 <= job["true_peak"] <= 0 else []
    out += ['"rate" is in Hz, between 16000 and 96000'] if not 16000 <= job["rate"] <= 96000 else []
    out += ['"channels" is 1 or 2'] if job["channels"] not in (1, 2) else []
    out += ['"max_gap" is in seconds, more than 0'] if job["max_gap"] <= 0 else []
    out += [f'"{k}" must be two numbers, the lowest and the highest' for k in ("pace", "seconds")
            if k in job and not (len(job[k]) == 2 and all(fits(v, NUMBER) for v in job[k]) and 0 <= job[k][0] <= job[k][1])]
    out += [f'"{k}" must be a list of texts' for k in ("hard_words", "voices", "pick") if not all(isinstance(w, str) for w in job.get(k, []))]
    out += ['"sample_lines" must be 1 or more'] if job.get("sample_lines", 4) < 1 else []
    out += [f'passage {n} has {len(text_of(p))} characters; the engine takes {ollama_tts.MAX_CHARS}: set "new_passage" at a line inside it'
            for n, p in enumerate([] if line_faults(job, fits, kind) else passages(job["lines"]), 1) if len(text_of(p)) > ollama_tts.MAX_CHARS]
    out += [f'line {n}: "after" is longer than "max_gap"' for n, (line, then) in enumerate(zip(job["lines"], job["lines"][1:]), 1)
            if not line_faults(job, fits, kind) and line.get("after", 0.5) > job["max_gap"] and not then.get("new_passage")]
    out += ['"voice" is empty: the session names it after the audition'] if command == "record" and not job.get("voice") else []
    out += ['"voices" is missing: list the voices to audition'] if command == "audition" and not job.get("voices") else []
    return out


def line_faults(job, fits, kind):
    out = []
    for n, line in enumerate(job["lines"] if isinstance(job.get("lines"), list) else [], 1):
        if not isinstance(line, dict):
            out.append(f"line {n} must be an object with \"say\"")
            continue
        if not any(ch.isalnum() for ch in str(line.get("say", ""))):
            out.append(f'line {n}: "say" is missing or holds no word')
        out += [f'line {n}: write "{sign}" the way it is spoken, or leave it out' for sign in c.unspoken(str(line.get("say", "")))]
        for k, v in line.items():
            if isinstance(v, str) and re.fullmatch(r"<.*>", v.strip()):
                out.append(f'line {n}: "{k}" still holds a placeholder: {v}')
            elif k not in LINE:
                out.append(f'line {n}: "{k}" is not a known key')
            elif not fits(v, LINE[k]) or (k == "after" and v < 0):
                out.append(f'line {n}: "{k}" must be {kind(LINE[k])}{", 0 or more" if k == "after" else ""}')
    return out


def read_job(path, command):
    """-> (job, [what is wrong])"""
    try:
        with open(path, encoding="utf-8") as f:
            job = json.load(f, parse_constant=lambda v: v)  # NaN becomes text, which no number key takes
    except OSError:
        return None, [f"cannot open {path}"]
    except ValueError as e:
        return None, [f"not valid JSON: {e}"]
    wrong = wrong_keys(job, command)
    if not wrong:
        job["out"] = os.path.join(os.path.dirname(os.path.abspath(path)), job["out"])
    return job, wrong


def load(path, command):
    job, wrong = read_job(path, command)
    if wrong:
        c.stop("voice_run: fix job.json; ask the session for a value you do not have, do not guess\n  " + "\n  ".join(wrong))
    return job


def read_report(out):
    """The report in this folder, or None."""
    try:
        with open(os.path.join(out, "report.json"), encoding="utf-8") as f:
            report = json.load(f)
    except (OSError, ValueError):
        return None
    return report if isinstance(report, dict) and isinstance(report.get("job"), dict) and "sound" in report["job"] else None


def last(out, job, command):
    """The report of an earlier run, if it has the same words in the same voice."""
    report = read_report(out)
    return report if report and report["job"].get("sound") == mark(job, command)["sound"] else None


def outdated(report, job, command, out):
    """Whether this run must be done again: job.json changed in a way that matters, or the files are not those of the report."""
    now = mark(job, command)
    done = report.get("finished") if command == "record" else report.get("exit") in (0, 3)
    if any(finger(os.path.join(out, n)) != was for n, was in report.get("files", {}).items()):
        return True
    return report["job"].get("later") != now["later"] or not done and report["job"].get("setup") != now["setup"]


def unchosen(report):
    return any(p.get("chosen") is False for p in report.get("passages", []))


def usable_takes(job, done, before):
    """What status adds to whatever it says about a recording by Qwen3-TTS: every take a person may choose."""
    rows = done.get("passages", [])
    rows = rows + before.get("passages", [])[len(rows):]  # a refused change stops at its passage
    if not any(p.get("usable") for p in rows):
        return ""
    used = {p["passage"]: p["used"] for p in before["passages"]} if before.get("finished") else {}  # what is in voice.wav, also after a refused change
    tell = [f"passage {p['passage']}{'' if p['chosen'] else ', not chosen yet'}: " + ", ".join(n + " (used)" * (f"{n[:-9]}.wav" == used.get(p["passage"])) for n in p["usable"] or ["none"]) for p in rows if "usable" in p]
    tell = f"\nThe usable takes, in {os.path.join(job['out'], 'takes')}: {'; '.join(tell)}."
    if any(p.get("usable") == [] for p in rows):  # no choice helps before that passage has a take
        return tell
    return tell + ' To choose, write one of these names for each passage into "pick", also where the used one stays, and run status.'


def next_step(path, ready=None):
    """The one next step, in words."""
    me, file = f"python3 {shlex.quote(os.path.relpath(os.path.abspath(__file__)))}", shlex.quote(path)
    if not os.path.exists(path):
        return f"Copy {os.path.relpath(os.path.join(HERE, '../references/job.example.json'))} to {path} and fill in the session's values."
    job, wrong = read_job(path, "status")
    if wrong:
        return "Fix job.json; ask the session for a value you do not have:\n  " + "\n  ".join(wrong)
    missing = (ready or not_ready)(job)
    if missing:
        return f"Stop and tell the owner; install nothing: {missing}"
    if not job.get("voice"):
        done = last(os.path.join(job["out"], "audition"), job, "audition")
        if not job.get("voices"):
            return 'List the voices to audition in "voices" in job.json.'
        if not done or outdated(done, job, "audition", os.path.join(job["out"], "audition")):
            return f"Run: {me} audition {file}"
        if done.get("stopped"):
            return STOPPED.format(done["result"].rstrip(". "), f"{me} audition {file}")
        sampled = {r["voice"]: r["used"] for r in done["voices"]}
        bad = [v for v in job["voices"] if v in sampled and not sampled[v]]
        if {v for v in sampled if sampled[v]} != set(job["voices"]) - set(bad):
            return f"Run: {me} audition {file}"
        if bad:
            return f'Audition: {done["result"]}. Take the voices without a clean take out of "voices".'
        return f'Send {os.path.join(job["out"], "audition", "all.wav")} to the session{listen(done)}. Wait for its choice, then write that name into "voice". Do not choose it yourself.'
    done = before = last(job["out"], job, "record")
    if not done and kept(job["out"]):
        return OTHER.format(job["out"]) + "."
    if done and done.get("refused", {}).get("job") == mark(job, "record"):
        done = done["refused"]  # this change was tried on the finished recording, and failed
    elif not done or outdated(done, job, "record", job["out"]):
        return f"Run: {me} record {file}"
    if "exit" not in done:
        return f"Run: {me} record {file} (the last run was cut off; its takes are used again. If it ends with an error, tell the owner what it printed)"
    if done.get("stopped"):
        return STOPPED.format(done["result"].rstrip(". "), f"{me} record {file}")
    return after_record(job, done) + usable_takes(job, done, before)


def after_record(job, done):
    off = outside(job, done) if "words_per_minute" in done else ""
    if off:
        why, more = ("the session first chooses among the takes that are there", ', another take in "pick", another "tone" in another "out"') if free(job) else ("the engine has no speed control, so a new take reads at about the same pace", "")
        return (f"Stop; do not record again: {why}. Send {os.path.join(job['out'], 'voice.wav')} "
                f"to the session and tell it the measured value: {off}. Ask: accept it (then write the wider limit into job.json and run status), other pauses in \"after\"{more}, or another voice?")
    if done["exit"] == 1 and "words_per_minute" not in done:
        if done.get("ask"):
            return f"Stop; do not record again. Tell the session and ask which it wants: {'; '.join(done['ask'])}."
        return f"Follow voice-repair. {done['result']}. {ANOTHER}, or raise \"max_takes\"."
    files = ", ".join(os.path.join(job["out"], f) for f in ("voice.wav", "words.json", "report.json"))
    if unchosen(done):
        return (f"Send {files} and the usable takes to the session{listen(done)}. Tell it: {'; '.join(done['ask'] + ['this engine reads differently each time, so a person hears the usable takes and picks one for each passage'])}. "
                f"Wait for its answer. {ANOTHER}.")
    if done.get("ask"):
        return f"Send {files} to the session{listen(done)}. Tell it: {'; '.join(done['ask'])}; or keep the take that was used. Wait for its answer. {ANOTHER}."
    if done["listen"]:
        return f"Send {files} to the session{listen(done)}. It is not finished until a person has heard those places. If one is refused: {ANOTHER[0].lower() + ANOTHER[1:]}."
    return f"Finished. Hand over {files}."


def listen(report):
    return " with the places to listen to: " + "; ".join(f"{n['file']} at {n['start']:.2f} s" for n in report["listen"]) if report["listen"] else ""


def not_ready(job):
    """What the machine or the engine lacks for this job, or nothing."""
    lacks = unfit(job)
    if lacks:
        return lacks
    try:
        ready_for(job, job.get("voice") or None)
    except SystemExit as e:
        return e.why
    return ""


def kept_selftest(d, job, check, sr):
    """What a second run keeps: takes, a finished voice.wav, and the message of an engine that stopped."""
    path, calls, ok = os.path.join(d, "job.json"), [], lambda job: ""
    quiet = np.random.default_rng(1).normal(0, 1e-4, sr // 4)

    def speak(text, to):
        calls.append(to)  # each take a little different, as with a real engine
        save(np.r_[quiet, np.concatenate([np.r_[c.voice(sr, 0.35 * len(p.split()), 120 + len(calls)), quiet] for p in text.split(". ")])], sr, to)

    def run(command=record, speak=speak, check=check, **new):
        job.update(new)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(job, f)
        n = len(calls)
        code = command(load(path, command.__name__), speak, check)
        return code, len(calls) - n

    def step(**new):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({**job, **new}, f)
        return next_step(path, ok)

    def report(out="o"):
        with open(os.path.join(d, out, "report.json"), encoding="utf-8") as f:
            return json.load(f)

    def sound(name="o/voice.wav"):
        with open(os.path.join(d, name), "rb") as f:
            return f.read()
    lines = [{"say": "One two three. Four five."}, {"say": "Six.", "new_passage": True}]
    job = dict(job, voice="Ann", voices=["Ann"], takes=2, max_takes=2, pace=[1, 999], out="o", lines=lines)

    def fails(code, at):
        def engine(text, to):
            if len(calls) >= at:
                ollama_tts.die(code, f"engine message {code}")
            speak(text, to)
        return engine
    told, sys.stderr = sys.stderr, io.StringIO()
    try:
        for code in (9, 7, 10):  # passage 1 is voiced once, though the engine stops at passage 2 three times
            assert run(speak=fails(code, 2)) == (code, 2 if code == 9 else 0) and f"engine message {code}" in step(), step()
    finally:
        sys.stderr = told
    printed = io.StringIO()
    with redirect_stdout(printed):
        again = run()[1]
    assert again == 2 and printed.getvalue().count("(kept from an earlier run)") == 2 and step().startswith(("Finished", "Send ")), step()
    used = [p["used"] for p in report()["passages"]]
    for new in ({"host": "http://localhost:2"}, {"max_takes": 5}, {"takes": 1}, {"confirm_model": "base.en"}):
        assert step(**new).startswith(("Finished", "Send ")), new  # nothing that is heard has changed
    for new in ({"disclosure": "A made voice."}, {"loudness": -20}, {"lines": [dict(lines[0], after=1.0), lines[1]]}):
        assert " record " in step(**new) and run(**new)[1] == 0 and [p["used"] for p in report()["passages"]] == used, new
        assert step().startswith(("Finished", "Send ")) and report()["disclosure"] == "A made voice.", step()
    first = sound()
    broken = lambda x, sr_, t: ([("long-gap", 0, 0, "")], check(x, sr_, t)[1])  # noqa: E731
    assert run(check=broken, max_gap=0.6) == (1, 0) and sound() == first and "voice.wav is as it was" in step()  # no new take, no other reading
    assert step(max_gap=1.5).startswith(("Finished", "Send "))  # the change taken back: the finished set is still there
    assert run(max_gap=1.5)[1] == 0 and [p["used"] for p in report()["passages"]] == used and step().startswith(("Finished", "Send "))
    os.rename(os.path.join(d, "o", "takes", used[1]), os.path.join(d, "away.wav"))
    assert run(loudness=-17) == (1, 0) and sound() == first  # its take is gone: not voiced again unasked
    os.rename(os.path.join(d, "away.wav"), os.path.join(d, "o", "takes", used[1]))
    for new in ({"voice": "Ben"}, {"lines": [{"say": "One two."}]}):
        assert "Set another folder" in step(**new) and c.stops(record, load(path, "record"), speak, check) and sound() == first
        assert " record " in step(**new, out="p")
    # takes without usable sound are FAIL takes, and the report says why
    def tiny(text, to):
        save(quiet[:600], sr, to)
    told, sys.stderr = sys.stderr, io.StringIO()
    try:
        assert run(speak=tiny, out="q", takes=2, max_takes=3)[0] == 1 and report("q")["passages"][0]["tried"] == 3 and " record " not in step(), step()
        assert run(speak=fails(8, 0), out="r")[0] == 1 and "engine message 8" in report("r")["passages"][0]["takes"][0]["hits"][0][3]
    finally:
        sys.stderr = told
    assert "raise \"max_takes\"" in step(out="q", takes=2, max_takes=3)
    # a click that every take has is a place to listen to; one at a join is a fault of the join
    def clicks(text, to):
        speak(text, to)
        x, _ = c.read_wav(to)
        x[int(0.25 * sr) + int(0.2 * sr)] += 0.5
        save(x, sr, to)
    hears = lambda x, sr_, t: ([h for h in c.sound_hits(x, sr_) if h[0] == "click"], check(x, sr_, t)[1])  # noqa: E731
    assert run(speak=clicks, check=hears, out="s", takes=1, max_takes=1)[0] == 3 and any("click" in n["why"] for n in report("s")["listen"]), report("s")["result"]
    y, seams = join([(c.voice(sr, 1.0), 0.5), (c.voice(sr, 1.0), 0.5)], sr)
    assert len(seams) == 4 and not join_faults(y, sr, seams)
    y[int(1.0 * sr)] += 0.5
    assert not join_faults(y, sr, seams) and join_faults(y, sr, [1.0])[0][0] == "click"
    # audition: a voice taken out does not voice the others again, and two names never share a file
    flaky = lambda text, to: tiny(text, to) if "Cy" in to else speak(text, to)  # noqa: E731
    assert run(audition, flaky, out="t", voice="", voices=["a b", "a-b", "Cy"], sample_lines=2, takes=2, max_takes=2)[0] == 1
    files = [t for r in report("t/audition")["voices"] for t in r["takes"]]
    assert len(set(files)) == 6 and "out of \"voices\"" in step()
    assert step(voices=["a b", "a-b"]).startswith("Send ")
    n = [t for t in calls if "_name" not in t]
    assert run(audition, flaky, voices=["a-b"], loudness=-20)[0] != 1 and [t for t in calls if "_name" not in t] == n
    assert run(audition, lambda text, to: tiny(text, to) if "_name" in to else speak(text, to), out="u")[0] == 3
    assert sound("u/audition/all.wav") and "without its spoken name" in report("u/audition")["listen"][-1]["why"]
    # a faint tick or rumble, which the mastering takes out, is not counted as sound; and no tick is cut
    x = np.r_[c.voice(sr, 0.7), quiet[:4200], 0.02 * np.sin(np.arange(240) / 4), quiet[:4200], c.voice(sr, 0.7)]
    said = [{"say": "One two.", "after": 0.8}, {"say": "Six five.", "after": 0}], [(w, t, t + 0.35, 0.9) for w, t in (("One", 0), ("two.", 0.35), ("Six", 1.06), ("five.", 1.41))]
    y = widen(x, sr, *said)
    hum = 0.01 * np.sin(np.arange(len(x)) / 191)  # 20 Hz
    assert not word_times.pauses(x + hum, sr, 0.05) and abs(len(widen(x + hum, sr, *said)) - len(y)) < 0.02 * sr
    for turn in range(4):  # the added quiet makes no click in the rumble, wherever its wave stands
        h = np.r_[x[:int(0.7 * sr)], np.zeros(8640), x[-int(0.7 * sr):]] + 0.01 * np.sin(np.arange(len(x)) / 191 + turn)
        z = widen(h, sr, *said)
        before, after = (np.abs(no_rumble(w, sr)[int(0.78 * sr):int(0.78 * sr) + n]).max() for w, n in ((h, 4800), (z, len(z) - len(h) + 4800)))
        assert after < 2 * before, (turn, before, after)
    burst = 0.05 * np.sin(np.arange(480) / 4)
    for gap in ([np.zeros(960), burst, np.zeros(240)], [np.zeros(600), burst[:288]] * 6):  # lines that run together: a "t" of 40, 20 and 10 ms, and a creaky ending
        t, late = np.r_[c.voice(sr, 0.7), np.concatenate(gap), c.voice(sr, 0.7)], 0.36 - sum(map(len, gap)) / sr
        assert word_times.pauses(t, sr, 0.1) and np.array_equal(widen(t, sr, said[0], [(w, s - late * (s > 1), e - late * (s > 1), p) for w, s, e, p in said[1]]), t)
    # the pause at the line end is made longer, not a longer one inside the line before or after it
    z = np.concatenate([c.voice(sr, 0.35), np.zeros(12000), c.voice(sr, 0.7), np.zeros(4800), c.voice(sr, 0.7), np.zeros(12000), c.voice(sr, 0.35)])
    z = widen(z, sr, [{"say": "Go. One two.", "after": 0.8}, {"say": "Six five. Go.", "after": 0}], [(w, t, t + 0.35, 0.9) for w, t in (("Go.", 0), ("One", 0.85), ("two.", 1.2), ("Six", 1.75), ("five.", 2.1), ("Go.", 2.95))])
    assert np.allclose([b - a for a, b in word_times.pauses(z, sr, 0.15)], [0.5, 0.8, 0.5], atol=0.05), word_times.pauses(z, sr, 0.15)
    (a, b), = word_times.pauses(y, sr, 0.3)
    assert abs(b - a - 0.8) < 0.02 and any(np.array_equal(y[20400 + n:21840 + n], x[20400:21840]) for n in (0, len(y) - len(x))), (a, b)
    # Qwen3-TTS: the tone belongs to the take, no take is measured against the others, and a person picks
    beside, c.compare = c.compare, lambda takes: 1 / 0
    try:
        assert run(voice="Ann", host="/q", model="q", tone="Warm.", out="w", takes=3, max_takes=3)[1] == 6
        warm = [p["used"] for p in report("w")["passages"]]
        names = lambda: sorted(set(re.findall(r"p\d\d_\w+_take\d-\w{8}", step())))  # noqa: E731
        one, two = names()[:3], names()[3:]
        assert "picks one" in step() and len(one) == len(two) == 3 and "a person picks" in report("w")["result"], step()
        for pick in ([one[0], two[2]], [one[1], two[0]]):
            assert " record " in step(pick=pick) and run(pick=pick)[1] == 0 and [p["used"][:-4] for p in report("w")["passages"]] == [n[:-9] for n in pick]
            assert "picks one" not in step() and step().startswith(("Finished", "Send ")), step()
        first = sound("w/voice.wav")
        assert "a person picks" not in report("w")["result"]
        assert names() == one + two and f"{one[1]} (used)" in step() and f"{two[0]} (used)" in step() and "not chosen" not in step(), step()  # to change a choice
        for pick in ([one[1]], [one[1], two[0], two[1]], [one[1], "p02_take9"]):  # passage 2 has no clear choice: keep it, and ask for that one
            assert run(pick=pick)[1] == 0 and sound("w/voice.wav") == first and names() == one + two and "picks one" in step(), step()
            assert "passage 1:" in step() and "passage 2, not chosen yet:" in step() and "or keep the take" not in step(), step()
        for pick in ([], [one[1], two[0]], [one[1][:-9], two[0]]):  # a missed pace or length says the names too, and which name does not fit
            for new in ({"pace": [1, 2]}, {"seconds": [900, 999]}):
                assert run(pick=pick, **new)[0] == 1 and step().startswith("Stop; do not record again") and names() == one + two, step()
                assert step().count("not chosen yet") == {0: 2}.get(len(pick), int(pick[:1] == [one[1][:-9]])), step()
                job.pop("seconds", None)
                job["pace"] = [1, 999]
        run(pick=[one[1], two[0]])
        assert run(max_gap=0.6, check=lambda x, sr_, t: ([("long-gap", 0, 0, "")], check(x, sr_, t)[1]))[0] == 1 and two[0] in step() and "voice.wav is as it was" in step(), step()
        assert run(max_gap=1.5)[1] == 0 and "picks one" not in step()
        # "(used)" is what voice.wav holds, also when the changed job refuses that very take
        turn = []
        second = lambda x, sr_, t: (turn.append(1), ([("long-gap", 0, 0, "")] * (len(turn) == 2), check(x, sr_, t)[1]))[1]  # noqa: E731
        assert run(max_gap=0.7, check=second)[0] == 1 and sound("w/voice.wav") == first and "voice.wav is as it was" in step(), step()
        assert re.findall(r"(\S+) \(used\)", step()) == [two[0]] and one[0] in step() and one[1] not in step(), step()
        assert run(max_gap=1.5)[1] == 0 and re.findall(r"(\S+) \(used\)", step()) == [one[1], two[0]], step()
        file = os.path.join(d, "w", "report.json")
        kept_report = report("w")
        with open(file, "w", encoding="utf-8") as f:  # a passage from before these names were kept
            json.dump(dict(kept_report, passages=[kept_report["passages"][0], {k: v for k, v in kept_report["passages"][1].items() if k not in ("usable", "chosen")}]), f)
        assert names() == one, step()
        with open(file, "w", encoding="utf-8") as f:
            json.dump(kept_report, f)
        # a passage without a usable take: no choice helps yet, and there is no voice.wav
        assert run(out="w8", pick=[], check=lambda x, sr_, t: ([("long-gap", 0, 0, "")] * t.startswith("Six"), check(x, sr_, t)[1]))[0] == 1
        assert "passage 2, not chosen yet: none" in step() and len(names()) == 3 and "To choose" not in step() and "(used)" not in step(), step()
        job.update(out="w", pick=[one[1], two[0]])
        # a choice made for one reading never fits another, and the same number chosen again is a new choice
        for new in ({"out": "w2"}, {"out": "w3", "tone": "Cold."}, {"out": "w4", "voice": "Ben"}, {"out": "w5", "lines": [{"say": "Six five."}, lines[1]]}):
            assert run(**{**job, "out": "w", "pick": [one[1], two[0]], **new})[1] == 6 and "picks one" in step() and len(names()) == 6, step()
            pick = [names()[1], names()[3]]
            assert " record " in step(pick=pick) and run(pick=pick)[1] == 0 and "picks one" not in step() and [p["used"][-5] for p in report(job["out"])["passages"]] == ["2", "1"]
        assert run(out="w6", pick=[], voice="Ann", lines=lines, tone="Warm.")[1] == 6
        pick = [names()[0], names()[3]]
        os.rename(os.path.join(d, "w6"), os.path.join(d, "w7"))
        assert run(out="w7", pick=pick)[1] == 0 and "picks one" not in step()  # a moved recording keeps its choice
        job["out"] = "w"
        assert "Set another folder" in step(tone="Cold.") and not {p[:12] for p in warm} & {f"p01_{key(dict(job, tone='Cold.'), 'Ann', 'One two three. Four five.')}"}
    finally:
        c.compare = beside
    for new, told in (({"pick": [1]}, '"pick" must be a list of texts'), ({"host": "http://h"}, '"tone" is only'), ({"host": "http://h", "pick": ["a"]}, '"pick" is only'), ({"host": "q"}, "full path")):
        assert told in "\n".join(wrong_keys(dict(job, **new), "record")), told
    assert not free({"host": " HTTP://h"})
    assert run(host="http://h", tone="", pick=[], out="y", voice="Ann", takes=1, max_takes=1)[1] == 2 and "usable takes" not in step() and "usable" not in report("y")["passages"][0], step()
    job.update(host="/q", tone="Warm.")
    asked, me = [], sys.modules[__name__]
    real = qwen_tts.speak, qwen_tts.check, ollama_tts.speak, ollama_tts.check, me.unfit
    qwen_tts.speak = lambda *a: (asked.append(a), speak(a[3], a[4]))
    qwen_tts.check = lambda *a: asked.append(a)
    ollama_tts.speak = ollama_tts.check = lambda *a: 1 / 0
    me.unfit, c.compare = lambda job: "", lambda takes: 1 / 0
    try:
        speaker(job, "Ben")("Hi.", os.path.join(d, "hi.wav"))
        assert asked.pop() == ("/q", "q", "Ben", "Hi.", os.path.join(d, "hi.wav"), "Warm.")
        assert not not_ready(job) and asked.pop() == ("/q", "q", job["voice"])
        os.makedirs(os.path.join(d, "x", "audition"))
        with open(os.path.join(d, "x", "audition", "report.json"), "w") as f:
            f.write("mine")
        assert run(audition, None, out="x", voice="", voices=["Ryan"], pick=[], takes=3, max_takes=3)[1] == 4 and {a[2] for a in asked} == {"Ryan"}
        assert [n for n in os.listdir(os.path.join(d, "x", "audition")) if n.endswith("-report.json") and sound(f"x/audition/{n}") == b"mine"]
    finally:
        qwen_tts.speak, qwen_tts.check, ollama_tts.speak, ollama_tts.check, me.unfit = real
        c.compare = beside


class Killed(BaseException):
    """Stands for a run that is cut off: no handler sees it."""


def cut_off_selftest(d, job, check, sr):
    """Stop the run before and after every engine call, check, mastering and file put in place; by a kill, and by an error.
    Then do what status says: the end is always one whole set, made of takes of the right voice."""
    path, spoken_by, left, how = os.path.join(d, "job.json"), {}, [None], [Killed]
    job = dict(job, voices=["Ann"], takes=1, max_takes=2, pace=[1, 999], sample_lines=2, lines=[{"say": "One two."}, {"say": "Six.", "new_passage": True}])
    real = os.replace, master, word_times.word_times, sys.modules[__name__]

    def point():
        if left[0] is not None:
            left[0] -= 1
            if left[0] < 0:
                left[0] = None
                raise how[0]("cut off")

    def around(work, half=None):
        def run(*args):
            point()
            if half:
                half(*args)  # the file is there, but only its beginning
                point()
            result = work(*args)
            point()
            return result
        return run

    def speak(text, to):
        save(np.r_[np.zeros(sr // 5), c.voice(sr, 0.35 * len(text.split()), 100 + 7 * len(spoken_by)), np.zeros(sr // 5)] + np.random.default_rng(1).normal(0, 1e-4, 2 * (sr // 5) + int(0.35 * len(text.split()) * sr)), sr, to)
        spoken_by[finger(to)] = json.load(open(path, encoding="utf-8"))["voice"], text

    def short(text, to):  # a take that was cut off can look whole
        save(c.voice(sr, 0.3), sr, to)

    def quick(x, sr_, job, to):  # mastering without ffmpeg: only the level
        save(x * 10 ** (job["loudness"] / 20), sr_, to)
        return {"loudness_lufs": job["loudness"], "ok": True}

    def torn(*args):
        with open(args[-1], "wb") as f:
            f.write(b"RIFF")

    def put(**new):
        job.update(new)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(job, f)

    def go(stop=None):
        """-> whether the run came to its end before the stop"""
        left[0] = stop
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                record(load(path, "record"), around(speak, short), around(check), [lambda: None])
        except (Killed, OSError):
            pass
        whole, left[0] = left[0] is not None, None
        return whole

    def settle():
        """Follow status to the end -> how many runs that took"""
        for n in range(4):
            step = next_step(path, lambda job: "")
            if not re.search(" record ", step):
                break
            go()
        assert step.startswith(("Finished", "Send ")), step
        out = load(path, "record")["out"]
        with open(os.path.join(out, "report.json"), encoding="utf-8") as f:
            report = json.load(f)
        assert set(report["files"]) == {"voice.wav", "words.json"} and all(finger(os.path.join(out, k)) == v for k, v in report["files"].items())
        assert report["master"]["loudness_lufs"] == job["loudness"] and json.load(open(os.path.join(out, "words.json")))[0]["level"] == job["loudness"]
        assert all(spoken_by[finger(os.path.join(out, "takes", p["used"]))] == (job["voice"], p["text"]) for p in report["passages"])
        return n, report["files"], [p["used"] for p in report["passages"]]
    me, count = real[3], 0
    try:
        me.master = around(quick, torn)
        word_times.word_times = lambda x, sr_, script, model, hard: ([{"word": w, "start": 2 * n, "end": 2 * n + 1, "level": job["loudness"]} for n, w in enumerate(script.split())], "")
        os.replace = around(real[0])
        for how[0] in (Killed, OSError):
            for stop in range(999):  # a first recording
                put(voice="Ann", loudness=-16, out=f"new{how[0].__name__}{stop}")
                whole = go(stop)
                settle()
                count += 1
                if whole:
                    break
            put(voice="Ann", loudness=-16, out="old")
            _, first, used = settle()
            for stop in range(999):  # a finished recording, and a change of the later steps: go on with it, or take it back
                for back in (False, True):
                    put(loudness=-20)
                    whole = go(stop)
                    put(loudness=-16 if back else -20)
                    _, files, now = settle()
                    assert now == used and (files == first) == back, (stop, back)
                    put(loudness=-16)
                    assert settle()[1] == first
                    count += 1
                if whole:
                    break
        for stop in range(12):  # Ann is cut off, then Ben or another text, then Ann again, all in one folder
            for then, other in ((3, {"voice": "Ben"}), (9, {"voice": "Ben"}), (9, {"lines": [{"say": "Four five."}, job["lines"][1]]})):
                put(voice="Ann", loudness=-16, out=f"two{stop}-{then}-{len(other)}{list(other)[0]}")
                lines = job["lines"]
                go(stop)
                put(**other)
                go(then)
                put(voice="Ann", lines=lines)
                settle()
                count += 1
        good, me.master = me.master, lambda *args: subprocess.run([sys.executable, "-c", "raise SystemExit(1)"], check=True)  # a broken ffmpeg
        for out in ("new", "old"):
            put(voice="Ann", loudness=-20, out=out)
            for n in range(2):
                said = len(spoken_by)
                go()
                assert next_step(path, lambda job: "").startswith("Stop. The last run ended with: CalledProcessError") and len(spoken_by) - said == (2 if out == "new" and not n else 0)
        put(loudness=-16)
        assert next_step(path, lambda job: "").startswith(("Finished", "Send "))
        me.master, fault = good, c.whisper_fault
        c.whisper_fault = lambda name: "" if name == "tiny.en" else f"{name} is damaged"  # only the second model
        try:
            put(out="unfit", confirm_model="base.en")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                assert record(load(path, "record")) == 2 and not os.listdir(os.path.join(d, "unfit", "takes"))
            assert "base.en is damaged" in next_step(path, lambda job: "") and "base.en is damaged" in next_step(path)
        finally:
            c.whisper_fault = fault
        out = os.path.join(d, "old")
        put(voice="Ann", out="old", confirm_model="tiny.en")
        os.remove(os.path.join(out, "voice.wav"))
        assert " record " in next_step(path, lambda job: "") and settle()[1] == first  # gone: built again from the same takes
        torn(os.path.join(out, "voice.wav"))
        changed = finger(os.path.join(out, "voice.wav"))
        assert settle()[1] == first and os.path.exists(os.path.join(out, f"{changed}-voice.wav"))  # changed by somebody: put aside
        out = os.path.join(d, "mine")  # the user's own files, there before the first run: put aside too
        os.makedirs(out)
        for name in ("words.json", "report.json"):
            with open(os.path.join(out, name), "w", encoding="utf-8") as f:
                f.write('{"job": {"mine": 1}}')
        put(out="mine")
        said = io.StringIO()
        with redirect_stdout(said):
            assert record(load(path, "record"), speak, check, [lambda: None]) in (0, 3)
        assert all(f"{name} is not from the last finished run: kept as " in said.getvalue() for name in ("words.json", "report.json"))
        settle()
        assert {n[17:] for n in os.listdir(out) if n[16:17] == "-" and "mine" in open(os.path.join(out, n), encoding="utf-8").read()} == {"words.json", "report.json"}
    finally:
        os.replace, me.master, word_times.word_times = real[:3]
    return count


def selftest():
    sr = 24000
    lines = [{"say": "One *two* three.", "after": 0.9}, {"say": "Four five.", "after": 0.4}, {"say": "Six.", "new_passage": True, "after": 0.2}]
    assert [text_of(p) for p in passages(lines)] == ["One two three. Four five.", "Six."]
    quiet = np.random.default_rng(1).normal(0, 1e-4, sr)
    calls = []

    def speak(text, path):  # each line a vowel, 0.3 s of quiet between; the first take of all has a click
        x = [quiet[:1200]]
        for part in text.split(". "):
            x += [c.voice(sr, 0.35 * len(part.split())), quiet[:7200]]
        x = np.concatenate(x)
        if not calls:
            x[6000:6240] = 0
        calls.append(text)
        save(x, sr, path)

    def check(x, sr_, text):
        t, words = 0.05, []
        for part in text.split(". "):
            for w in part.split():
                words.append((w, t, t + 0.35, 0.9))
                t += 0.35
            t += 0.3
        return [h for h in c.sound_hits(x, sr_) if h[0] in c.FAIL], words
    try:
        import whisper.normalizers  # noqa: F401
    except ImportError:
        print("voice_run selftest: SKIPPED, it needs the Whisper word normaliser")
        return 0
    example = os.path.join(HERE, "../references/job.example.json")
    old = {"model": "m", "voice": "Ann", "host": "http://h", "takes": 1, "max_takes": 1, "whisper_model": "a", "confirm_model": "b", "lines": lines}
    assert key(old, "Ann", "One.") == hashlib.sha256(b'["m", "Ann", "One."]').hexdigest()[:8] and mark(old, "record") == mark(dict(old, tone="", pick=[]), "record")  # recordings made before these keys stay valid
    raw, named = json.load(open(example, encoding="utf-8")), "\n".join(read_job(example, "status")[1])  # an untouched copy starts nothing
    assert all(f'"{k}" still holds a placeholder' in named for k in KEYS if k != "lines") and named.count('"say" still holds') == 2 and set(raw) <= {*KEYS, *EXTRA}, named
    job = dict(raw, host="http://localhost:1", model="m", voices=["Ann", "Ben"], whisper_model="tiny.en", confirm_model="tiny.en", takes=3, max_takes=10, loudness=-16, true_peak=-1.5,
               rate=48000, channels=1, max_gap=1.5, pace=[140, 200], out="o", sample_lines=2, lines=[{"say": "One two three.", "after": 0.8}, {"say": "Four five.", "after": 0.8}])
    assert not wrong_keys(dict(job, voice="Ann", voices=["<voice>"], sample_lines="<n>"), "status")  # only the audition needs these two
    assert 'line 1: write "\u2248"' in "\n".join(wrong_keys(dict(job, lines=[{"say": "About \u2248 5."}]), "status"))
    assert not wrong_keys(job, "audition") and "voice" in wrong_keys(job, "record")[0]
    for new, told in (({"lines": [{"say": "word " * 900}]}, "passage 1 has 4499 characters"), ({"voices": [1]}, '"voices" must be a list of texts'),
                      ({"sample_lines": 0}, '"sample_lines" must'), ({"lines": [{"say": "..."}]}, "holds no word")):
        assert told in "\n".join(wrong_keys(dict(job, **new), "audition")), told
    bad = dict(job, lodness=-16, takes="3", host="<host>", lines=[{"say": "Hi.", "pause": 1}, {"after": 1}])
    del bad["rate"]
    limits = "\n".join(wrong_keys(dict(job, max_gap=0.5, channels=6, pace=[190, 120]), "audition"))
    assert all(k in limits for k in ('"channels" is 1', '"pace" must be two', 'line 1: "after" is longer')), limits
    text = "\n".join(wrong_keys(bad, "record"))
    assert all(k in text for k in ('"rate" is missing', '"lodness" is not', '"takes" must', '"host" still', 'line 1: "pause"', 'line 2: "say"')), text
    with tempfile.TemporaryDirectory() as d:
        path, ok = os.path.join(d, "a b; c.json"), lambda job: ""

        def put(**new):
            job.update(new, out="o")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(job, f)
            return next_step(path, ok)

        def did(where, command, **r):
            os.makedirs(os.path.join(d, where), exist_ok=True)
            with open(os.path.join(d, where, "report.json"), "w", encoding="utf-8") as f:
                json.dump({"job": mark(read_job(path, "status")[0], command), "listen": [], "result": "r", **r}, f)
            return next_step(path, ok)
        put(max_gap=float("nan"))
        assert '"max_gap" must be a number' in next_step(path, ok)
        put(max_gap=1.5)
        os.makedirs(os.path.join(d, "o", "audition"))
        with open(os.path.join(d, "o", "audition", "report.json"), "w") as f:
            f.write("[1]")
        assert shlex.split(next_step(path, ok))[-1] == path  # a path with a blank or ";" is one word in the printed command
        os.remove(path)
        assert next_step(path, ok).startswith("Copy ") and put(takes=0).startswith("Fix ") and " audition " in put(takes=3)
        assert next_step(path, lambda job: "no ffmpeg").startswith("Stop ")
        assert "Do not choose it yourself" in did("o/audition", "audition", exit=0, voices=[{"voice": "Ann", "used": "t"}, {"voice": "Ben", "used": "t"}]) and " record " in put(voice="Zoey")
        assert did("o", "record", exit=1, ask=[]).startswith("Follow voice-repair")
        step = did("o", "record", exit=1, ask=["passage 1: FAIL in 4 of 4 takes at this word: crust"])
        assert step.startswith("Stop; do not record again") and "crust" in step
        assert "at this word: crust" in did("o", "record", exit=3, ask=["passage 1: FAIL in 4 of 5 takes at this word: crust"], listen=[{"file": "voice.wav", "start": 1}])
        put(pace=[140, 180])
        step = did("o", "record", exit=1, ask=[], words_per_minute=186, seconds=20)
        assert step.startswith("Stop; do not record again") and "186 words per minute, wanted 140 to 180" in step and "repair" not in step, step
        for code in (7, 9, 10):  # the engine check is clean, but the engine stopped the run
            step = did("o", "record", exit=code, stopped=True, result="HTTP 400.")
            assert step.startswith("Stop. The last run ended with: HTTP 400. Tell the session") and " record " in step and shlex.split(step)[-1] == path, step
        did("o", "record", exit=1, ask=[], words_per_minute=186, seconds=20)
        assert put(pace=[140, 190]).startswith("Finished")  # the session accepts it: nothing is recorded again
        step = did("o", "record", exit=3, listen=[{"file": "voice.wav", "start": 1}])
        assert "a person has heard" in step and 'refused: for another reading of the same text, set another "out"' in step
        assert did("o", "record", exit=0).startswith("Finished") and " record " in put(loudness=-18)  # a changed job is not finished
    with tempfile.TemporaryDirectory() as d:
        kept_selftest(d, job, check, sr)
    with tempfile.TemporaryDirectory() as d:
        cuts = cut_off_selftest(d, job, check, sr)
    with tempfile.TemporaryDirectory() as d:
        job = {"host": "http://h", "model": "m", "whisper_model": "a", "confirm_model": "b", "voice": "x", "out": d, "takes": 1, "max_takes": 3, "loudness": -16, "true_peak": -1.5, "rate": 48000, "channels": 2, "max_gap": 1.5, "pace": [10, 400], "lines": lines}
        code = record(job, speak, check)
        r = json.load(open(os.path.join(d, "report.json")))
        assert code == (3 if r["listen"] else 0), (code, r["listen"])
        assert r["passages"][0]["tried"] == 2 and r["passages"][0]["used"].endswith("_take2.wav") and r["passages"][0]["takes"][0]["verdict"] == "FAIL", r
        assert abs(r["master"]["loudness_lufs"] + 16) <= 0.5 and r["master"]["true_peak_dbtp"] <= -1.5
        x, rate = c.read_wav(os.path.join(d, "voice.wav"))
        gaps = [b - a for a, b in quiet_runs(x, rate, 0.15)]
        assert rate == 48000 and any(abs(g - 0.9) < 0.12 for g in gaps) and any(abs(g - 0.4) < 0.12 for g in gaps), gaps
        code = record(dict(job, pace=[10, 20]), speak, check)
        assert code == 1 and "words per minute, wanted 10 to 20" in json.load(open(os.path.join(d, "report.json")))["result"]
        odd = iter([1, 1, 0.25, 1, 1, 1])  # the third take drops 12 dB halfway: only the other takes show it
        def fade(text, path):
            x = np.r_[quiet[:6000], c.voice(sr, 3.0), quiet[:6000]]
            x[len(x) // 2:] *= next(odd)
            save(x, sr, path)
        best, rows = best_take("One.", os.path.join(d, "odd"), fade, lambda x, sr_, t: ([], []), 3, 3)
        assert [r["verdict"] for r in rows] == ["PASS", "PASS", "LISTEN"] and rows[2]["hits"][0][0] == "level-step", [r["hits"] for r in rows]
        tries = []
        def cross(x, sr_, text):  # one word fails in all takes but the second, each time at the same place
            tries.append(1)
            return ([] if len(tries) == 2 else [("wrong-word", 0.5, 0.7, "script 'two', heard 'too'")]) + [("warble", 1, 1, "")], []
        plain = lambda text, path: save(np.r_[quiet[:6000], c.voice(sr, 2.0), quiet[:6000]], sr, path)  # noqa: E731
        best, rows = best_take("One two.", os.path.join(d, "same"), plain, cross, 3, 10)
        assert len(rows) == 5 and stuck(rows).startswith("FAIL in 4 of 5 takes at this word: two, heard as too. If") and "hard_words" in stuck(rows), stuck(rows)
        assert best["take"] == "same_take2.wav" and not stuck(rows[:4])
        unsure = lambda x, sr_, t: ([("unclear-word", 0.5, 0.7, "script 'hare', heard 'hair'")], [])  # noqa: E731
        best, rows = best_take("Hare.", os.path.join(d, "hare"), plain, unsure, 3, 10)
        assert len(rows) == 4 and best and not stuck(rows)
        tries = []
        def holes(x, sr_, t):  # the name is unclear in every take, and only the sixth has no hole
            tries.append(1)
            return [("unclear-word", 0.5, 0.7, "script 'Okafor', heard 'ockeffer'")] + ([("dropout", 1, 1.1, "")] if len(tries) < 6 else []), []
        best, rows = best_take("Okafor.", os.path.join(d, "holes"), plain, holes, 3, 10)
        assert len(rows) == 6 and best["take"] == "holes_take6.wav", len(rows)
        def slip(good):  # clean takes, but the words of all takes after the first `good` do not fit the script
            count = []
            def look(x, sr_, t):
                count.append(1)
                words = check(x, sr_, t)[1]
                return [("warble", 1, 1, "")] * (len(count) > 1), words if len(count) in good else [("Six", 0.05, 0.4, 0.9)] * 2
            return look
        saved = lambda: json.load(open(os.path.join(short["out"], "report.json"), encoding="utf-8"))  # noqa: E731
        short = dict(job, lines=[{"say": "One two three."}], takes=2, max_takes=2, out=os.path.join(d, "first"))
        assert record(short, speak, slip([2])) == 3 and saved()["passages"][0]["used"].endswith("_take2.wav")  # the next usable take
        path, short = os.path.join(d, "job.json"), dict(short, voices=["x"], loudness=-16, out=os.path.join(d, "second"))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(short, f)
        assert record(short, speak, slip([])) == 1 and "no usable take got word times" in saved()["ask"][0]
        assert next_step(path, lambda job: "").startswith("Stop; do not record again")
        class Hears:
            def __init__(self, text): self.text = text
            def transcribe(self, y, **k):
                return {"segments": [{"words": [{"word": " " + w, "start": 0.55 + 0.35 * n, "end": 0.9 + 0.35 * n, "probability": 0.9} for n, w in enumerate(self.text.split())]}]}
        wrong, right = lambda: Hears("One too three."), lambda: Hears("One two three.")
        assert record(short, speak, slip([1, 2]), (wrong, wrong)) == 1 and "got no word times" in saved()["ask"][0]
        assert next_step(path, lambda job: "").startswith("Stop; do not record again")
        assert record(short, speak, slip([1, 2]), (wrong, right)) != 1 or "words per minute" in saved()["result"]  # the other model's words
        assert [w["word"] for w in json.load(open(os.path.join(short["out"], "words.json"), encoding="utf-8"))] == ["One", "two", "three."]
        two = dict(short, lines=[{"say": "One two three.", "after": 0.8}, {"say": "Four."}], out=os.path.join(d, "late"))
        assert record(two, speak, check, (lambda: Hears("One two three. Four."),)) != 2
        told = [n for n in json.load(open(os.path.join(d, "late", "report.json")))["listen"] if n["why"].startswith("word-time")]
        assert len(told) == 1 and "'Four.' begins a line" in told[0]["why"], told  # this Whisper hears no pause
        dash = [{"say": "One two - three.", "after": 0.8}, {"say": "Four."}]  # a dash has no time; 0.05 s too little is no fault
        assert not no_pause(dash, [{"word": w, "start": s, "end": s + 0.3} for w, s in (("One", 0), ("two", 0.3), ("three.", 0.6), ("Four.", 1.65))])
        always = lambda x, sr_, t: ([("dropout", 0, 0, "")], [])  # noqa: E731
        job = dict(job, out=os.path.join(d, "third"))
        assert record(job, speak, always) == 1 and json.load(open(os.path.join(d, "third", "report.json")))["passages"][0]["tried"] == 3
    print("voice_run selftest: a broken take is voiced again, the limit stops the loop, bad keys are named, status gives each next step, pauses and loudness are right; "
          f"after {cuts} cut-off runs the end is right each time")
    return 0


if __name__ == "__main__":
    c.use_whisper_python()
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 3 or sys.argv[1] not in ("status", "audition", "record"):
        c.stop(__doc__)
    if sys.argv[1] == "status":
        print("NEXT: " + next_step(sys.argv[2]))
        sys.exit(0)
    try:
        code = {"audition": audition, "record": record}[sys.argv[1]](load(sys.argv[2], sys.argv[1]))
    except OSError as e:  # a report that cannot be written, as on a full disk
        c.stop(f"voice_run: {e}")
    sys.exit(code)

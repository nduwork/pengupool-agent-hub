#!/usr/bin/env python3
"""One runner from script to finished voice: takes, checks, retakes, joins, mastering, word times.

  voice_run.py status job.json       (prints the one next step; run it after every step)
  voice_run.py audition job.json     (a sample of every voice in "voices"; writes audition/<voice>.wav, all.wav and report.json)
  voice_run.py record job.json       (the whole script in "voice"; writes voice.wav, words.json and report.json)
  voice_run.py --selftest            (no engine, no Whisper; needs ffmpeg)
job.json: start from references/job.example.json. {"host": "http://localhost:11434", "model": "<model>", "voice": "<voice>", "voices": ["<voice>", ...],
  "whisper_model": "small.en", "confirm_model": "medium.en", "takes": 3, "max_takes": 10,
  "loudness": -16, "true_peak": -1.5, "rate": 48000, "channels": 1, "max_gap": 1.5, "pace": [120, 190], "out": "<folder>", "sample_lines": 4,
  "hard_words": ["<name>", ...], "seconds": [20, 30], "disclosure": "<text>",
  "lines": [{"say": "One line of the script.", "after": 0.6, "new_passage": false}, ...]}
"max_gap" is the longest silence a passage may contain, in seconds; "pace" the lowest and highest words per minute of the
finished file. May be left out: "hard_words", names and terms Whisper misspells, where a wrong word is then LISTEN;
"seconds", the shortest and longest finished file; "disclosure", copied into report.json.
"after" is the shortest pause after that line, in seconds. "new_passage": true starts a new request there.
Stars around a word (*word*) are removed before speaking. Paths in "out" are relative to job.json.
Exit: 0 done; 1 a passage or the finished file failed (report.json says where); 2 bad job, setup, or Ollama not reachable; 3 done, but report.json
lists places a person must listen to; 4 to 10 as in ollama_tts.py.
"""
import hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, wave

sys.dont_write_bytecode = True  # this folder is read-only once installed
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("", "../../voice-check/scripts", "../../voice-mix/scripts"):
    sys.path.insert(0, os.path.join(HERE, d))
import check_take as c, ollama_tts, word_times  # noqa: E401,E402

np = c.np
NUMBER = (int, float)
KEYS = {"host": str, "model": str, "whisper_model": str, "confirm_model": str, "takes": int, "max_takes": int, "loudness": NUMBER,
        "true_peak": NUMBER, "rate": int, "channels": int, "max_gap": NUMBER, "pace": list, "out": str, "lines": list}
EXTRA = {"voice": str, "voices": list, "sample_lines": int, "hard_words": list, "seconds": list, "disclosure": str}
LINE = {"say": str, "after": NUMBER, "new_passage": bool}
TONE = 10 ** (-66 / 20)  # room tone under everything, as a share of full scale before mastering
CHOICES = "If the heard word sounds exactly like the script's word, list the script's word in hard_words; else choose another voice, or another word"
EDGE = 0.03  # seconds of quiet kept at both ends of a take


def passages(lines):
    out = []
    for n in lines:
        if not out or n.get("new_passage"):
            out.append([])
        out[-1].append({"say": " ".join(n["say"].replace("*", "").split()), "after": float(n.get("after", 0.5))})
    return out


def text_of(passage):
    return " ".join(n["say"] for n in passage)


def take_order(rows):
    """Takes from best to worst: fewest places to listen to, then the most typical pitch and pace."""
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


def best_take(text, name, speak, check, takes, limit):
    """Voice the whole passage `takes` times, then again until one is clean, one word keeps failing or stays unclear (then only
    if a take is usable), or the limit is reached."""
    rows = []
    while len(rows) < limit and (len(rows) < takes or not any(r["verdict"] == "PASS" for r in rows) and not stuck(rows) and not (take_order(rows) and stuck(rows, {"unclear-word"}))):
        path = f"{name}_take{len(rows) + 1}.wav"
        speak(text, path)
        x, sr = c.read_wav(path)
        hits, words = check(x, sr, text)
        rows.append({"take": os.path.basename(path), "verdict": c.verdict(hits), "hits": hits, "alone": hits, "sound": (x, sr), "reading": dict(c.reading(x, sr, len(text.split())), seconds=round(len(x) / sr, 3)), "words": words, "path": path})
        print(f"  {rows[-1]['take']}: {rows[-1]['verdict']} {[(h[0], h[1]) for h in hits] or ''}", flush=True)
        if len(rows) >= max(3, takes):  # enough to see what one take does and the others do not
            for r, beside in zip(rows, c.compare([r["sound"] for r in rows])):
                if [h[0] for h in beside] != [h[0] for h in r["hits"][len(r["alone"]):]]:
                    print(f"  {r['take']}, against the others: {[(h[0], h[1]) for h in beside] or 'clean'}", flush=True)
                r["hits"] = r["alone"] + beside
                r["verdict"] = c.verdict(r["hits"])
    order = take_order(rows)
    return (order[0] if order else None), rows


def quiet_runs(x, sr, least):
    hop = int(c.HOP * sr)
    e = np.sqrt((c.frames(x, hop, hop) ** 2).mean(1) + 1e-14)
    return [(a * hop, b * hop) for a, b in c.runs(c.db(e / np.percentile(e, 95)) < -40, int(least / c.HOP))]


def widen(x, sr, passage, words, hard=()):
    """Make the pause after each line at least "after" long, by adding quiet inside the pause that is there."""
    count, cuts = 0, []
    for line in passage[:-1]:
        count += len(line["say"].split())
        cuts.append((count, line["after"]))
    times, wrong = word_times.match(text_of(passage), words, hard)
    if wrong:
        raise ValueError(wrong)
    # script words here are split on blanks; match() drops lone dashes, so count only what it kept
    kept, n = [], 0
    for w in text_of(passage).split():
        n += any(ch.isalnum() for ch in w)
        kept.append(n)
    for count, after in reversed(cuts):
        i = kept[count - 1]
        lo, hi = (times[i - 1]["start"] + times[i - 1]["end"]) / 2 * sr, (times[i]["start"] + times[i]["end"]) / 2 * sr
        near = [q for q in quiet_runs(x, sr, 0.05) if q[0] < hi and q[1] > lo]
        if not near:
            print(f"  no pause after line ending {passage and times[i - 1]['word']!r}: left as spoken")
            continue
        a, b = max(near, key=lambda q: q[1] - q[0])
        more = int(after * sr) - (b - a)
        if more > 0:
            m = (a + b) // 2
            x = np.concatenate([x[:m], np.zeros(more), x[m:]])
    return x


def join(takes, sr, lead=0.5, tail=1.0):
    """takes: [(samples, pause after)]. One level, faded edges in quiet, one room tone under everything."""
    out = [np.zeros(int(lead * sr))]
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
        out += [x, np.zeros(max(0, int(after * sr) - 2 * int(EDGE * sr)))]
    y = np.concatenate(out[:-1] + [np.zeros(int(tail * sr))])
    noise = np.random.default_rng(7).normal(0, 1, len(y))
    tone = np.convolve(noise, np.hanning(24) / np.hanning(24).sum(), "same")  # soft, no hiss
    return y + tone / tone.std() * TONE


def save(x, sr, path):
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, sr, 0, "NONE", ""))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def measure(path):
    """-> (loudness in LUFS, true peak in dBTP) of a file."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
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


def tools(job):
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
    """What a report was made from, so that status can tell a finished step from an outdated one."""
    keep = {k: v for k, v in job.items() if k not in ("pace", "seconds", "voice" if command == "audition" else "voices", "sample_lines" if command == "record" else "")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:16]


def record(job, speak=None, check=None, models=()):
    out, report, made = job["out"], {"job": mark(job, "record"), "voice": job["voice"], "passages": [], "listen": [], "ask": []}, []
    os.makedirs(os.path.join(out, "takes"), exist_ok=True)
    if speak is None:
        ollama_tts.check(job["host"], job["model"], job["voice"])
        speak = lambda text, path: ollama_tts.speak(job["host"], job["model"], job["voice"], text, path)  # noqa: E731
        check, models = tools(job)
    parts = passages(job["lines"])
    for n, p in enumerate(parts, 1):
        print(f"passage {n} of {len(parts)}", flush=True)
        best, rows = best_take(text_of(p), os.path.join(out, "takes", f"p{n:02d}"), speak, check, job["takes"], job["max_takes"])
        report["passages"].append({"passage": n, "text": text_of(p), "used": best and best["take"], "tried": len(rows), "takes": [strip(r) for r in rows]})
        again = stuck(rows)
        if again:
            report["ask"].append(f"passage {n}: {again}")
        if not best:
            return finish(report, out, 1, f"passage {n}: {again or f'all {len(rows)} takes failed; see report.json'}")
        for best in take_order(rows):  # the best take whose words can be placed in time
            x, sr = c.read_wav(best["path"])
            try:
                made.append((widen(x, sr, p, best["words"], job.get("hard_words", [])), p[-1]["after"]))
                break
            except ValueError as e:
                wrong = e
        else:
            report["ask"].append(f"passage {n}: no usable take got word times ({wrong}). {CHOICES}")
            return finish(report, out, 1, report["ask"][-1])
        report["passages"][-1]["used"] = best["take"]
        report["listen"] += [{"file": best["take"], "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in best["hits"]]
    y = join(made, sr)
    joined = [h for h in c.sound_hits(y, sr) if h[0] in ("click", "dropout", "clipping", "cut-start", "cut-end")]
    final = os.path.join(out, "voice.wav")
    report["master"] = master(y, sr, job, final)
    report["joins"] = joined
    if joined or not report["master"]["ok"]:
        return finish(report, out, 1, f"the finished file failed: {joined or report['master']}")
    fx, fsr = c.read_wav(final)
    report["listen"] += heard("voice.wav", fx, fsr)
    if models:
        for model in models:
            words, wrong = word_times.word_times(fx, fsr, " ".join(text_of(p) for p in parts), model(), job.get("hard_words", []))
            if not wrong:
                break
        else:
            report["ask"].append(f"voice.wav got no word times ({wrong}). {CHOICES}")
            return finish(report, out, 1, report["ask"][-1])
        json.dump(words, open(os.path.join(out, "words.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    report["seconds"] = round(len(fx) / fsr, 3)
    report["words_per_minute"] = c.reading(fx, fsr, sum(len(text_of(p).split()) for p in parts))["words_per_minute"]
    report["disclosure"] = job.get("disclosure", "")
    off = outside(job, report)
    if off:
        return finish(report, out, 1, f"every take used is good, but the finished file misses the session's limits: {off}")
    return finish(report, out, 3 if report["listen"] else 0, "; ".join([f"voice.wav, {report['seconds']} s, {report['master']}"] + report["ask"]))


def outside(job, report):
    """The session's limits that the finished file does not meet, in words."""
    out = [f"{report[k]} {unit}, wanted {job[key][0]} to {job[key][1]}" for key, k, unit in
           (("pace", "words_per_minute", "words per minute"), ("seconds", "seconds", "seconds")) if key in job and not job[key][0] <= report[k] <= job[key][1]]
    return "; ".join(out)


def heard(name, x, sr):
    """What the sound check says about a finished file: mastering can bring out what a raw take hid."""
    return [{"file": name, "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in c.sound_hits(x, sr)]


def finish(report, out, code, say):
    report["result"], report["exit"] = say, code
    json.dump(report, open(os.path.join(out, "report.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(say)
    for n in report["listen"]:
        print(f"  LISTEN {n['file']} at {n['start']:.2f} s: {n['why']}")
    return code


def audition(job):
    """The same lines in every voice. Each sample must pass the checks; all.wav says each voice's name first."""
    out = os.path.join(job["out"], "audition")
    os.makedirs(out, exist_ok=True)
    check, _ = tools(job)
    p = passages([dict(n, new_passage=False) for n in job["lines"][:job.get("sample_lines", 4)]])[0]
    report, reel = {"job": mark(job, "audition"), "voices": [], "listen": []}, []
    for n, v in enumerate(job["voices"], 1):
        print(v, flush=True)
        slug = re.sub(r"\W+", "-", v)
        speak = lambda text, path: ollama_tts.speak(job["host"], job["model"], v, text, path)  # noqa: E731
        best, rows = best_take(text_of(p), os.path.join(out, f"{slug}"), speak, check, job["takes"], job["max_takes"])
        row = {"voice": v, "used": best and best["take"], "tried": len(rows), "failed": sum(r["verdict"] == "FAIL" for r in rows), "same_word": stuck(rows), "listen": sum(r["verdict"] == "LISTEN" for r in rows), "reading": best and best["reading"]}
        report["voices"].append(row)
        if row["same_word"]:
            print(f"  {row['same_word']}")
        if not best:
            continue
        x, sr = c.read_wav(best["path"])
        y = join([(x, 0)], sr, 0.3, 0.5)
        row["master"] = master(y, sr, job, os.path.join(out, f"{n}-{slug}.wav"))
        report["listen"] += [{"file": best["take"], "start": h[1], "why": f"{h[0]}: {h[3]}"} for h in best["hits"]]
        report["listen"] += heard(f"{n}-{slug}.wav", *c.read_wav(os.path.join(out, f"{n}-{slug}.wav")))
        name, _ = best_take(f"Voice {n}. This is {v}.", os.path.join(out, f"{slug}_name"), speak, lambda x, sr, t: (c.sound_hits(x, sr), []), 1, 5)
        if name:
            reel += [(c.read_wav(name["path"])[0], 0.8), (x, 1.5)]
    if reel:
        report["reel"] = master(join(reel, sr), sr, job, os.path.join(out, "all.wav"))
    bad = [r["voice"] for r in report["voices"] if not r["used"]]
    return finish(report, out, 1 if bad or not reel else 3 if report["listen"] else 0, f"{len(report['voices']) - len(bad)} voices sampled; no clean take from {bad}" if bad else f"{len(reel) // 2} voices in all.wav")


def wrong_keys(job, command):
    """Every missing, misspelt or wrong value in job.json, one line each."""
    if not isinstance(job, dict):
        return ["the file must hold one {...} object"]
    kind = lambda t: "a number" if t is NUMBER else {str: "text", int: "a whole number", list: "a list", bool: "true or false"}[t]  # noqa: E731
    fits = lambda v, t: isinstance(v, t) and (t is bool or not isinstance(v, bool))  # noqa: E731
    out = [f'"{k}" is missing; it is {kind(t)}' for k, t in KEYS.items() if k not in job]
    for k, v in job.items():
        t = KEYS.get(k) or EXTRA.get(k)
        if not t:
            out.append(f'"{k}" is not a known key')
        elif not fits(v, t):
            out.append(f'"{k}" must be {kind(t)}, not {json.dumps(v)}')
        elif v in ("", []) and k not in ("voice", "hard_words", "disclosure"):
            out.append(f'"{k}" is empty')
        elif isinstance(v, str) and "<" in v:
            out.append(f'"{k}" still holds a placeholder: {v}')
    if out:
        return out + line_faults(job, fits, kind)
    out = line_faults(job, fits, kind)
    out += ['"takes" must be 1 or more, and "max_takes" not below it'] if not 1 <= job["takes"] <= job["max_takes"] else []
    out += ['"loudness" is in LUFS, between -40 and -5'] if not -40 <= job["loudness"] <= -5 else []
    out += ['"true_peak" is in dBTP, between -10 and 0'] if not -10 <= job["true_peak"] <= 0 else []
    out += ['"rate" is in Hz, between 16000 and 96000'] if not 16000 <= job["rate"] <= 96000 else []
    out += ['"channels" is 1 or 2'] if job["channels"] not in (1, 2) else []
    out += ['"max_gap" is in seconds, more than 0'] if job["max_gap"] <= 0 else []
    out += [f'"{k}" must be two numbers, the lowest and the highest' for k in ("pace", "seconds")
            if k in job and not (len(job[k]) == 2 and all(fits(v, NUMBER) for v in job[k]) and 0 <= job[k][0] <= job[k][1])]
    out += ['"hard_words" must be a list of texts'] if not all(isinstance(w, str) for w in job.get("hard_words", [])) else []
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
        if not str(line.get("say", "")).strip():
            out.append(f'line {n}: "say" is missing or empty')
        for k, v in line.items():
            if k not in LINE:
                out.append(f'line {n}: "{k}" is not a known key')
            elif not fits(v, LINE[k]) or (k == "after" and v < 0):
                out.append(f'line {n}: "{k}" must be {kind(LINE[k])}{", 0 or more" if k == "after" else ""}')
    return out


def read_job(path, command):
    """-> (job, [what is wrong])"""
    try:
        with open(path, encoding="utf-8") as f:
            job = json.load(f)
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


def last(path, job, command):
    """The report of an earlier run, if it was made from this job.json."""
    try:
        with open(path, encoding="utf-8") as f:
            report = json.load(f)
    except (OSError, ValueError):
        return None
    return report if report.get("job") == mark(job, command) else None


def next_step(path, ready=None):
    """The one next step, in words."""
    me = f"python3 {os.path.relpath(os.path.abspath(__file__))}"
    if not os.path.exists(path):
        return f"Copy {os.path.relpath(os.path.join(HERE, '../references/job.example.json'))} to {path} and fill in the session's values."
    job, wrong = read_job(path, "status")
    if wrong:
        return "Fix job.json; ask the session for a value you do not have:\n  " + "\n  ".join(wrong)
    missing = (ready or not_ready)(job)
    if missing:
        return f"Stop and tell the owner; install nothing: {missing}"
    if not job.get("voice"):
        done = last(os.path.join(job["out"], "audition", "report.json"), job, "audition")
        if not job.get("voices"):
            return 'List the voices to audition in "voices" in job.json.'
        if not done:
            return f"Run: {me} audition {path}"
        if done["exit"] == 1:
            return f'Audition: {done["result"]}. Take the voices without a clean take out of "voices".'
        return f'Send {os.path.join(job["out"], "audition", "all.wav")} to the session{listen(done)}. Wait for its choice, then write that name into "voice". Do not choose it yourself.'
    done = last(os.path.join(job["out"], "report.json"), job, "record")
    if not done:
        return f"Run: {me} record {path}"
    off = outside(job, done) if "words_per_minute" in done else ""
    if off:
        return (f"Stop; do not record again: the engine has no speed control, so a new take reads at about the same pace. Send {os.path.join(job['out'], 'voice.wav')} "
                f"to the session and tell it the measured value: {off}. Ask: accept it (then write the wider limit into job.json and run status), other pauses in \"after\", or another voice?")
    if done["exit"] == 1 and "words_per_minute" not in done:
        if done.get("ask"):
            return f"Stop; do not record again. Tell the session and ask which it wants: {'; '.join(done['ask'])}."
        return f"Follow voice-repair. {done['result']}"
    files = ", ".join(os.path.join(job["out"], f) for f in ("voice.wav", "words.json", "report.json"))
    if done.get("ask"):
        return f"Send {files} to the session{listen(done)}. Tell it: {'; '.join(done['ask'])}; or keep the take that was used. Wait for its answer."
    if done["listen"]:
        return f"Send {files} to the session{listen(done)}. It is not finished until a person has heard those places."
    return f"Finished. Hand over {files}."


def listen(report):
    return " with the places to listen to: " + "; ".join(f"{n['file']} at {n['start']:.2f} s" for n in report["listen"]) if report["listen"] else ""


def not_ready(job):
    """What the machine lacks for this job, or nothing."""
    if not shutil.which("ffmpeg"):
        return "ffmpeg is not installed"
    for k in ("whisper_model", "confirm_model"):
        if not os.path.exists(c.whisper_file(job[k])):
            return f"Whisper model {job[k]} is not installed"
    try:
        ollama_tts.check(job["host"], job["model"], job.get("voice") or None)
    except SystemExit:
        return "the engine check failed; its message is printed above"
    return ""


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
    job, wrong = read_job(example, "audition")
    assert not wrong and "voice" in read_job(example, "record")[1][0], wrong
    bad = dict(job, lodness=-16, takes="3", host="<host>", lines=[{"say": "Hi.", "pause": 1}, {"after": 1}])
    del bad["rate"]
    limits = "\n".join(wrong_keys(dict(job, max_gap=0.5, channels=6, pace=[190, 120]), "audition"))
    assert all(k in limits for k in ('"channels" is 1', '"pace" must be two', 'line 1: "after" is longer')), limits
    text = "\n".join(wrong_keys(bad, "record"))
    assert all(k in text for k in ('"rate" is missing', '"lodness" is not', '"takes" must', '"host" still', 'line 1: "pause"', 'line 2: "say"')), text
    with tempfile.TemporaryDirectory() as d:
        path, ok = os.path.join(d, "job.json"), lambda job: ""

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
        assert next_step(path, ok).startswith("Copy ") and put(takes=0).startswith("Fix ") and " audition " in put(takes=3)
        assert next_step(path, lambda job: "no ffmpeg").startswith("Stop ")
        assert "Do not choose it yourself" in did("o/audition", "audition", exit=0) and " record " in put(voice="Zoey")
        assert did("o", "record", exit=1, ask=[]).startswith("Follow voice-repair")
        step = did("o", "record", exit=1, ask=["passage 1: FAIL in 4 of 4 takes at this word: crust"])
        assert step.startswith("Stop; do not record again") and "crust" in step
        assert "at this word: crust" in did("o", "record", exit=3, ask=["passage 1: FAIL in 4 of 5 takes at this word: crust"], listen=[{"file": "voice.wav", "start": 1}])
        put(pace=[140, 180])
        step = did("o", "record", exit=1, ask=[], words_per_minute=186, seconds=20)
        assert step.startswith("Stop; do not record again") and "186 words per minute, wanted 140 to 180" in step and "repair" not in step, step
        assert put(pace=[140, 190]).startswith("Finished")  # the session accepts it: nothing is recorded again
        assert "a person has heard" in did("o", "record", exit=3, listen=[{"file": "voice.wav", "start": 1}])
        assert did("o", "record", exit=0).startswith("Finished") and " record " in put(loudness=-18)  # a changed job is not finished
    with tempfile.TemporaryDirectory() as d:
        job = {"voice": "x", "out": d, "takes": 1, "max_takes": 3, "loudness": -16, "true_peak": -1.5, "rate": 48000, "channels": 2, "max_gap": 1.5, "pace": [10, 400], "lines": lines}
        code = record(job, speak, check)
        r = json.load(open(os.path.join(d, "report.json")))
        assert code == (3 if r["listen"] else 0), (code, r["listen"])
        assert r["passages"][0]["tried"] == 2 and r["passages"][0]["used"] == "p01_take2.wav" and r["passages"][0]["takes"][0]["verdict"] == "FAIL", r
        assert abs(r["master"]["loudness_lufs"] + 16) <= 0.5 and r["master"]["true_peak_dbtp"] <= -1.5
        x, rate = c.read_wav(os.path.join(d, "voice.wav"))
        gaps = [(b - a) / rate for a, b in quiet_runs(x, rate, 0.15)]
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
        short = dict(job, lines=[{"say": "One two three."}], takes=2, max_takes=2)
        saved = lambda: json.load(open(os.path.join(d, "report.json"), encoding="utf-8"))  # noqa: E731
        assert record(short, speak, slip([2])) == 3 and saved()["passages"][0]["used"] == "p01_take2.wav"  # the next usable take
        path, short = os.path.join(d, "job.json"), dict(read_job(example, "status")[0], **short)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(short, f)
        assert record(short, speak, slip([])) == 1 and "no usable take got word times" in saved()["ask"][0]
        assert next_step(path, lambda job: "").startswith("Stop; do not record again")
        class Hears:
            def __init__(self, text): self.text = text
            def transcribe(self, y, **k):
                return {"segments": [{"words": [{"word": " " + w, "start": 0.55 + 0.35 * n, "end": 0.9 + 0.35 * n, "probability": 0.9} for n, w in enumerate(self.text.split())]}]}
        wrong, right = lambda: Hears("One too three."), lambda: Hears("One two three.")
        assert record(short, speak, slip([1, 2]), (wrong, right)) != 1 or "words per minute" in saved()["result"]  # the other model's words
        assert [w["word"] for w in json.load(open(os.path.join(d, "words.json"), encoding="utf-8"))] == ["One", "two", "three."]
        assert record(short, speak, slip([1, 2]), (wrong, wrong)) == 1 and "voice.wav got no word times" in saved()["ask"][0]
        assert next_step(path, lambda job: "").startswith("Stop; do not record again")
        always = lambda x, sr_, t: ([("dropout", 0, 0, "")], [])  # noqa: E731
        assert record(job, speak, always) == 1 and json.load(open(os.path.join(d, "report.json")))["passages"][0]["tried"] == 3
    print("voice_run selftest: a broken take is voiced again, the limit stops the loop, bad keys are named, status gives each next step, pauses and loudness are right")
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
    except SystemExit as e:  # ollama_tts.py ends with 3 when Ollama is not reachable; here 3 means LISTEN
        code = 2 if e.code == 3 else e.code
    except ValueError as e:  # a take that cannot be read or matched to the script
        print(f"voice_run: {e}", file=sys.stderr)
        code = 1
    sys.exit(code)

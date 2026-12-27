"""Try to get past every gate of movie.py, and join two shots with a voice. No Blender: the scene work is stood in for."""
import contextlib
import glob
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import wave

import movie
from frames import png

TEMPLATE = '''"""A template."""
# CHANGE STEPS: one step for each spoken line
STEPS = [("FILL IN", "Ball")]
# END
def build(mute=False):
    # CHANGE MARK: a hat, or only: hat = None
    hat = 1
    # END
    return STEPS
'''
PLAN = "Goal: See both\nStills approved by: Alex\nScene code may run on this machine, says: Kim\n"
SAY = [{"shot": "01", "say": "The *sun* is hot.", "after": 0.5}, {"shot": "02", "say": "The *moon* is cold.", "after": 0.5}]
RATE = 24000
WARNING = "20 framing: Ball size: frame 1 (1 frame(s)): 2.00 m tall, planned 1"


def selftest():
    asked = []
    assert movie.loose_parts([]) == [] and "Rod, Piston" in movie.loose_parts(["Rod", "Piston"])[0]["ask"]
    near = [{"object": "Mill", "frames": [1, 50]}, {"object": "Gear", "frames": [80, 120]}, {"object": "Axle", "frames": [80, 120]}]  # CLOSE from frame 50
    assert [q["ask"][13:] for q in movie.cut_off(near, [1, 40, 60, 90, 120])] == ["Mill cut off by the edge of picture 1, 40?", "Gear or Axle cut off by the edge of picture 90, 120?"]
    assert not movie.cut_off(near, [60, 70])
    for rows in ([{"object": "Mill"}], [{"object": "Mill", "frames": [1, 9]}, {"object": "Mill", "frames": [60, 90]}]):  # one subject: always
        assert [q["ask"] for q in movie.cut_off(rows, [1, 40])] == ["Is a part of Mill cut off by the edge of a picture?"]

    assert not movie.cut_off([{"object": "Mill", "frames": [1, 9]}], [40], True)  # a close view shows a piece of it

    def do(*argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = movie.main(list(argv))
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def ok(*argv):
        code, out = do(*argv)
        assert code == 0, f"{argv}: {out}"
        return out

    def refused(name, *argv, why):
        code, out = do(*argv)
        assert code == 2 and "REFUSED" in out and why in out and "NEXT: " in out, f"{name}: exit {code}: {out}"
        asked.append(name)
        print(f"ok  refused: {name}")

    fault = {"on": False, "warn": True}

    def fake_check(m, s, h):
        os.makedirs(m.work(s), exist_ok=True)
        write(os.path.join(m.work(s), "checks.json"), "{}")
        found = [movie.finding("FAIL", f"1 support: Ball: frame {len(asked)} (1 frame(s)): +0.1 m from 0", [])] * fault["on"]
        found += [movie.finding("WARN", WARNING, [])] * fault["warn"]
        return {"check": {"hash": h, "ok": not fault["on"], "found": found}}

    def fake_sheet(kind):
        return {"id": f"01-{kind}-1", "file": "x.png", "code": movie.sha("4821"), "answers": None, "about": "", "questions": [movie.ask("Is a part cut off?", "no", "move it"), movie.ask("Frame 3: can you read it?", "yes", "shorten it")]}

    def fake_stills(m, s, h):
        return {"stills": {"hash": h, "sheets": [{**fake_sheet("stills"), "id": f"{s}-stills-1"}]}}

    def fake_render(m, s, h):
        """Dark frames that turn bright on the frame of the starred word."""
        folder, v = os.path.join(m.work(s, h), "frames"), m.voice()[s]
        os.makedirs(folder, exist_ok=True)
        cue = next(iter(v["cues"].values()))
        for f in range(1, v["frames"] + 1):
            png(os.path.join(folder, f"{f:05d}.png"), lambda x, y, f=f: (230,) * 3 if cue <= f < cue + 6 else (30, 40, (f * 3) % 60), 64, 36)
        return {"render": {"hash": h, "ok": True, "found": [], "sheets": [{**fake_sheet("motion"), "id": f"{s}-motion-1"}]}}

    kept = dict(movie.STAGES), movie.INLINE, movie.TEMPLATES
    movie.INLINE = True
    movie.STAGES.update(check=fake_check, stills=fake_stills, render=fake_render,
                        sources=lambda m, s, h: {"sources": {"hash": movie.sha(movie.data(m.path("shots", s, "facts.json"))), "ok": True, "found": []}})
    try:
        with tempfile.TemporaryDirectory() as d:
            movie.TEMPLATES = os.path.join(d, "templates")
            os.makedirs(movie.TEMPLATES)
            write(os.path.join(movie.TEMPLATES, "ball.py"), TEMPLATE)
            p = os.path.join(d, "film")
            scene = os.path.join(p, "shots", "01", "scene.py")
            refused("a template that does not exist", "new", p, "--shots", "cube", "--size", "64x36", "--fps", "24", why="no template")
            refused("a picture of no size", "new", p, "--shots", "ball", "--size", "0x0", "--fps", "24", why="two even numbers")
            refused("a picture taller than wide", "new", p, "--shots", "ball", "--size", "36x64", "--fps", "24", why="taller than wide")
            with tempfile.TemporaryDirectory(dir="/private/var/tmp") as bad:  # a place where the wrapper lets nothing run
                wrapper = os.path.join(movie.BUILD, "blender_sandbox.sh")
                user = movie.temp_folders()[-1]
                os.symlink(bad, os.path.join(d, "link"))
                for place in (d, bad, "/private/tmp", user, os.path.dirname(user), os.path.join(d, "link")):  # the wrapper and movie.py agree; no Blender starts
                    said = subprocess.run([wrapper, place, "--version"], env={**os.environ, "BLENDER": "/usr/bin/true"}, capture_output=True, text=True)
                    assert ("not inside a temp folder" not in said.stderr) == movie.allowed(place), (place, said.stderr)
                away = {**os.environ, "TMPDIR": bad}

                def there(*argv):
                    r = subprocess.run([movie.sys.executable, movie.__file__, *argv], env=away, capture_output=True, text=True)
                    assert r.returncode == 2 and "REFUSED: scratch files would go in" in r.stdout and "/private/tmp or " + user in r.stdout and "TMPDIR" in r.stdout, r.stdout + r.stderr
                there("new", p, "--shots", "layers", "--size", "64x36", "--fps", "24")
                assert not os.path.exists(p) and not os.listdir(bad), "a refused movie left something behind"
                ok("new", p, "--shots", "ball,ball", "--size", "64x36", "--fps", "24")
                kept_rule = movie.temp_folders, tempfile.tempdir
                try:  # a scratch folder of before, in a place that is not allowed now
                    movie.temp_folders, tempfile.tempdir = (lambda: [os.path.realpath(bad)]), bad
                    assert movie.Movie(p).scratch.startswith(os.path.realpath(bad))
                finally:
                    movie.temp_folders, tempfile.tempdir = kept_rule
                assert not movie.Movie(p).scratch.startswith(os.path.realpath(bad)), "the old scratch folder was kept"
                before = set(glob.glob(os.path.join(tempfile.gettempdir(), "movie-*")))
                write(os.path.join(d, "file"), "")
                assert do("new", os.path.join(d, "file"), "--shots", "ball", "--size", "64x36", "--fps", "24")[0] == 2
                assert not [x for x in set(glob.glob(os.path.join(tempfile.gettempdir(), "movie-*"))) - before if os.path.isdir(x)], "a failed new left a scratch folder"
                shutil.rmtree(movie.Movie(p).scratch)  # the system cleared it
                there("status", p)
            print("ok  a TMPDIR where Blender may not write is refused at once, by the wrapper's own rule")
            assert " done" not in ok("status", p)  # nothing has run yet
            refused("blanks in the plan", "check", p, "01", why="FILL IN")
            write(os.path.join(p, "plan.md"), PLAN)
            write(os.path.join(p, "lines.json"), json.dumps(SAY))
            for s in ("01", "02"):
                write(os.path.join(p, "shots", s, "scene.py"), TEMPLATE.replace("FILL IN", s))
                write(os.path.join(p, "shots", s, "facts.json"), "[]")
            assert " done" not in ok("status", p)
            refused("no voice yet", "check", p, "01", why="lines.json is new")
            for text in ("", "Scene code may run on this machine, says:\n| 01 | Kim |\n", "Scene code may run on this machine, says: nobody, ask first\n", "Scene code may run on this machine, says: no\n"):
                write(os.path.join(p, "plan.md"), PLAN[:PLAN.index("Scene")] + text)
                refused(f"scene code that nobody allowed: {text.strip()!r}", "check", p, "01", why="does not name anybody")
            nobody = ("pending", "TODO", "to do", "TBA", "NA", "n.a.", "N/A", '"nobody"', "(nobody)", "**nobody**", "`none`", "- none", "not-yet", "to be decided", "waiting for the owner", "later", "yes", "<name>", "?", "No Min-woo")
            real = ("Min-woo No", "Nora", "Noah Kim", "Nathan", "Todd", "Tobias", "Askja", "Yesenia", "Okan", "the owner", "Leah", "Teamo", "Ana (owner)", "\u041d\u0438\u043d\u0430", "\u91ce\u53e3")
            for text in nobody + real:
                write(os.path.join(p, "plan.md"), PLAN.replace("Kim", text))
                assert movie.named(movie.Movie(p), movie.CODE) == (text if text in real else None), text
            for text in ("team", "Team", "the team", "team lead", "team-lead-x", "the lead", "my lead", "leader", "an agent", "**team**"):
                write(os.path.join(p, "plan.md"), PLAN.replace("Kim", text).replace("Alex", "team"))
                m = movie.Movie(p)
                assert movie.named(m, movie.STILLS) == "team" and movie.named(m, movie.CODE) is None, text
            write(os.path.join(p, "plan.md"), PLAN.replace("Kim", "team lead"))
            refused("scene code allowed by a lead", "check", p, "01", why="only that person can allow it, in your own session")
            write(os.path.join(p, "plan.md"), PLAN.replace("Kim", "No Min-woo"))
            refused("scene code allowed by a word that reads like nobody", "check", p, "01", why="write its first word last")
            print("ok  names: words in place of a name are not one; Nora, Todd and Min-woo No are")
            write(os.path.join(p, "plan.md"), PLAN)

            # a real voice: a tone for each word, and the time of each word
            words = [(0.5, "The"), (0.75, "sun"), (1.0, "is"), (1.25, "hot"), (2.05, "The"), (2.3, "moon"), (2.55, "is"), (2.8, "cold")]
            voice, times = os.path.join(p, "voice.wav"), os.path.join(p, "words.json")  # the author's own files, under the most likely names
            tone(voice, [t for t, w in words if w in ("sun", "moon")], 3.6)
            write(times, json.dumps([{"word": w, "start": t, "end": t + 0.2} for t, w in words]))
            refused("a voice without word times", "voice", p, "--file", voice, why="time of every word")
            write(os.path.join(d, "bad.json"), json.dumps([{"word": "Hello", "start": 0, "end": 1}]))
            refused("word times of another text", "voice", p, "--file", voice, "--times", os.path.join(d, "bad.json"), why="where the word times say")
            import sys
            sys.path.append(movie.BUILD)
            import voice_draft
            draft = os.path.join(d, "draft.wav")
            voice_draft.save(voice_draft.np.zeros(RATE, "<i2"), draft)
            refused("the draft voice as a real one", "voice", p, "--file", draft, "--times", times, why="draft voice")
            mine = [movie.data(x) for x in (voice, times)]
            for _ in range(2):  # the same command works again
                ok("voice", p, "--file", voice, "--times", times)
            assert [movie.data(x) for x in (voice, times)] == mine, "a file of the author was changed"
            for lost in ("the lines", "the working copy"):  # a finished voice is asked for again: the command as printed never makes a draft
                m = movie.Movie(p)
                if lost == "the lines":
                    m.state["voice"]["lines"] = "x"
                else:
                    m.state["voice"]["wav"] = "x"
                line = next(d for w, _, _, d in movie.todo(m) if w == "voice")
                assert line.split("   ")[0].endswith("--file <voice> --times <words.json>") and "a draft takes its place" in line, (lost, line)

            refused("sources skipped", "check", p, "01", why="sources")
            for s in ("01", "02"):
                ok("sources", p, s)
            refused("check skipped", "stills", p, "01", why="never checked")
            for s in ("01", "02"):
                ok("check", p, s)
            refused("stills skipped", "render", p, "01", why="no stills")
            ok("stills", p, "01")
            refused("still sheets not looked at", "render", p, "01", why="looked")

            # --workers can only lower the number, and reaches the background work
            m, free, seen = movie.Movie(p), movie.os.cpu_count, []
            try:
                movie.os.cpu_count = lambda: 64
                most = movie.workers(m)
                for n in (1, 2, 3, 99):
                    m.workers = n
                    assert movie.workers(m) == min(n, most), (n, most)

                # each stage keeps to it: count the processes at work at the same time
                d1, real_run, lock, now = m.work("01", m.hash("01")), movie.run, threading.Lock(), []
                v = m.voice()["01"]

                def fake_run(cmd, log, **more):
                    with lock:
                        now.append(1)
                        peak[0] = max(peak[0], len(now))
                    time.sleep(0.05)
                    with lock:
                        now.pop()
                    if stage == "check":
                        write(os.path.join(d1, "checks.json"), '{"talking": ["Kim"]}')
                        return 0, f"PROBE PASSED\nSCENE frames 1-{v['frames']}, {v['fps']} fps, {v['size'][0]}x{v['size'][1]}\n"
                    return 1, "FAIL a stand-in\n"
                shows = {str(f): {"show": {}, "keys": {}} for f in range(1, v["frames"] + 1)}
                for stage, work in (("check", movie.do_check), ("stills", movie.do_stills), ("render", movie.do_render)):
                    if stage == "stills":
                        write(os.path.join(d1, "scene.json"), json.dumps({"frames": shows, "labels": []}))
                        write(os.path.join(d1, "checks.json"), json.dumps({"frames": [1, v["frames"]], "in_frame": [{"object": "Ball"}, {"object": "Kim"}], "falling": [], "attached": [], "facts": [], "talking": [], "vehicles": []}))
                    for n, most_now in ((1, 1), (None, 2 if stage == "check" else min(2, most))):
                        m.workers, peak = n, [0]
                        movie.run = fake_run
                        try:
                            with contextlib.redirect_stdout(io.StringIO()):
                                work(m, "01", m.full("01") if stage == "check" else m.hash("01"))
                        finally:
                            movie.run = real_run
                        assert peak[0] == 1 if n else peak[0] >= most_now, (stage, n, peak)
                os.remove(os.path.join(m.scratch, "sandbox-ok"))
            finally:
                movie.os.cpu_count = free
            refused("no worker at all", "stills", p, "01", "--workers", "0", why="--workers 0")

            class Seen(subprocess.Popen):
                def __init__(self, cmd, **more):
                    seen.append(cmd[2:])
                    super().__init__(["/usr/bin/true"], **more)
            real, work = subprocess.Popen, movie.background
            try:
                movie.INLINE, movie.subprocess.Popen = False, Seen
                refused("a stop of the background work", "stills", p, "01", "--workers", "1", why="stopped before its end")
                movie.background = lambda m: seen.append(m.workers)
                assert do(*seen[0])[0] == 0 and seen[1] == 1, seen
            finally:
                movie.INLINE, movie.subprocess.Popen, movie.background = True, real, work
            print("ok  --workers lowers the number of processes, never raises it")
            refused("a wrong code from the picture", "look", p, "01-stills-1", "1111", "no,yes", why="not the code")
            refused("too few answers", "look", p, "01-stills-1", "4821", "no", why="2 questions")
            refused("a fault without its frame", "look", p, "01-stills-1", "4821", "yes,yes", why="which frame")
            ok("look", p, "01-stills-1", "4821", "no,yes")
            refused("approval before all stills", "approve", p, "Alex: yes", why="nothing to approve")
            refused("render without approval", "render", p, "01", why="not approved")

            write(scene, TEMPLATE.replace("FILL IN", "new words"))
            refused("a scene changed after its check", "stills", p, "01", why="changed after the last check")
            write(scene, TEMPLATE.replace("FILL IN", "new words").replace("return STEPS", "return []"))
            refused("a change outside the marked parts", "check", p, "01", why="outside its marked parts")
            write(scene, TEMPLATE.replace("FILL IN", "new words").replace("    # CHANGE MARK: a hat, or only: hat = None\n    hat = 1\n    # END\n", ""))
            refused("a marked part taken out, or a scene from an older template", "check", p, "01", why="has no marked part MARK")
            assert "--silent" not in do("status", p)[1]
            for t in sorted(glob.glob(os.path.join(kept[2], "*.py"))):  # a lost END: the part below it is still there, and nobody says that it is gone
                now = movie.data(t).decode()
                write(os.path.join(movie.TEMPLATES, "ball.py"), now)
                ends = [e.start() for e in re.finditer(r"(?m)^ *# END$", now)]
                assert ends, t
                for e in ends:
                    write(scene, now[:e] + now[e:].replace("# END\n", "", 1))
                    code, out = do("check", p, "01")
                    assert code == 2 and "outside its marked parts" in out and "the # END above it" in out and "has no marked part" not in out, f"{t}, line {now[:e].count(chr(10)) + 1}: {out}"
            print("ok  refused: a marked part that lost its END, for each one in every template")
            write(os.path.join(movie.TEMPLATES, "ball.py"), TEMPLATE)

            fault["on"] = True  # one discovery and three failed repairs
            for n in range(4):
                write(scene, TEMPLATE.replace("FILL IN", f"try {n}"))
                code, out = do("check", p, "01")
                assert code == 1, out
            refused("a fifth try at the same fault", "check", p, "01", why="3 repairs of the same fault")
            fault["on"] = False
            ok("answer", p, "STOP", "Alex says to lower the ball")
            for s in ("01", "02"):
                if s == "01":
                    ok("check", p, s)
                ok("stills", p, s)
                ok("look", p, f"{s}-stills-1", "4821", "no,yes" if s == "02" else "yes@3,yes")
            refused("an approval that is only the placeholder", "approve", p, "<name>: <their words>", why="really said")
            refused("an approval by somebody else", "approve", p, "Sam: fine", why="really said")
            for who, words in (("team-lead-x", "team: yes"), ("Team Rocket", "rock: yes"), ("teams", "team: yes")):  # only the exact word team skips it
                write(os.path.join(p, "plan.md"), PLAN.replace("Alex", who))
                refused(f"render without the approval of {who}", "render", p, "01", why=f"not approved by {who}")
                refused(f"half the name of {who}", "approve", p, words, why="really said")
            for line, words in (("the owner", "the: ok"), ("Ana Maria", "Ana: ok"), ("Alex", "Alex:")):
                write(os.path.join(p, "plan.md"), PLAN.replace("Alex", line))
                refused(f"{words!r} for {line!r}", "approve", p, words, why="whole name")
            for text, what in ((PLAN.replace(" Alex", ""), "empty"), (PLAN.replace(" Alex\n", "\nteam\n"), "with team on the line below"), (PLAN.replace("Alex", "nobody"), "nobody")):
                write(os.path.join(p, "plan.md"), text)
                refused(f"stills approved by: {what}", "render", p, "01", why="Stills approved by")
                refused(f"the name below approves: {what}", "approve", p, "Scene code may run on this machine, says: Kim", why="Stills approved by")
            for who in ("team", " Team "):
                write(os.path.join(p, "plan.md"), PLAN.replace("Alex", who))
                assert not [w for w, *_ in movie.todo(movie.Movie(p)) if w == "approve"], who
            write(os.path.join(p, "plan.md"), PLAN + "| 01 | A hot ball |\n| 02 | A cold ball |\n")
            film = lambda: [w for w in movie.open_warnings(movie.Movie(p), ["01", "02"]) if w["shot"] == "all"]  # noqa: E731
            assert len(film()) == 1 and "together" in ok("status", p) and "A cold ball" in ok("status", p)  # before any render
            ok("answer", p, film()[0]["id"], "shot 01 hot and shot 02 cold")
            assert not film()
            plan = movie.data(os.path.join(p, "plan.md")).decode()
            write(os.path.join(p, "plan.md"), plan.replace("A cold ball", "A blue ball"))
            assert len(film()) == 1  # another plan is asked about again
            ok("approve", p, "Alex: looks good")
            for s in ("01", "02"):
                ok("render", p, s)
            refused("warnings without an answer", "export", p, why="has no answer")
            ids = [w["id"] for w in movie.open_warnings(movie.Movie(p), ["01", "02"])]
            assert len(set(ids)) == 4, ids  # the whole film, the same warning in both shots, and one seen in a picture
            refused("an answer without a reason", "answer", p, ids[0], "ok", why="at least 4 words")
            refused("a claim that it is fixed", "answer", p, ids[0], "fixed it in the scene", why="still finds it")
            for i in ids:
                ok("answer", p, i, "the ball is meant to be large")
            refused("rendered pictures not looked at", "export", p, why="looked")
            for s in ("01", "02"):
                ok("look", p, f"{s}-motion-1", "4821", "no,yes")

            state = os.path.join(p, "movie.json")
            before = movie.data(state)
            write(state, before.decode().replace('"ok": true', '"ok": false', 1))
            refused("movie.json changed by hand", "status", p, why="by hand")
            with open(state, "wb") as f:
                f.write(before)
            copy = movie.Movie(p).wav
            sound = movie.data(copy)
            with open(copy, "ab") as f:
                f.write(b"x")
            refused("another voice file put in place", "export", p, why="copy of the voice is gone or was changed")
            with open(copy, "wb") as f:
                f.write(sound)
            code, out = do("export", p, "--force")
            assert code == 2 and "unrecognized" in out, out

            listed, src = ok("calls"), movie.data(os.path.join(movie.BUILD, "stage.py")).decode()
            keys = {k for names in re.findall(r"def (?:paint|add)\(self, name, ([^)]*(?:\([^)]*\)[^)]*)*)\):", src) for k in re.findall(r"(\w+)=", names)}
            for k in ("rough", "glow", "flat", "shell", "line", "shadow", "patch", "role"):
                assert k in keys and k in listed, f"calls: {k}"

            # facts that no number decides are one sheet of questions, not one warning each
            eye = "WARN 15 facts: row 2: frame 1 (1 frame(s)): no exact check: a reviewer compares it with the source\n  cause:  x\n"
            assert not movie.read_findings(eye, 0, "")
            assert [w["more"] for w in movie.read_findings(f"WARN {WARNING}\n  cause:  y\n" + eye, 0, "")] == [["  cause:  y"]]  # its lines go with it
            eye = {"shown": "true", "id": "row 2", "claim": "It is hot", "quote": "the sun is hot", "check": "eye"}
            png(os.path.join(d, "00001.png"), lambda x, y: (9, 9, 9), 64, 36)
            one = movie.facts_sheet(movie.Movie(p), "01", [1], d, d, {"facts": [eye, {**eye, "id": "row 3", "check": "note"}, {"id": "row 4", "check": {"kind": "count"}}]})
            assert [q["ask"][:5] for q in one["questions"]] == ["Row 2", "Row 3"]
            assert movie.facts_sheet(movie.Movie(p), "01", [1], d, d, {"facts": []}) is None

            last = movie.motion_sheet(movie.Movie(p), "02", 1, [1], d, d, True)["questions"][-1]["ask"]
            assert "A blue ball" in last and "See both" not in last and "hot ball" not in last, last  # the shot's own row, not the goal of the film

            answers_stay(d, p)

            # changing one shot leaves the other one's work in place
            two = os.path.join(p, "shots", "02", "scene.py")
            old = movie.data(two)
            write(two, TEMPLATE.replace("FILL IN", "changed"))
            assert {s for w, s, _, _ in movie.todo(movie.Movie(p)) if w in ("check", "stills", "render")} == {"02"}
            with open(two, "wb") as f:
                f.write(old)

            write(os.path.join(p, "final.md"), "my notes")
            ok("export", p)
            assert movie.data(os.path.join(p, "final.md")) == b"my notes", "a file of the author was changed"
            m = movie.Movie(p)
            v, film = m.voice(), os.path.join(p, "final-2.mp4")
            total = v["01"]["frames"] + v["02"]["frames"]
            files = [os.path.join(m.work(s), "frames", f"{f:05d}.png") for s in ("01", "02") for f in range(1, v[s]["frames"] + 1)]
            assert len(files) == total and all(os.path.samefile(a, os.path.join(m.scratch, "all", f"{n:05d}.png")) for n, a in enumerate(files, 1)), "a frame is missing or repeated at the cut"
            assert not os.path.exists(os.path.join(m.scratch, "all", f"{total + 1:05d}.png"))
            print(f"ok  joined: {v['01']['frames']} + {v['02']['frames']} frames, none missing or repeated at the cut")
            flashes, tones = starts(film)
            assert len(flashes) == len(tones) == 2 and all(abs(a - b) < 1.5 / 24 for a, b in zip(flashes, tones)), (flashes, tones)
            print(f"ok  in step in the video: pictures change at {flashes} s, their words begin at {tones} s")
            report = movie.data(film[:-4] + ".md").decode()
            assert "watch the labels" in report and "the mouth" not in report, report  # nobody speaks on the screen
            assert "- The plan: not checked by a stronger model." in report and "- The stills: not checked by a stronger model." in report  # nobody was asked, and nothing waited for it
            assert WARNING in report and "the ball is meant to be large" in report
            assert "finished" in ok("status", p)

            # the same through a real background process: the next command is not the one just done
            movie.INLINE = False
            write(os.path.join(p, "shots", "01", "facts.json"), '[{"words": "Title", "check": "plain"}]')
            out = ok("sources", p, "01")
            assert "sources 01: passed" in out and "check" in out[out.index("NEXT: "):] and "sources" not in out[out.index("NEXT: "):], out
            movie.INLINE = True
            write(os.path.join(p, "shots", "01", "facts.json"), "[]")
            print("ok  background work: its result is there for the next command")

            # the same on a machine so busy that the background process starts late
            class Late(subprocess.Popen):
                def __init__(self, cmd, **more):
                    super().__init__(["/bin/sh", "-c", 'sleep 1.5; exec "$@"', "sh", *cmd], **more)
            movie.INLINE, real = False, subprocess.Popen
            write(os.path.join(p, "shots", "01", "facts.json"), '[{"words": "Other", "check": "plain"}]')
            try:
                movie.subprocess.Popen = Late
                out = ok("sources", p, "01")
            finally:
                movie.subprocess.Popen, movie.INLINE = real, True
            assert "sources 01: passed" in out, out
            write(os.path.join(p, "shots", "01", "facts.json"), "[]")
            print("ok  background work that starts late is waited for")

            # odd folder names: a changed scene is still noticed, and each printed command works as it stands
            for name in ("take [1]", "a;echo INJECTED", "it's", "x__pycache__"):
                q = os.path.join(d, name)
                ok("new", q, "--shots", "ball", "--size", "64x36", "--fps", "24", "--silent")
                write(os.path.join(q, "plan.md"), PLAN)
                write(os.path.join(q, "lines.json"), '[{"shot": "01", "seconds": 2}]')
                write(os.path.join(q, "shots", "01", "facts.json"), '[{"words": "Title", "check": "plain"}]')
                write(os.path.join(q, "shots", "01", "scene.py"), TEMPLATE.replace("FILL IN", "x"))
                for _ in range(2):  # voice, then sources
                    line = ok("status", q).strip().split("NEXT: ")[-1]
                    words = subprocess.run(["/bin/sh", "-c", f"set -- {line.split('   ')[0]}; printf '%s\\n' \"$@\""], capture_output=True, text=True).stdout.splitlines()
                    assert words[:1] == ["python3"] and words[3] == q, (line, words)  # what a shell makes of it
                    ok(*words[2:])
                ok("check", q, "01")
                write(os.path.join(q, "shots", "01", "scene.py"), TEMPLATE.replace("FILL IN", "y"))
                refused(f"a scene changed after its check, in {name!r}", "stills", q, "01", why="changed after the last check")
            write(os.path.join(q, "shots", "01", "scene.py"), TEMPLATE.replace("FILL IN", "x").replace("    # CHANGE MARK: a hat, or only: hat = None\n    hat = 1\n    # END\n", ""))
            refused("a silent movie from an older template", "check", q, "01", why="--fps, and --silent, then copy your marked parts, facts.json, lines.json and plan.md")

            # the second look: asked before the stills, at most one repeat, never a gate
            q, helper = os.path.join(d, "second"), "a fresh helper"
            ok("new", q, "--shots", "ball", "--size", "64x36", "--fps", "24", "--silent")
            write(os.path.join(q, "plan.md"), PLAN + "| 01 | A ball |\n")
            write(os.path.join(q, "lines.json"), '[{"shot": "01", "seconds": 2}]')
            write(os.path.join(q, "shots", "01", "facts.json"), '[{"claim": "It is hot", "words": "Hot"}]')
            write(os.path.join(q, "shots", "01", "scene.py"), TEMPLATE.replace("FILL IN", "Hot"))
            ok("voice", q)
            refused("advice before the checks", "advise", q, "plan", why="sources")
            ok("sources", q, "01")
            assert "advise" in ok("check", q, "01").split("NEXT: ")[-1]
            refused("an answer before the question", "advise", q, "plan", helper, "go", why="package was not made")
            out = ok("advise", q, "plan")
            text = movie.data(re.search(r"Read (.*ask\.md)", out)[1]).decode()
            assert all(x in text for x in ("See both", "A ball", '("Hot", "Ball")', "It is hot", "at most 3")) and "Alex" not in text and "Kim" not in text and d not in text, text
            refused("four things to fix", "advise", q, "plan", helper, "one", "two", "three", "four", why="1 to 3 things")
            refused("go and a thing to fix", "advise", q, "plan", helper, "go", "two", why="1 to 3 things")
            assert "--did" in ok("advise", q, "plan", helper, "Step 1: the ball is only told").split("NEXT: ")[-1]
            ok("advise", q, "plan", "--did", "Kept it, because the ball is there")
            assert "stills" in ok("status", q).split("NEXT: ")[-1]  # nothing was changed, so no repeat
            write(os.path.join(q, "shots", "01", "facts.json"), '[{"claim": "It is very hot", "words": "Hot"}]')  # corrected after --did
            ok("sources", q, "01")
            assert "the only repeat" in ok("check", q, "01")
            refused("an answer without a package of its own", "advise", q, "plan", helper, "go", why="package was not made")
            ok("advise", q, "plan")
            ok("advise", q, "plan", helper, "Go.")
            refused("a third look", "advise", q, "plan", why="its one repeat")
            ok("stills", q, "01")
            ok("look", q, "01-stills-1", "4821", "no,yes")
            for i in [w["id"] for w in movie.open_warnings(movie.Movie(q), ["01"])]:
                ok("answer", q, i, "the ball is meant to be large")
            assert "advise" in ok("status", q).split("NEXT: ")[-1]
            refused("stills that were cleared away", "advise", q, "stills", why="cleared away")
            png(os.path.join(d, "x.png"), lambda x, y: (9, 9, 9), 64, 36)
            with movie.Movie(q).change() as state:
                state["shots"]["01"]["stills"]["sheets"][0]["file"] = os.path.join(d, "x.png")
            ask = re.search(r"Read (.*ask\.md) and the pictures beside it", ok("advise", q, "stills"))[1]
            assert "- 01-stills-1.png" in movie.data(ask).decode() and sorted(os.listdir(os.path.dirname(ask))) == ["01-stills-1.png", "ask.md"]
            assert "approve" in ok("advise", q, "stills", "nobody", "the lead is away").split("NEXT: ")[-1]
            said = movie.advice_report(movie.Movie(q))
            assert "Done about it: Kept it" in said[0] and said[1].endswith(helper + ": go") and said[2] == "- The stills: not checked by a stronger model. the lead is away", said
            # two questions that read the same: the fault of the first one stays a fault. An answer that comes while a check runs stays too
            at = dict(movie.STAGES)
            with movie.Movie(q).change() as state:
                x = state["shots"]["01"]["stills"]["sheets"][0]
                x["questions"], x["answers"] = [x["questions"][1]] * 2, None
            assert "with 1 fault(s)" in ok("look", q, "01-stills-1", "4821", "no@30,yes")
            assert movie.Movie(q).shot("01")["stills"]["sheets"][0]["answers"] == ["no@30", "yes"]

            def busy_check(m, s, h):
                old = json.loads(json.dumps(m.shot(s)["stills"]))
                ok("look", q, "01-stills-1", "4821", "yes,no@31")
                return {**fake_check(m, s, h), "stills": old}
            movie.STAGES["check"] = busy_check
            ok("check", q, "01")
            movie.STAGES.update(at)
            assert movie.Movie(q).shot("01")["stills"]["sheets"][0]["answers"] == ["yes", "no@31"], "an answer was lost"

            change = movie.Movie.change

            @contextlib.contextmanager
            def late(self):  # a new sheet comes between reading the old one and writing the answers
                with change(self) as state:
                    state["shots"]["01"]["stills"]["sheets"][0]["code"] = movie.sha("9999")
                    yield state
            movie.Movie.change = late
            try:
                refused("answers for a sheet that was just made again", "look", q, "01-stills-1", "4821", "yes,yes", why="made again while you answered")
            finally:
                movie.Movie.change = change

            # what a line promises for the picture: it opens the check, not the voice, and the goal decides about the warning
            lines = lambda *c: write(os.path.join(q, "lines.json"), json.dumps([{"shot": "01", "seconds": 2, **({"changes": x} if x is not None else {})} for x in c]))  # noqa: E731
            shows = lambda text: write(os.path.join(q, "plan.md"), PLAN + (f"Shows: {text}\n" if text else ""))  # noqa: E731
            before = movie.Movie(q).full("01"), movie.Movie(q).hash("01")
            lines("the ball grows")
            m2 = movie.Movie(q)
            assert m2.full("01") != before[0] and m2.hash("01") == before[1] and "voice" not in [w for w, *_ in movie.todo(m2)]
            grows, none = "the ball grows", "nothing"
            for how, said, named_ in (("how it happens", [grows], ""), ("how it happens", [none], "1"), ("how it happens", [None], "1"), ("what it is", [none, None], ""), ("", [none, None], ""),
                                      ("how it happens", [none, grows, none], ""), ("how it happens", [None, grows, none, grows, ""], "1, 3, 5"), ("how it happens", [none, none], "1, 2"),
                                      ("how it happens", ["Nothing, a first look", "only the camera", "The camera moves closer.", "zoom in", "a label appears", "nothing changes on the screen", "nothing new", "No change."], "1, 2, 3, 4, 5, 6, 7, 8"),
                                      ("how it happens", ["only the camera and the sand grains move", "just the camera drops and the lid opens", "no water is left", "nothing is left of the ice"], "")):
                shows(how)
                lines(*said)
                got = movie.told_only(movie.Movie(q))
                assert (re.search(r"in line ([\d, ]+) nothing", got[0]["text"])[1] if got else "") == named_, (how, said, got)
            lines("the ball\n grows")
            assert movie.changes(movie.Movie(q), "01") == [grows]
            for wrong in ("how a ball grows", "\n", "\n- Shows: how it happens", "\nshows: how it happens"):  # only a plan without any such line is an old one
                shows(wrong)
                refused("a third choice", "sources", q, "01", why="neither of the two choices")
            shows("how it happens")
            lines(none)
            assert "line 1 nothing changes" in ok("status", q).split("NOW:")[1]
            ok("check", q, "01")  # it warns, and stops nothing
            ok("answer", q, movie.told_only(movie.Movie(q))[0]["id"], "this line is the first look")
            assert "nothing changes" not in ok("status", q).split("NOW:")[1]
            # a voice made before there were "changes" stays when they are added
            lines(None)
            with movie.Movie(q).change() as state:
                state["voice"]["lines"] = movie.sha(movie.data(os.path.join(q, "lines.json")))
            ok("status", q)
            lines(grows)
            assert "voice" not in [w for w, *_ in movie.todo(movie.Movie(q))], "a finished voice would be replaced by a draft"
            write(os.path.join(q, "lines.json"), '[{"shot": "01", "seconds": 2, "changes": 5}]')
            refused("changes that are no sentence", "status", q, why="one sentence")
            lines(None)
            shows("")

            # the warning blames only the template of a shot that has such a line
            mix = os.path.join(d, "mix")
            ok("new", mix, "--shots", "ball,ball", "--size", "64x36", "--fps", "24", "--silent")
            write(os.path.join(mix, "plan.md"), PLAN + "Shows: how it happens\n")
            write(os.path.join(mix, "lines.json"), json.dumps([{"shot": s, "seconds": 2, "changes": c} for s, c in (("01", "it grows"), ("02", "nothing"), ("02", "it melts"))]))
            for kinds, blamed in ((("sizes", "process"), False), (("process", "sizes"), True)):
                both = movie.Movie(mix)
                both.state["templates"] = dict(zip(("01", "02"), kinds))
                assert ("template sizes" in " ".join(movie.told_only(both)[0]["more"])) == blamed, kinds

            # a film that only tells how a thing forms
            stone = os.path.join(d, "stone")
            ok("new", stone, "--shots", "ball", "--size", "64x36", "--fps", "24", "--silent")
            plan = movie.data(os.path.join(stone, "plan.md")).decode()
            assert "Shows: FILL IN: how it happens | what it is" in plan
            plan = plan.replace("Goal: FILL IN", "Goal: A hard round stone ball grows inside soft sandstone when minerals glue the sand grains together").replace("Shows: FILL IN: how it happens | what it is", "Shows: how it happens")
            write(os.path.join(stone, "plan.md"), plan)
            write(os.path.join(stone, "lines.json"), json.dumps([{"shot": "01", "seconds": 2, "changes": c} for c in ("nothing", "the camera moves closer", "nothing", "a label appears", "nothing", "zoom out", "nothing")]))
            assert "in line 1, 2, 3, 4, 5, 6, 7 nothing" in movie.told_only(movie.Movie(stone))[0]["text"]

            # two shots, and stills of the first one made too early: the plan is still seen
            two = os.path.join(d, "two")
            ok("new", two, "--shots", "ball,ball", "--size", "64x36", "--fps", "24", "--silent")
            write(os.path.join(two, "plan.md"), PLAN)
            write(os.path.join(two, "lines.json"), '[{"shot": "01", "seconds": 2}, {"shot": "02", "seconds": 2}]')
            for s in ("01", "02"):
                write(os.path.join(two, "shots", s, "facts.json"), "[]")
                write(os.path.join(two, "shots", s, "scene.py"), TEMPLATE.replace("FILL IN", s))
            ok("voice", two)
            for s in ("01", "02"):
                ok("sources", two, s)
            ok("check", two, "01")
            assert " check " in ok("stills", two, "01").split("NEXT: ")[-1]
            assert " advise " in ok("check", two, "02").split("NEXT: ")[-1]
            print("ok  a second look: a package, go or 3 things, one repeat, and it stops nothing")

            assert {os.path.basename(t)[:-3] for t in glob.glob(os.path.join(kept[2], "*.py"))} == set(movie.MOVES), "each template says what moves in it"

            # a copy of a movie leaves the pictures of the original alone; the same movie, also when it was moved, keeps its own
            own, copy = movie.Movie(q).scratch, os.path.join(d, "copy")
            shutil.copytree(q, copy)
            other = movie.Movie(copy).scratch
            assert other != own and movie.Movie(copy).scratch == other and movie.Movie(q).scratch == own
            before = sorted(os.listdir(own))
            ok("voice", copy)
            ok("sources", copy, "01")
            ok("check", copy, "01")
            assert sorted(os.listdir(own)) == before
            os.rename(copy, copy + "-moved")
            assert movie.Movie(copy + "-moved").scratch == other
            with movie.Movie(q).change() as state:
                state["seen"] = {"01-stills-1": {}}
            shutil.copytree(q, copy)
            assert "seen" not in movie.Movie(copy).state and "seen" in movie.Movie(q).state
            other_case = os.path.join(d, "SECOND")
            if os.path.exists(other_case):  # not on a disk that tells upper from lower case
                assert movie.Movie(other_case).scratch == own == movie.Movie(q).scratch, "the same folder in another spelling lost its pictures"
            print("ok  a copied movie has a scratch folder of its own")

            # a draft voice can only make a file that says so
            with m.change() as state:
                state["voice"]["draft"], state["export"] = True, None
            ok("sources", p, "01")
            write(os.path.join(m.work("01"), "checks.json"), '{"talking": ["Kim"]}')
            ok("export", p)
            assert os.path.exists(os.path.join(p, "final-DRAFT.mp4")) and "watch the mouth and the labels" in movie.data(os.path.join(p, "final-DRAFT.md")).decode()
            print("ok  a draft voice gives final-DRAFT.mp4")
            speak, voice_draft.spoken = voice_draft.spoken, lambda *_: voice_draft.np.full(RATE, 3000, "<i2")
            try:
                out = ok("voice", p)
            finally:
                voice_draft.spoken = speak
            assert "was not used" in out and [movie.data(x) for x in (voice, times)] == mine, out
            print("ok  a draft leaves the finished voice of the author alone, and says so")
    finally:
        movie.STAGES.clear()
        movie.STAGES.update(kept[0])
        movie.INLINE, movie.TEMPLATES = kept[1:]
    print(f"movie selftest: {len(asked)} ways past the gates refused, two shots join, sound and picture agree")
    return 0


def answers_stay(d, p):
    """The same picture and the same fact keep their answers; a changed one is asked again."""
    row = {"claim": "It is hot", "source": "https://example.org/", "quote": "the sun is hot", "shown": "simplified", "note": "a", "words": "Hot"}
    facts, m = os.path.join(p, "shots", "01", "facts.json"), movie.Movie(p)
    kept = movie.data(facts)

    def seen(*rows):
        write(facts, json.dumps(rows))
        found = [movie.finding("WARN", "27 source: facts.json, row 1: the quote is not on the page", [])]
        movie.own(m, "01", found)
        return m.hash("01"), m.full("01"), found[0]["id"]
    first = seen(row)
    other = seen({**row, "note": "b"})
    assert other[0] == first[0] and other[1] != first[1] and other[2] == first[2], "a note that nobody sees: checked again, but no new picture and no new warning"
    assert seen({**row, "quote": "the sun is warm"})[0] == first[0] and seen({**row, "quote": "the sun is warm"})[2] != first[2]
    assert seen({**row, "words": "Warm"})[0] != first[0] and seen({**row, "shown": "not to scale"})[0] != first[0]  # both are on the screen
    with open(facts, "wb") as f:
        f.write(kept)

    eyes = [{"shown": "true", "id": f"row {n}", "claim": c, "quote": "the sun is hot", "source": [{"url": "https://example.org/"}], "note": "a", "check": k} for n, c, k in ((1, "It is hot", "eye"), (2, "It is round", "eye"), (3, "Its colour", "note"))]

    def made(facts, light=9):
        png(os.path.join(d, "00001.png"), lambda x, y: (light,) * 3, 64, 36)
        new = movie.facts_sheet(m, "01", [1], d, d, {"facts": facts})
        movie.carry(m, [new])
        return new
    one = made(eyes)
    assert one["answers"] is None and "kept" not in one
    copy = os.path.join(d, "seen.png")
    shutil.copyfile(one["file"], copy)
    m.state["seen"] = {one["id"]: {"file": copy, "at": "x", "said": dict(zip(movie.keys(one), ("yes", "voice", "yes")))}}
    assert made(eyes)["answers"] == ["yes", "voice", "yes"] == made(eyes, 10)["answers"]  # two renders of one scene differ by 1
    assert made([{**eyes[0], "note": "b"}, *eyes[1:]])["answers"] == ["yes", "voice", "yes"]
    assert made([{**eyes[2], "id": "row 1"}, {**eyes[0], "id": "row 2"}])["answers"] == ["yes", "yes"], "another number of the row is no other fact"
    for new, n in (([{**eyes[0], "claim": "It is cold"}, *eyes[1:]], 0), ([{**eyes[0], "number": "52 km"}, *eyes[1:]], 0), ([eyes[0], {**eyes[1], "quote": "the sun is round"}, eyes[2]], 1), ([eyes[0], {**eyes[1], "source": [{"url": "https://example.com/"}]}, eyes[2]], 1), ([*eyes[:2], {**eyes[2], "note": "b"}], 2)):
        got = made(new)
        assert got["answers"] is None and [q["ask"] for q in movie.open_questions(got)] == [got["questions"][n]["ask"]], "only the changed fact is asked again"
    got = made(eyes, 14)
    assert got["answers"] is None and len(movie.open_questions(got)) == 3, "another picture opens the whole sheet"
    twice = made([eyes[0], {**eyes[0], "id": "row 2"}])
    assert len(set(movie.keys(twice))) == 2 and twice["kept"] == ["yes", None], "two questions that read the same are two questions"
    print("ok  answers stay for the same picture and fact; a changed one is asked again")


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def tone(path, at, seconds):
    import array
    import math
    s = array.array("h", bytes(2 * int(seconds * RATE)))
    for t in at:
        for i in range(int(0.2 * RATE)):
            s[int(t * RATE) + i] = int(9000 * math.sin(i * 0.2))
    with wave.open(path, "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(s.tobytes())


def starts(film):
    """(times at which the picture turns bright, times at which sound begins) in a finished video, in seconds."""
    def raw(*args):
        return subprocess.run(["ffmpeg", "-v", "error", "-i", film, *args, "-"], capture_output=True, check=True).stdout
    light = raw("-vf", "scale=1:1:flags=area", "-pix_fmt", "gray", "-f", "rawvideo")
    sound = memoryview(raw("-ac", "1", "-ar", "8000", "-f", "s16le")).cast("h")
    loud = [max(map(abs, sound[i:i + 80])) > 2000 for i in range(0, len(sound), 80)]
    return ([round(i / 24, 2) for i in range(1, len(light)) if light[i] > 128 >= light[i - 1]],
            [round(i / 100, 2) for i in range(1, len(loud)) if loud[i] and not any(loud[max(0, i - 5):i])])

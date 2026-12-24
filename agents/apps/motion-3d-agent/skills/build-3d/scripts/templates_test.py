#!/usr/bin/env python3
"""Every template must build at any length and size, give the same checks.json twice, and answer wrong input in plain words.

Usage, in the sandbox: templates_test.py [-- <template> ...]
"""
import glob
import json
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "check-3d", "scripts")]
import make_checks  # noqa: E402
import sheet  # noqa: E402
from preflight import load, run  # noqa: E402

TEMPLATES = os.path.join(HERE, "..", "..", "explain-3d", "templates")


def shot(folder, source, rows, seconds=None, size=(1280, 720), fps=24):
    """Write a shot as movie.py does: scene.py, facts.json and the voice.json of a silent movie."""
    path = os.path.join(folder, "scene.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    with open(os.path.join(folder, "facts.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    if seconds:
        steps = {}
        exec(re.search(r"(?ms)^STEPS = .*?(?=^# END)", source)[0], steps)
        n, long = len(steps["STEPS"]), round(seconds * fps)
        with open(os.path.join(folder, "voice.json"), "w", encoding="utf-8") as f:
            json.dump({"fps": fps, "frames": n * long, "size": size, "cues": {}, "mouth": [0.0] * n * long,
                       "lines": [[k * long + 1, (k + 1) * long, ""] for k in range(n)]}, f)
    return path


def refused(what, folder, source, rows, *say, **more):
    try:
        make_checks.make(load(shot(folder, source, rows, **{"seconds": 4, **more})))
    except (ValueError, NameError) as e:
        assert all(s in str(e) for s in say), f"{what}: {e}"
        print(f"ok  refused: {what}")
        return
    raise AssertionError(f"accepted: {what}")


def ready_parts(folder):
    """Every ready thing of parts.py passes every rule beside a person, and wrong comparisons in captions are found."""
    import parts
    with open(os.path.join(TEMPLATES, "sizes.py"), encoding="utf-8") as f:
        source = re.sub(r'(?m)^PLACE = .*$', 'PLACE = "outdoors"', re.sub(r'(?m)^MEASURE = .*$', 'MEASURE = "height"', f.read()))
    things = {**{k.capitalize(): "P.animal" for k in parts.KINDS}, "Door": "P.door", "House": "P.house",
              "Mountain": "P.mountain", "Volcano": "lambda st, n: P.mountain(st, n, crater=0.2, top=\"#FF8A2A\")"}
    base = {"source": "https://example.org/test", "quote": "a test row, no real source", "shown": "true", "measure": "height", "unit": "m"}
    for name, maker in things.items():
        new = f'THINGS = [("{name}", {maker}), ("Person", P.person)]'
        here = re.sub(r"(?m)^THINGS = .*$", lambda _: new, re.sub(r"(?m)^STEPS = .*$", f'STEPS = [("", "{name}"), ("", "Person")]', source))
        rows = [{**base, "claim": "test", "part": name, "number": 2.4, "words": name}, {**base, "claim": "test", "part": "Person", "number": 1.7, "words": "Person"}]
        path = shot(folder, here, rows, 4)
        found = run(path, make_checks.make(load(path)))[0]
        print(f"{'BAD' if found else 'ok '} parts: {name}" + (f": {[x[1:] for x in found][:4]}" if found else ""), flush=True)
        assert not any(x[0] == "FAIL" for x in found), name
    rows = [{**base, "claim": "test", "part": p, "number": n} for p, n in (("Giraffe", 5.5), ("Door", 2.0))]
    with open(os.path.join(folder, "facts.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    numbers = sheet.load(folder)
    for text in ("As tall as three doors", "A door is half as tall as a giraffe", "Exactly 2 times as tall as a door"):
        assert sheet.compared(text, numbers, ["Giraffe"]), text
    for text in ("Almost as tall as three doors", "More than twice as tall as a door", "2.75 times as tall as a door", "How tall is a giraffe?", "Three doors", "Three times as heavy as a door"):
        assert not sheet.compared(text, numbers, ["Giraffe"]), text
    print("ok  parts: comparisons in captions")


def main():
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = names or ["parts", *sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(TEMPLATES, "*.py")))]
    with tempfile.TemporaryDirectory() as d:
        if "parts" in names:
            ready_parts(d)
        for name in [n for n in names if n != "parts"]:
            with open(os.path.join(TEMPLATES, name + ".py"), encoding="utf-8") as f:
                source = f.read()
            with open(os.path.join(TEMPLATES, name + ".facts.json"), encoding="utf-8") as f:
                rows = json.load(f)
            for seconds, size, fps in ((3, (1280, 720), 24), (9, (1920, 1080), 30), (4, (1080, 1080), 24)):
                path = shot(d, source, rows, seconds, size, fps)
                checks = make_checks.make(load(path))
                assert json.dumps(checks) == json.dumps(make_checks.make(load(path))), f"{name}: not the same twice"
                found, _, st = run(path, checks)
                assert not any(re.search(r"\.\d{10,}$", p) for p in [*st.paints, *st.nodes, st.colour("#FFFFFF", glow=0.05 * 3)]), "a name that crashes Blender"
                assert (st.size, st.fps) == (size, fps)
                wrong = [x[1:] for x in found if "no exact check" not in str(x)]
                print(f"ok  {name}: {seconds} s a step, {size[0]}x{size[1]}, {fps} fps" + (f"; warns: {wrong[:3]}" if wrong else ""), flush=True)
                assert not any(x[0] == "FAIL" for x in found), name
            row = next(i for i, r in enumerate(rows) if r.get("check") != "plain")

            def change(**more):
                return [{**r, **more} if i == row else r for i, r in enumerate(rows)]
            refused(f"{name}: an unknown key", d, source, change(colour="red"), "colour", f"row {row + 1}")
            refused(f"{name}: a claim without a source", d, source, change(source=""), "source", f"row {row + 1}")
            refused(f"{name}: a claim passed off as a note", d, source, [*rows, {"shown": "simplified", "note": "Seen from above", "words": "9 km wide", "check": "note"}], "makes no claim")
            refused(f"{name}: words that no label says", d, source, [*rows, {"words": "Nobody says this", "check": "plain"}], "Nobody says this")
            refused(f"{name}: words on the screen without a row", d, source, [{k: v for k, v in r.items() if k != "words"} for r in rows if r.get("check") != "plain"], "no row of facts.json")
            refused(f"{name}: a step that names no part", d, re.sub(r"(?m)^STEPS = \[\(\"([^\"]*)\", None\)", r'STEPS = [("\1", "Nobody")', source, count=1), rows, "Nobody")
            refused(f"{name}: a line too short to show", d, source, rows, "lasts", seconds=1)
            refused(f"{name}: a picture higher than wide", d, source, rows, "at least as wide", size=(720, 1280))
            if name == "process":  # a part that is not named in FREE may not hang loose
                path = shot(d, source.replace('FREE = ["Sun", "Cloud"]', 'FREE = ["Sun"]'), rows, 4)
                found = run(path, make_checks.make(load(path)))[0]
                assert any(x[0] == "FAIL" and x[1] == "17 one piece" and "Cloud" in x[2] for x in found), found
                print("ok  caught: process: a loose part")
            if name == "layers":  # small layers at the end: the camera moves in, and nothing is wrong
                path = shot(d, source, [{**r, "number": {70: 28, 25: 12}.get(r["number"], r["number"])} if "number" in r else r for r in rows], 4)
                checks = make_checks.make(load(path))
                found = run(path, checks)[0]
                assert len(checks["in_frame"]) == 2 and not any(x[0] == "FAIL" or x[1] in ("20 framing", "21 labels") for x in found), found
                print("ok  layers: moves in on small layers")
            refused(f"{name}: a marked name that is gone", d, re.sub(r"(?m)^PLACE\b.*\n", "", source), rows, "not defined")
    print("templates selftest: every template builds at every length and size")
    return 0


if __name__ == "__main__":
    sys.exit(main())

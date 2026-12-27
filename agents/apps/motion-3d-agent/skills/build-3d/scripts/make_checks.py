#!/usr/bin/env python3
"""Write checks.json from scene.py and facts.json. Nobody edits checks.json by hand.

Usage: make_checks.py -- scene.py facts.json --out checks.json     (facts.json lies beside scene.py)
The same input always gives the same file. A mistake gives one plain line and exit code 2.
"""
import argparse
import json
import os
import sys
import traceback

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "check-3d", "scripts")]
import advice  # noqa: E402
import sheet  # noqa: E402
from physics import SECTIONS  # noqa: E402
from shot import marked  # noqa: E402


def make(shot):
    if not hasattr(shot, "plan"):
        raise ValueError("this scene does not use a template, so its checks.json is written by hand")
    if not shot.done:
        raise ValueError("the scene never called finish(): the camera and the labels are not placed")
    facts, plain = sheet.facts(shot.sheet, shot)
    unknown = set(shot.plan) - set(SECTIONS)
    assert not unknown, unknown

    def source(name):
        """Where the author changes this object: a row of the sheet, a marked block of scene.py, or the template."""
        top = name
        while top not in shot.rows and "." in top:
            top = top.rpartition(".")[0]
        if top in shot.rows:
            row = f"facts.json, row {shot.rows[top]}"
            return f"scene.py, STEPS, step {top[4:]} and {row}" if top.startswith("Step") else row
        return shot.origin.get(name, "template")
    for key, entries in shot.plan.items():
        shot.plan[key] = [{**e, "from": source(e.get("object") or e.get("part") or (e.get("feet") or [""])[0] or e.get("joint", ""))} if isinstance(e, dict) else e for e in entries]
    origins = {k: sorted({source(n.split("#")[0]) for n in shot.plan[k]}) for k in ("solids", "talking") if shot.plan.get(k)}
    return {"frames": [shot.first, shot.last], "tolerance": {"metres": 0.004, "degrees": 1.0},
            **{k: shot.plan.get(k, []) for k in SECTIONS}, "facts": facts, "plain_labels": plain,
            "lively": [{"object": f"Step{n}", "frames": list(shot.step(n)), "from": f"scene.py, STEPS, step {n}"} for n in range(1, len(shot.steps) + 1)] if shot.lively else [],
            "promised": [{"object": f"Step{n}", "frames": list(shot.step(n)), "says": c, "from": f"lines.json, \"changes\", and scene.py, STEPS, step {n}"}
                         for n, c in enumerate((shot.voice or {}).get("changes", []), 1) if c and not shot.lively],
            "cuts": {"frames": [v[2] for v in shot.views[1:] if v[0] in shot.cuts], "objects": sorted(shot.family("Camera"))},
            "changed": [{**e, "from": source(e["object"])} for e in shot.changes],
            "shows": shot.shows, "joined": shot.joined, "loose": shot.loose, "odd": shot.odd,
            "origins": origins, "parts": {n: source(n) for n in shot.nodes}}


def main():
    ap = argparse.ArgumentParser(prog="make_checks.py", description=__doc__.splitlines()[0])
    ap.add_argument("scene")
    ap.add_argument("facts")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    path, out = os.path.abspath(a.scene), a.out
    if os.path.realpath(a.facts) != os.path.join(os.path.dirname(os.path.realpath(path)), "facts.json"):
        print("make_checks: facts.json must lie beside scene.py, under that name: the scene reads its sizes from it", file=sys.stderr)
        return 2
    from preflight import load
    try:
        checks = make(load(path))
    except Exception as e:  # the author of scene.py needs the line in their file, not a stack of ours
        where = [s for s in traceback.extract_tb(e.__traceback__) if os.path.abspath(s.filename) == path]
        line = getattr(e, "lineno", None) if isinstance(e, SyntaxError) else where[-1].lineno if where else None
        if isinstance(e, NameError) and str(e.name).isupper():
            e = ValueError(f"{e.name} is missing. The template sets it in a marked part: put the line \"{e.name} = ...\" back")
        last = traceback.extract_tb(e.__traceback__)[-1]
        ours = os.path.dirname(os.path.abspath(last.filename)) == HERE and str(last.line).startswith(("raise ", "bad("))
        kind = "" if isinstance(e, ValueError) and ours or isinstance(e, ValueError) and not where else type(e).__name__ + ": "
        if line and not kind and not any(a <= line <= z for a, z, _ in marked(path).values()):
            line = None  # the template's own line: the message names the marked part
        print(f"make_checks: {'scene.py line ' + str(line) + ': ' if line else ''}{kind}{e}", file=sys.stderr)
        if kind and line:  # a slip in Python: say what is wrong with the call as well
            print("\n".join(advice.scene_error(e, path)), file=sys.stderr)
        return 2
    rows = [f' "{k}": ' + ("[\n  " + ",\n  ".join(json.dumps(x, ensure_ascii=False) for x in v) + "\n ]" if v and isinstance(v[0] if isinstance(v, list) else None, dict)
                           else json.dumps(v, ensure_ascii=False)) for k, v in checks.items()]
    try:
        with open(out, "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(rows) + "\n}\n")
    except OSError as e:
        print(f"make_checks: cannot write {out}: {e.strerror}. Inside the sandbox, only the work folder can be written", file=sys.stderr)
        return 2
    print(f"make_checks: {len(checks['facts'])} facts -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Judge contact and motion by kind, for any subject: support, feet, joints, soft bodies, sudden jumps.

Usage: contacts.py --selftest      (check.py runs these rules on a scene)
Declarations: ../references/contacts.md. Same samples as physics.py. Plain Python.
"""
import copy
import math
import sys

from physics import AXES, BadInput, column, dot, matrix, pos, reader, relative, report, span, sub

FREE = ("flies", "swims", "floats", "space", "hangs", "jumps", "thrown", "feet")  # why nothing need be underneath


def level(a, b):
    """Horizontal distance."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def judge(checks, samples):
    look, out = reader(samples), []
    metres, degrees = checks["tolerance"]["metres"], checks["tolerance"]["degrees"]
    first, last = checks["frames"]

    def bad(rule, what, f, measured, grade="FAIL"):
        out.append((grade, rule, what, f, measured))

    # 1: every object named under support is held up by something, or says why not, on every frame
    covered = {}
    for e in checks.get("support", []):
        thing, on = e["object"], e["on"]
        if on not in FREE:
            lo, hi = look(span(e, checks)[0], "mesh", thing)["box"]
            if metres > 0.1 * (hi[2] - lo[2]):
                bad("1 support", thing, span(e, checks)[0], f"the tolerance of {metres:g} m is too loose to judge something this small", "WARN")
        for f in span(e, checks):
            if f in covered.setdefault(thing, set()):
                raise BadInput(f"checks: {thing!r} has two supports at frame {f}")
            covered[thing].add(f)
            if on == "hangs" and not e.get("why"):
                raise BadInput(f"checks: {thing!r} hangs in the air: say why, or give it a support")
            if on in FREE:
                continue
            m = look(f, "mesh", thing)
            if isinstance(on, (int, float)):
                gap = m["low"] - on
            else:
                under = look(f, "mesh", on)["box"]
                gap = m["low"] - under[1][2]
                c = m["centre"]
                if not all(under[0][k] - metres <= c[k] <= under[1][k] + metres for k in (0, 1)):
                    bad("1 support", thing, f, f"its middle is not over {on}")
            if abs(gap) > metres:
                bad("1 support", thing, f, f"{gap:+.4f} m from {on}")
        if on == "thrown":
            run = list(span(e, checks, 4))
            z = [look(f, "mesh", thing)["centre"][2] for f in run]
            bend = [z[i - 1] - 2 * z[i] + z[i + 1] for i in range(1, len(z) - 1)]
            for f, b in zip(run[1:], bend):
                if b >= 0 or abs(b - bend[0]) > max(2 * metres, 0.1 * abs(bend[0])):
                    bad("1 support", thing, f, "in the air, but not on a falling curve")
    for thing, frames in covered.items():
        for f in range(first, last + 1):
            if f not in frames:
                bad("1 support", thing, f, "nothing declared to hold it up")

    # 11: a foot that is down does not slide; a walk always has a foot down
    for walk in checks.get("feet", []):
        frames, height, down = span(walk, checks, 2), walk.get("height", 0.0), {}
        for foot in walk["feet"]:
            for f in frames:
                gap = look(f, "mesh", foot)["low"] - height
                if gap < -metres:
                    bad("11 feet", foot, f, f"{-gap:.4f} m under the ground")
                down[foot, f] = gap <= metres
            anchor = None
            for f in frames:
                here = look(f, "mesh", foot)["centre"]
                if not down[foot, f]:
                    anchor = None
                elif anchor is None:
                    anchor = here
                elif level(here, anchor) > 2 * metres:
                    bad("11 feet", foot, f, f"slides {level(here, anchor):.4f} m while it is down")
        least = {"walk": 1, "stand": len(walk["feet"]), "run": 0}.get(walk["gait"])
        if least is None:
            raise BadInput(f"checks: gait {walk['gait']!r} is not walk, run or stand")
        for f in frames:
            n = sum(down[foot, f] for foot in walk["feet"])
            if n < least:
                bad("11 feet", " ".join(walk["feet"]), f, f"{n} down; a {walk['gait']} needs {least}")

    # 12: a joint turns only about its hinge, inside its range
    for e in checks.get("joints", []):
        lo, hi = e["degrees"]
        k = AXES.get(e["axis"])
        if k is None or lo >= hi:
            raise BadInput(f"checks: joint {e['joint']!r} needs an axis X, Y or Z and degrees [low, high]")
        i, j = (k + 1) % 3, (k + 2) % 3
        for f in span(e, checks):
            r = [row[:3] for row in relative(look(f, "pose", e["on"]), look(f, "pose", e["joint"]))]
            size = [math.sqrt(sum(r[a][b] ** 2 for a in range(3))) for b in range(3)]
            r = [[r[a][b] / size[b] for b in range(3)] for a in range(3)]
            angle = math.degrees(math.atan2(r[j][i], r[i][i]))
            tilt = math.degrees(math.acos(max(-1, min(1, r[k][k]))))
            if not lo - degrees <= angle <= hi + degrees:
                bad("12 joints", e["joint"], f, f"bent {angle:+.0f} degrees; its range is {lo} to {hi}")
            if tilt > degrees and e.get("hinge", True):
                bad("12 joints", e["joint"], f, f"{tilt:.0f} degrees off its hinge")

    # 13: a soft body keeps its volume when it squashes or stretches
    for e in checks.get("soft", []):
        def volume(f, e=e):
            m = look(f, "pose", e["object"])
            a, b, c = (column(m, i) for i in range(3))
            return abs(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0]))
        frames = span(e, checks)
        for f in frames:
            change = volume(f) / volume(frames[0]) - 1
            if abs(change) > 0.05:
                bad("13 soft", e["object"], f, f"volume changed by {change:+.0%}")

    # 14, a hint only: one frame moves far more than its neighbours, in any part of the scene
    cuts = checks.get("cuts", {"frames": [], "objects": []})  # the camera, and the words that hang before it, may be elsewhere after a cut
    tracks = {n: [look(f, "pose", n) for f in range(first, last + 1)] for n in samples["frames"][str(first)]["pose"]}
    for name, ms in tracks.items():
        size = [math.sqrt(sum(m[i] ** 2 for i in (0, 4, 8))) for m in ms]
        tiny = [s < max(size) / 2 for s in size]  # shrunk away, as at the end of a flow
        # only what a viewer sees: over a short gap the last shown place is compared with the next one; after a long one it may be anywhere
        seen = [i for i in range(len(ms)) if samples["frames"][str(first + i)].get("show", {}).get(name, 1) >= 0.05]
        pairs = list(zip(seen, seen[1:]))
        far = [math.sqrt(sum(x * x for x in sub(pos(ms[b]), pos(ms[a])))) if b - a <= 6 else 0 for a, b in pairs]
        step = [d / (b - a) for d, (a, b) in zip(far, pairs)]
        for i, (a, b) in enumerate(pairs):  # a jump out and back is two big steps, so compare with those further off
            near = max([step[j] for j in (i - 3, i - 2, i + 2, i + 3) if 0 <= j < len(step)], default=0)
            if not (tiny[a] or tiny[b]) and far[i] > 0.05 + 4 * near * (b - a) and name not in checks.get("may_jump", []) and not (first + b in cuts["frames"] and name in cuts["objects"]):
                bad("14 jump", name, first + b, f"{far[i]:.3f} m " + ("in one frame" if b - a == 1 else f"while it is hidden for {b - a - 1} frame(s)"), "WARN")
    return out


def names(checks):
    """Objects whose surface must be sampled."""
    out = set()
    for e in checks.get("support", []):
        out |= {e["object"]} | ({e["on"]} if isinstance(e["on"], str) and e["on"] not in FREE else set())
    for e in checks.get("feet", []):
        out |= set(e["feet"])
    return out


# --- selftest ---
def solid(x, y, low, size=0.2):
    h = size / 2
    return {"low": low, "centre": [x, y, low + h], "box": [[x - h, y - h, low], [x + h, y + h, low + size]]}


def good_scene():
    """Two feet step in turn, a cup sits on a table, a ball is thrown, a knee bends, a blob squashes."""
    checks = {"frames": [1, 20], "tolerance": {"metres": 0.002, "degrees": 1.0},
              "support": [{"object": "Cup", "on": "Table"}, {"object": "Table", "on": 0.0},
                          {"object": "Ball", "on": "thrown", "frames": [1, 19]}, {"object": "Ball", "on": 0.0, "frames": [20, 20]},
                          {"object": "Bird", "on": "flies"}],
              "feet": [{"feet": ["A", "B"], "gait": "walk"}],
              "joints": [{"joint": "Knee", "on": "Hip", "axis": "Y", "degrees": [0, 140]}],
              "soft": [{"object": "Blob"}]}
    frames = {}
    for f in range(1, 21):
        a, b = min(f, 10) / 10, max(0, f - 11) / 9
        s = 1 + 0.2 * math.sin(f)
        k = 1 / math.sqrt(s)
        frames[str(f)] = {
            "pose": {"Hip": matrix(f / 10, 0, 1, 0.3), "Knee": matrix(f / 10, 0, 0.5, 0.3 + 1.0 * a),
                     "Blob": [k, 0, 0, 0, 0, k, 0, 0, 0, 0, s, 0, 0, 0, 0, 1], "Bird": matrix(f / 10, 3, 4)},
            "mesh": {"A": solid(a, 0, 0.1 * math.sin(math.tau / 2 * a) if f < 10 else 0), "B": solid(b, 1, 0.1 * math.sin(math.tau / 2 * b) if 11 < f < 20 else 0),
                     "Table": solid(0, 5, 0, 1), "Cup": solid(0.2, 5, 1.0), "Bird": solid(f / 10, 3, 4),
                     "Ball": solid(f / 5, 9, 2 * (1 - ((f - 1) / 19)) * (1 + (f - 1) / 6))}}
    return checks, {"frames": frames}


def selftest():
    def shift(name, k, by):
        def go(fr, c):
            m = fr["12"]["mesh"][name]
            m["centre"][k] += by
            m["box"][0][k] += by
            m["box"][1][k] += by
            m["low"] += by if k == 2 else 0
        return go

    def knee(fr, c):
        fr["8"]["pose"]["Knee"] = matrix(0.8, 0, 0.5, 0.3 - 0.4)

    def twist(fr, c):
        fr["8"]["pose"]["Knee"] = matrix(0.8, 0, 0.5, 1.1, 0.5)

    def blob(fr, c):
        fr["8"]["pose"]["Blob"][0] *= 1.3

    def slide(fr, c):  # 1 mm a frame: under the tolerance on each frame, visible only as a sum
        for f in range(11, 21):
            fr[str(f)]["mesh"]["A"]["centre"][0] += 0.001 * (f - 10)

    def hop(fr, c):
        for n in "AB":
            fr["15"]["mesh"][n]["low"] = 0.05

    def leap(fr, c):
        fr["12"]["pose"]["Bird"] = matrix(1.2, 3, 9)

    def dropped(fr, c):
        c["support"] = [e for e in c["support"] if e["object"] != "Ball" or e["frames"][0] == 1]
    cases = [("a cup in the air", shift("Cup", 2, 0.05), "1 support"), ("a cup beside the table", shift("Cup", 0, 2.0), "1 support"),
             ("a ball that stalls in flight", shift("Ball", 2, 0.1), "1 support"), ("a frame with no declared support", dropped, "1 support"),
             ("a tolerance that hides everything", lambda fr, c: c.update(tolerance={"metres": 0.15, "degrees": 1.0}), "1 support"),
             ("a foot under the ground", shift("A", 2, -0.02), "11 feet"), ("a slow foot slide", slide, "11 feet"),
             ("a walk with both feet up", hop, "11 feet"), ("a knee bent backwards", knee, "12 joints"),
             ("a knee twisted sideways", twist, "12 joints"), ("a squash that adds volume", blob, "13 soft"),
             ("a jump in one frame", leap, "14 jump")]
    checks, samples = good_scene()
    assert not judge(checks, samples), report(judge(checks, samples))
    for name, plant, rule in cases:
        c, s = copy.deepcopy((checks, samples))
        plant(s["frames"], c)
        hit = {r for _, r, *_ in judge(c, s)}
        assert rule in hit and (hit == {rule} or "tolerance" in name), f"{name}: wanted {rule}, got {hit}"
        print(f"ok  {rule}: caught {name}")
    for hidden, seen in (((), True), ((11,), True), ((12,), True), (range(8, 13), True), (range(5, 13), False), (range(12, 21), False), (range(1, 12), False)):
        c, s = copy.deepcopy((checks, samples))
        for f in range(12, 21):  # somewhere else from here on
            s["frames"][str(f)]["pose"]["Bird"] = matrix(f / 10, 3, 9)
        for f in hidden:
            s["frames"][str(f)]["show"] = {"Bird": 0.0}
        assert ["14 jump"] * seen == [r for _, r, *_ in judge(c, s)], f"a jump while hidden on {list(hidden)}"
    c, s = copy.deepcopy((checks, samples))
    for f in range(12, 21):
        s["frames"][str(f)]["pose"]["Bird"] = matrix(f / 10, 3, 9)
    for at, seen in ((12, False), (13, True)):  # a camera cut excuses its own frame only
        c["cuts"] = {"frames": [at], "objects": ["Bird"]}
        assert ["14 jump"] * seen == [r for _, r, *_ in judge(c, s)], f"a jump at a cut on {at}"
    c["cuts"] = {"frames": [12], "objects": ["Camera"]}
    assert ["14 jump"] == [r for _, r, *_ in judge(c, s)], "a cut excuses the camera, not a thing"
    print("ok  14 jump: over a short gap too; after a long one, or before it comes, it may be anywhere")
    print(f"contacts selftest: clean scene passes, {len(cases)} planted faults caught")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else sys.exit(__doc__)

#!/usr/bin/env python3
"""Judge the scene against the facts it claims: count, order, size, direction, rate, sequence, labels.

Usage: facts.py --selftest      (check.py runs these rules on a scene)
Declarations: ../references/facts.md. Same samples as physics.py. Plain Python.
"""
import copy
import fnmatch
import math
import sys

from advice import near
from contacts import solid
from physics import AXES, BadInput, column, cross, dot, matrix, reader, relative, report, span, sub, unit, wrap

SHOWN = ("true", "simplified", "not to scale")
# kind: (keys it needs, one of these, keys it may have)
KINDS = {"count": ("match equals", "", "frame frames"), "order": ("names", "along from size", "frame frames"),
         "ratio": ("of equals", "", "size from tolerance frame frames"), "inside": ("inner outer", "", "opening frame frames"),
         "crosses": ("names at along", "", "equals frame frames"), "moves": ("object", "way towards", "frames"),
         "turns": ("object about sense", "", "frames"), "orbits": ("object around about sense", "", "frames"),
         "rate": ("of about equals", "", "around tolerance frames"), "sequence": ("names", "", "on"), "returns": ("names", "", ""),
         "reaches": ("object around from equals", "", "about frames within")}


def turned(look, name, about, frames):
    """Signed turn in radians about a world direction, summed frame by frame."""
    way, total = unit(about), 0.0
    k = max(range(3), key=lambda i: abs(dot(unit(column(look(frames[0], "pose", name), i)), way)))
    i = (k + 1) % 3  # a local axis well off the turning axis, laid flat on the plane of the turn
    flat = [sub(v, [dot(v, way) * w for w in way]) for v in (unit(column(look(f, "pose", name), i)) for f in frames)]
    for a, b in zip(flat, flat[1:]):
        total += wrap(math.atan2(dot(cross(a, b), way), dot(a, b)))
    return total


def orbited(look, name, centre, about, frames):
    way, total, arm = unit(about), 0.0, []
    for f in frames:
        v = sub(look(f, "mesh", name)["centre"], look(f, "mesh", centre)["centre"])
        arm.append(sub(v, [dot(v, way) * w for w in way]))
    for a, b in zip(arm, arm[1:]):
        total += wrap(math.atan2(dot(cross(a, b), way), dot(a, b)))
    return total


def known(ident, c):
    """The kind of a fact's check, once all its keys are right."""
    kind = c.get("kind") if isinstance(c, dict) else c
    if kind not in KINDS:
        raise BadInput(f"facts: {ident}: no check kind {kind!r}")
    need, either, more = (k.split() for k in KINDS[kind])
    for k in need:
        if k not in c:
            raise BadInput(f"facts: {ident}: a {kind} check needs the key {k!r}")
    if either and not set(either) & set(c):
        raise BadInput(f"facts: {ident}: a {kind} check needs one of {either}")
    for k in sorted(set(c) - {"kind", *need, *either, *more}):
        raise BadInput(f"facts: {ident}: a {kind} check has the unknown key {k!r}.{near(k, need + either + more)}")
    return kind


def judge(checks, samples):
    look, out = reader(samples), []
    metres, (first, last) = checks["tolerance"]["metres"], checks["frames"]
    facts = checks.get("facts", [])
    everything = samples["frames"][str(first)]["pose"]

    def visible(name, f):
        return samples["frames"][str(f)].get("show", {}).get(name, 1) > 0.5

    def size(name, f, k):
        lo, hi = look(f, "mesh", name)["box"]
        return max(b - a for a, b in zip(lo, hi)) if k == "max" else hi[AXES[k]] - lo[AXES[k]]

    seen, told = set(), set()
    for e in facts:
        ident, c = e.get("id"), e.get("check")

        def bad(measured, f=first, grade="FAIL", ident=ident):
            out.append((grade, "15 facts", ident, f, measured))
        if not ident or ident in seen:
            raise BadInput(f"facts: every fact needs its own id: {e}")
        seen.add(ident)
        for key in ("claim", "source", "shown", "check"):
            if not e.get(key) and (key, c) != ("source", "note"):
                raise BadInput(f"facts: {ident}: {key!r} is missing")
        if e["shown"] not in SHOWN:
            raise BadInput(f"facts: {ident}: shown is one of {SHOWN}")
        if e["shown"] != "true" and not e.get("note"):
            bad(f"{e['shown']}, but the note does not say what was changed")
        told |= set(e.get("labels", []))
        if e["shown"] == "not to scale":
            on = [n for n in e.get("labels", []) if sum(visible(n, f) for f in range(first, last + 1) if n in everything) > 1]
            if not on:
                bad("not to scale, and no label on the screen says so")
            elif not any("scale" in samples.get("labels", {}).get(n, "scale").lower() for n in on):
                bad("not to scale, but the word 'scale' is in none of its labels: do they say so?", grade="WARN")
        for n in e.get("labels", []):
            if n not in everything:
                bad(f"label {n!r} is not in the scene")
        if e.get("doubt"):
            bad(str(e["doubt"]), grade="WARN")
        if c == "note":  # it claims nothing: it says what differs from life
            if e["shown"] == "true":
                bad("a note says what differs from life, but shown is 'true'")
            continue
        if c == "eye":
            bad("no exact check: a reviewer compares it with the source", grade="WARN")
            continue
        kind = known(ident, c)
        during = span({"frames": [c["frame"]] * 2} if "frame" in c else c, checks)  # a claim holds on every one of these
        tol = c.get("tolerance", 0.05)
        if kind == "count":
            for f in during:
                found = [n for n in samples["frames"][str(f)]["pose"] if fnmatch.fnmatchcase(n, c["match"]) and visible(n, f)]
                if len(found) != c["equals"]:
                    bad(f"{len(found)} of {c['match']!r}, should be {c['equals']}", f)
        elif kind == "order":
            for f in during:
                at = [look(f, "mesh", n)["centre"] for n in c["names"]]
                if "from" in c:
                    hub = look(f, "mesh", c["from"])["centre"]
                    run = [math.dist(p, hub) for p in at]
                elif "size" in c:
                    run = [size(n, f, c["size"]) for n in c["names"]]
                else:
                    run = [dot(p, unit(c["along"])) for p in at]
                for a, b, x, y in zip(c["names"], c["names"][1:], run, run[1:]):
                    if y - x <= metres:
                        bad(f"{b} does not come after {a}", f)
        elif kind == "ratio":
            if e["shown"] == "not to scale":
                raise BadInput(f"facts: {ident}: a ratio cannot be both checked and not to scale")
            for f in during:
                if "from" in c:
                    hub = look(f, "mesh", c["from"])["centre"]
                    a, b = (math.dist(look(f, "mesh", n)["centre"], hub) for n in c["of"])
                else:
                    each = {k: size(c["of"][0], f, k) / size(c["of"][1], f, k) for k in "XYZ"}
                    if c.get("size") == "all":
                        for k, v in each.items():
                            if abs(v / c["equals"] - 1) > tol:
                                bad(f"{c['of'][0]} is {v:.3g} times {c['of'][1]} along {k}, should be {c['equals']:.3g}", f)
                        continue
                    a, b = (size(n, f, c.get("size", "max")) for n in c["of"])
                    odd = [f"{v:.3g} along {k}" for k, v in each.items() if abs(v / c["equals"] - 1) > tol]
                    if odd and "size" not in c:
                        bad(f"its longest side is checked, but it is {' and '.join(odd)}: squashed? say which size counts", f, "WARN")
                if abs(a / b / c["equals"] - 1) > tol:
                    bad(f"{c['of'][0]} is {a / b:.3g} times {c['of'][1]}, should be {c['equals']:.3g}", f)
        elif kind == "moves":
            frames = list(span(c, checks, 2))
            a, b = (look(g, "mesh", c["object"])["centre"] for g in (frames[0], frames[-1]))
            way = sub(look(frames[0], "mesh", c["towards"])["centre"], a) if "towards" in c else c["way"]
            step = sub(b, a)
            if math.sqrt(dot(step, step)) <= metres:
                bad(f"{c['object']} does not move", frames[0])
            elif dot(unit(step), unit(way)) < 0.7:
                bad(f"{c['object']} moves the wrong way", frames[0])
        elif kind in ("turns", "orbits", "rate"):
            frames = list(span(c, checks, 2))

            def turn(n):
                return (orbited(look, n, c["around"], c["about"], frames) if kind == "orbits" or c.get("around") else
                        turned(look, n, c["about"], frames))
            if kind == "rate":
                a, b = (turn(n) for n in c["of"])
                if abs(b) < 1e-3 or abs(a / b / c["equals"] - 1) > tol:
                    bad(f"{c['of'][0]} turns {a / b if b else math.inf:.3g} times as fast as {c['of'][1]}, should be {c['equals']:.3g}")
            else:
                t = turn(c["object"])
                if t * c["sense"] <= 1e-3:
                    bad(f"{c['object']} turns {math.degrees(t):+.0f} degrees, the wrong way or not at all")
        elif kind == "reaches":
            way = unit(c.get("about", [0, 0, 1]))

            def off(g):  # degrees past the wanted place, seen from the middle, counted from the direction of "from"
                hub = column(look(g, "pose", c["around"]), 3)
                a, b = (sub(v, [dot(v, way) * w for w in way]) for v in (sub(column(look(g, "pose", c[k]), 3), hub) for k in ("from", "object")))
                return math.degrees(wrap(math.atan2(dot(cross(a, b), way), dot(a, b)) - math.radians(c["equals"])))
            frames = span(c, checks, 2)
            late = {g: off(g) for g in range((frames[0] + frames[-1]) // 2, frames[-1] + 1)}
            worst = max(late, key=lambda g: abs(late[g]))
            if abs(late[worst]) > c.get("within", 10):
                bad(f"{c['object']} reaches {c['equals']:g} degrees too late or leaves too early: {abs(late[worst]):.0f} degrees off on frame {worst}, before the step ends", worst)
        elif kind == "sequence":
            began = []
            for n in c["names"]:
                def state(g, n=n):
                    fr = samples["frames"][str(g)]
                    return (*(sum(map(list, relative(look(g, "pose", c["on"]), look(g, "pose", n))), []) if "on" in c else look(g, "pose", n)), 5 * fr.get("show", {}).get(n, 1),
                            *(v for k, v in sorted(fr.get("keys", {}).items()) if k.startswith(n + "#")))
                if not visible(n, first):  # a part that appears begins when it is seen
                    began.append(next((g for g in range(first, last + 1) if visible(n, g)), None))
                    continue
                start = state(first)
                began.append(next((g for g in range(first, last + 1)
                                   if max(abs(x - y) for x, y in zip(state(g), start)) > max(metres, 0.005)), None))
            for a, b, x, y in zip(c["names"], c["names"][1:], began, began[1:]):
                if x is None or y is None:
                    bad(f"{a if x is None else b} never changes")
                elif y <= x:
                    bad(f"{b} starts at frame {y}, not after {a} at {x}", y)
        elif kind == "crosses":
            way = unit(c["along"])
            k = max(range(3), key=lambda i: abs(way[i]))
            for f in during:
                line = look(f, "mesh", c["at"])["centre"][k]
                for n in c["names"]:
                    lo, hi = (p[k] for p in look(f, "mesh", n)["box"])
                    over = lo < line - metres and hi > line + metres
                    if over != c.get("equals", True):
                        bad(f"{n} {'crosses' if over else 'does not cross'} {c['at']}", f)
        elif kind == "inside":
            for f in during:
                a, b = (look(f, "mesh", c[k])["box"] for k in ("inner", "outer"))
                if not c.get("opening"):
                    held = [h for h in samples["frames"][str(f)].get("held", []) if (h["inner"], h["outer"]) == (c["inner"], c["outer"])]
                    if not held:
                        raise BadInput(f"samples: {c['inner']!r} in {c['outer']!r} was not measured at frame {f}")
                    if held[0]["out"]:
                        bad(f"{held[0]['out'] / held[0]['of']:.0%} of {c['inner']} is outside {c['outer']}", f,
                            "FAIL" if held[0]["closed"] else "WARN")
                elif not all(a[0][k] >= b[0][k] - metres and a[1][k] <= b[1][k] + metres for k in range(3)):
                    bad(f"{c['inner']} is not inside {c['outer']}", f)
        elif kind == "returns":
            for n in c["names"]:
                a, b = (look(g, "pose", n) for g in (first, last))
                if max(abs(x - y) for x, y in zip(a, b)) > metres:
                    bad(f"{n} does not end where it began", last)
    # every label that teaches something belongs to a fact
    for n, m in samples.get("labels", {}).items():
        if n not in told and n not in checks.get("plain_labels", []):
            out.append(("FAIL", "15 facts", n, first, f"the label {m!r} belongs to no fact and is not in plain_labels"))
    return out


def names(checks):
    """Objects whose surface must be sampled."""
    out = set()
    for e in checks.get("facts", []):
        c = e.get("check")
        if c and c not in ("eye", "note"):
            known(e.get("id"), c)
        if isinstance(c, dict) and c.get("kind") in ("order", "ratio", "moves", "orbits", "rate", "inside", "crosses"):
            spin = c["kind"] == "rate" and not c.get("around")
            out |= set() if spin else set(c.get("names", []) + c.get("of", []))
            out |= {c[k] for k in ("object", "from", "towards", "around", "inner", "outer", "at") if k in c}
    return out


def nests(checks):
    """(inner, outer) pairs whose meshes are compared."""
    return sorted({(e["check"]["inner"], e["check"]["outer"]) for e in checks.get("facts", [])
                   if isinstance(e.get("check"), dict) and e["check"].get("kind") == "inside" and not e["check"].get("opening")})


# --- selftest ---
def good_scene():
    """A sun with two planets, a moon and a gear pair."""
    def fact(ident, check, **more):
        return {"id": ident, "claim": "test", "source": "test", "shown": "true", "check": check, **more}
    checks = {"frames": [1, 25], "tolerance": {"metres": 0.002, "degrees": 1.0}, "plain_labels": ["Title"], "facts": [
        fact("two planets", {"kind": "count", "match": "Planet.*", "equals": 2}),
        fact("near to far", {"kind": "order", "names": ["Planet.a", "Planet.b"], "from": "Sun"}),
        fact("three times as wide", {"kind": "ratio", "of": ["Sun", "Planet.a"], "equals": 3}),
        fact("counter-clockwise", {"kind": "orbits", "object": "Planet.a", "around": "Sun", "about": [0, 0, 1], "sense": 1}),
        fact("a quarter round in time", {"kind": "reaches", "object": "Planet.a", "around": "Sun", "from": "Lid", "equals": 135, "within": 16, "frames": [11, 14]}),
        fact("gears", {"kind": "rate", "of": ["Small", "Big"], "about": [0, 1, 0], "equals": -2}),
        fact("the ball drops first", {"kind": "sequence", "names": ["Ball", "Lid"]}),
        fact("down", {"kind": "moves", "object": "Ball", "way": [0, 0, -1]}),
        fact("core", {"kind": "inside", "inner": "Core", "outer": "Sun"}),
        fact("the lid cuts the sun", {"kind": "crosses", "names": ["Sun"], "at": "Core", "along": [0, 0, 1]}),
        fact("cycle", {"kind": "returns", "names": ["Planet.a"]}),
        fact("distance", "eye", shown="not to scale", note="planets drawn closer", labels=["Note"])]}
    frames = {}
    for f in range(1, 26):
        t = math.tau * (f - 1) / 24
        mesh = {"Sun": solid(0, 0, 0, 3), "Core": solid(0, 0, 1, 1), "Planet.a": solid(4 * math.cos(t), 4 * math.sin(t), 1, 1),
                "Planet.b": solid(7, 0, 1, 1), "Ball": solid(0, 9, 5 - f / 10)}
        pose = {n: matrix(*m["centre"]) for n, m in mesh.items()}
        pose.update(Small=matrix(0, 20, 0, 0.4 * f), Big=matrix(3, 20, 0, -0.2 * f), Lid=matrix(9, 9, max(0, f - 12) / 10),
                    Title=matrix(0, 0, 0), Note=matrix(0, 0, 0))
        frames[str(f)] = {"pose": pose, "mesh": mesh, "keys": {}, "show": {"Planet.b": 1},
                          "held": [{"inner": "Core", "outer": "Sun", "out": 0, "of": 9, "closed": True}]}
    return checks, {"frames": frames, "labels": {"Title": "The sun", "Note": "Not to scale"}}


def selftest():
    def fr(s):
        return s["frames"].values()

    def each(fn):
        return lambda c, s: [fn(x) for x in fr(s)]

    def late(c, s):
        for f in range(1, 26):
            s["frames"][str(f)]["pose"]["Lid"] = matrix(9, 9, f / 10)

    def mirror(x):
        for i in range(2):
            x["mesh"]["Planet.a"]["box"][i][1] *= -1
        x["mesh"]["Planet.a"]["centre"][1] *= -1
    cases = [("a missing planet", each(lambda x: x["pose"].pop("Planet.b")), "should be 2"),
             ("a planet that vanishes half way", lambda c, s: [s["frames"][str(f)]["show"].update({"Planet.b": 0}) for f in range(14, 26)], "should be 2"),
             ("an order that swaps half way", lambda c, s: [s["frames"][str(f)]["mesh"]["Planet.b"].update(solid(2, 0, 1, 1)) for f in range(14, 26)], "does not come after"),
             ("a size that changes half way", lambda c, s: [s["frames"][str(f)]["mesh"]["Sun"].update(solid(0, 0, 0, 4)) for f in range(14, 26)], "should be 3"),
             ("a hidden planet", each(lambda x: x["show"].update({"Planet.b": 0})), "should be 2"),
             ("planets in the wrong order", each(lambda x: x["mesh"]["Planet.b"].update(solid(2, 0, 1, 1))), "does not come after"),
             ("a sun drawn too small", each(lambda x: x["mesh"]["Sun"].update(solid(0, 0, 0.5, 2))), "should be 3"),
             ("an orbit the wrong way round", each(mirror), "wrong way"),
             ("a gear at the wrong speed", each(lambda x: x["pose"].update(Small=x["pose"]["Big"])), "should be -2"),
             ("steps out of order", late, "not after"),
             ("a ball that rises", lambda c, s: s["frames"]["25"]["mesh"]["Ball"].update(solid(0, 9, 8)), "wrong way"),
             ("a core that pokes out", each(lambda x: x["held"][0].update(out=3)), "outside Sun"),
             ("a core beside an open bowl", lambda c, s: (c["facts"][8]["check"].update(opening=True), each(lambda x: x["mesh"]["Core"].update(solid(5, 0, 1, 1)))(c, s)), "not inside"),
             ("a sun squashed flat, all sides checked", lambda c, s: (c["facts"][2]["check"].update(size="all"), each(lambda x: x["mesh"]["Sun"].update(box=[[-1.5, -1.5, 0.9], [1.5, 1.5, 2.1]]))(c, s)), "along Z"),
             ("a part that should cross a line", each(lambda x: x["mesh"]["Sun"].update(solid(0, 0, 1.6, 3))), "o"),
             ("a place reached after its step", lambda c, s: c["facts"][4]["check"].update(frames=[12, 22]), "leaves too early"),
             ("a cycle that does not close", lambda c, s: s["frames"]["25"]["pose"].update({"Planet.a": matrix(3, 0, 1.5)}), "end where it began"),
             ("a simplification with no note", lambda c, s: c["facts"][-1].pop("note"), "note does not say"),
             ("'not to scale' missing on screen", lambda c, s: [x["show"].update(Note=0) for x in fr(s)], "no label"),
             ("a label no fact covers", lambda c, s: s["labels"].update(Extra="1,000 km"), "belongs to no fact")]
    checks, samples = good_scene()
    clean = judge(checks, samples)
    assert [x[0] for x in clean] == ["WARN"], report(clean)
    for name, plant, words in cases:
        c, s = copy.deepcopy((checks, samples))
        plant(c, s)
        hit = [m for g, _, _, _, m in judge(c, s) if g == "FAIL"]
        assert hit and all(words in m for m in hit), f"{name}: got {hit}"
        print(f"ok  15 facts: caught {name}")
    c, s = copy.deepcopy((checks, samples))
    for x in fr(s):
        x["mesh"]["Sun"]["box"] = [[-1.5, -1.5, 0.9], [1.5, 1.5, 2.1]]
    assert [g for g, *_, m in judge(c, s) if "squashed" in m] == ["WARN"] * 25
    print("ok  15 facts: warned of a sun squashed flat, longest side checked")
    c = copy.deepcopy(checks)
    c["facts"][0]["source"] = ""
    try:
        judge(c, samples)
        raise AssertionError("a fact without a source was accepted")
    except BadInput:
        print("ok  15 facts: refused a fact with no source")
    print(f"facts selftest: clean scene passes, {len(cases) + 2} planted faults caught")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else sys.exit(__doc__)

#!/usr/bin/env python3
"""Judge the exact motion rules on sampled scene data. Plain Python: no 3D engine needed.

Usage: physics.py checks.json samples.json [--muted samples-muted.json]
       physics.py --selftest
Exit 0: no rule broke. 1: a rule broke. 2: a declaration or sample is missing or wrong.
Formats: ../references/checks.md. read_scene.py writes the samples from Blender.
"""
import argparse
import copy
import json
import math
import sys

SECTIONS = ("resting", "wheels", "vehicles", "falling", "liquid", "talking", "attached", "solids", "may_touch")
AXES = {"X": 0, "Y": 1, "Z": 2}


class BadInput(Exception):
    pass


# --- vectors; a pose is a 4x4 row-major world matrix: 16 numbers, metres ---
def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def sub(a, b):
    return [x - y for x, y in zip(a, b)]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    n = math.sqrt(dot(a, a))
    if n < 1e-12:
        raise BadInput("a zero-length direction or a zero-scale object")
    return [x / n for x in a]


def pos(m):
    return [m[3], m[7], m[11]]


def column(m, i):
    return [m[i], m[4 + i], m[8 + i]]


def axis(m, name):
    """The world direction of a local axis such as '+X' or '-Y'."""
    if not (isinstance(name, str) and name[-1:] in AXES and name[:-1] in ("", "+", "-")):
        raise BadInput(f"bad axis {name!r}; use +X, -X, +Y, -Y, +Z or -Z")
    v = unit(column(m, AXES[name[-1]]))
    return [-x for x in v] if name[0] == "-" else v


def relative(carrier, part):
    """inverse(carrier) * part, as 3 rows of 4."""
    a, b, c = (column(carrier, i) for i in range(3))
    det = dot(a, cross(b, c))
    if abs(det) < 1e-15:
        raise BadInput("a carrier has zero scale")
    rows = [[x / det for x in r] for r in (cross(b, c), cross(c, a), cross(a, b))]
    cols = [column(part, i) for i in range(3)] + [sub(pos(part), pos(carrier))]
    return [[dot(r, k) for k in cols] for r in rows]


def wrap(a):
    return (a + math.tau / 2) % math.tau - math.tau / 2


# --- geometry used by the scene reader ---
def parts(count, tris):
    """[(one vertex index, faces, closed)] per loose part; closed when every edge has two faces."""
    parent = list(range(count))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a, b, c in tris:
        parent[find(a)] = find(b)
        parent[find(b)] = find(c)
    groups = {}
    for t in tris:
        groups.setdefault(find(t[0]), []).append(t)
    out = []
    for faces in groups.values():
        edges = {}
        for t in faces:
            for i, j in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = (min(i, j), max(i, j))
                edges[key] = edges.get(key, 0) + 1
        out.append((faces[0][0], faces, set(edges.values()) == {2}))
    return out


def inside(p, verts, tris):
    """Is p enclosed by the mesh? Winding number: the solid angle of every face seen from p."""
    total = 0.0
    for t in tris:
        a, b, c = (sub(verts[i], p) for i in t)
        la, lb, lc = (math.sqrt(dot(v, v)) for v in (a, b, c))
        total += 2 * math.atan2(dot(a, cross(b, c)),
                                la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb)
    return abs(total) > math.tau


def enclosed(a, b):
    """a, b: (verts, tris) whose surfaces do not cross. None, 'closed' when a part of a is inside a
    closed part of b, or 'open' when that part of b has holes, so inside is only an estimate.
    Each part of b is judged alone: open decals on a closed body must not hide or soften a fault."""
    (va, ta), (vb, tb) = a, b
    probes, best = [va[i] for i, _, _ in parts(len(va), ta)], None
    for _, faces, closed in parts(len(vb), tb):
        used = {i for t in faces for i in t}
        lo, hi = [min(vb[i][k] for i in used) for k in range(3)], [max(vb[i][k] for i in used) for k in range(3)]
        if any(all(lo[k] <= p[k] <= hi[k] for k in range(3)) and inside(p, vb, faces) for p in probes):
            if closed:
                return "closed"
            best = "open"
    return best


# --- the rules; numbers match SKILL.md ---
def judge(checks, samples, muted=None):
    """Returns [(level, rule, what, frame, measured)], level FAIL or WARN."""
    for key in ("frames", "tolerance") + SECTIONS:
        if key not in checks:
            raise BadInput(f"checks: {key!r} is missing (an empty list is a decision; a missing key is not)")
    first, last = checks["frames"]
    if last < first:
        raise BadInput("checks: frames end before they start")
    metres, degrees = checks["tolerance"]["metres"], checks["tolerance"]["degrees"]
    if not (metres > 0 and degrees > 0):
        raise BadInput("checks: tolerances must be above zero")
    radians, out = math.radians(degrees), []

    def look(data, f, kind, name):
        try:
            return data["frames"][str(f)][kind][name]
        except KeyError:
            raise BadInput(f"samples: no {kind} {name!r} at frame {f}") from None

    def pose(name, f):
        return look(samples, f, "pose", name)

    def span(entry, least=1):
        a, b = entry.get("frames", [first, last])
        if a < first or b > last or b - a + 1 < least:
            raise BadInput(f"checks: bad frames {a}-{b} in {entry}")
        return range(a, b + 1)

    def bad(rule, what, f, measured, level="FAIL"):
        out.append((level, rule, what, f, measured))

    for f in range(first, last + 1):
        if str(f) not in samples["frames"]:
            raise BadInput(f"samples: frame {f} is missing")

    for e in checks["resting"]:
        for f in span(e):
            gap = look(samples, f, "mesh", e["object"])["low"] - e["height"]
            if abs(gap) > metres:
                bad("1 resting", e["object"], f, f"{gap:+.4f} m from its support")

    vehicles = {e["object"]: e for e in checks["vehicles"]}
    for e in checks["wheels"]:
        if e["vehicle"] not in vehicles or not e["radius"] > 0:
            raise BadInput(f"checks: wheel {e['wheel']!r} needs a declared vehicle and a radius above zero")
        ahead, slip = vehicles[e["vehicle"]]["forward"], 0.0
        for f in list(span(e, 2))[1:]:
            car0, car1 = pose(e["vehicle"], f - 1), pose(e["vehicle"], f)
            w0, w1 = pose(e["wheel"], f - 1), pose(e["wheel"], f)

            def in_car(car, w):  # wheel axes in the vehicle's own frame, so steering the car is not spin
                body = [unit(column(car, i)) for i in range(3)]
                return [[dot(b, unit(column(w, i))) for b in body] for i in range(3)]
            r0, r1 = in_car(car0, w0), in_car(car1, w1)
            # Rolling forward turns about up x forward. Orient the axle that way in the vehicle's frame.
            flat = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
            roll = cross([0, 0, 1], axis(flat, ahead))
            k = AXES[e["axle"]] if e["axle"] in AXES else None
            if k is None or abs(dot(r0[k], roll)) < 0.5:
                raise BadInput(f"checks: wheel {e['wheel']!r}: axle {e['axle']!r} does not lie across the vehicle")
            axle = r0[k] if dot(r0[k], roll) > 0 else [-x for x in r0[k]]
            i, j = [n for n in range(3) if n != k]
            turn = math.atan2(dot(cross(r0[i], r1[i]), axle), dot(r0[i], r1[i]))
            way = unit([a + b for a, b in zip(axis(car0, ahead), axis(car1, ahead))])
            slip += wrap(turn - dot(sub(pos(w1), pos(w0)), way) / e["radius"])
            if abs(slip) > radians:
                bad("2 wheels", e["wheel"], f, f"{math.degrees(slip):+.2f} degrees of slip so far")

    for e in checks["vehicles"]:
        anchor, was = None, None
        for f in span(e):
            m, back = pose(e["object"], f), any(a <= f <= b for a, b in e.get("reversing", []))
            if anchor is None or back != was:
                # A step belongs to the mode of the frame it ends on.
                anchor, was = pose(e["object"], f - 1) if anchor is not None else m, back
            step, up = sub(pos(m), pos(anchor)), axis(m, "+Z")
            step = [s - dot(step, up) * u for s, u in zip(step, up)]  # suspension is not travel
            size = math.sqrt(dot(step, step))
            if size <= metres:
                continue
            way = unit([a + b for a, b in zip(axis(anchor, e["forward"]), axis(m, e["forward"]))])
            angle = math.acos(max(-1, min(1, dot(step, way) / size * (-1 if back else 1))))
            if angle > radians:
                bad("3 facing", e["object"], f, f"moves {math.degrees(angle):.1f} degrees off its facing")
            anchor = m

    for e in checks["falling"]:
        frames = span(e, 2)
        for f in frames:
            now = look(samples, f, "mesh", e["object"])
            gap = now["low"] - e["lands_at"]
            if f > frames[0]:
                drop = look(samples, f - 1, "mesh", e["object"])["centre"][2] - now["centre"][2]
                if drop <= 0:
                    bad("4 falling", e["object"], f, f"did not fall ({-drop:+.4f} m)")
            if f < frames[-1] and gap < -metres or f == frames[-1] and abs(gap) > metres:
                bad("4 falling", e["object"], f, f"{gap:+.4f} m from where it lands")

    for e in checks["liquid"]:
        way = unit(e["direction"])
        for f in list(span(e, 2))[1:]:
            a, b = (look(samples, n, "mesh", e["object"])["centre"] for n in (f - 1, f))
            if dot(sub(b, a), way) <= 0:
                bad("5 liquid", e["object"], f, f"{dot(sub(b, a), way):+.4f} m along its direction")

    if checks["talking"]:
        if muted is None:
            raise BadInput("talking is declared: pass --muted with samples of the scene built without the voice")
        for name in checks["talking"]:
            if not any(name in samples["frames"][str(first)][k] for k in ("pose", "keys")):
                raise BadInput(f"samples: face control {name!r} is not in the scene")
        for f in range(first, last + 1):
            for kind in ("pose", "keys"):
                on = samples["frames"][str(f)][kind]
                off = muted["frames"].get(str(f), {}).get(kind, {})
                if set(on) != set(off):
                    raise BadInput(f"samples: the muted scene has different {kind} at frame {f}")
                for name in sorted(set(on) - set(checks["talking"])):
                    a, b = (v if isinstance(v, list) else [v] for v in (on[name], off[name]))
                    gap = max(abs(x - y) for x, y in zip(a, b))
                    if gap > 1e-5:  # the same scene twice: only float noise is allowed
                        bad("6 talking", name, f, f"moves {gap:.5f} with the voice")

    for e in checks["attached"]:
        frames = span(e)
        start = relative(pose(e["carrier"], frames[0]), pose(e["part"], frames[0]))
        for f in frames[1:]:
            now = relative(pose(e["carrier"], f), pose(e["part"], f))
            gap = max(abs(x - y) for r, s in zip(now, start) for x, y in zip(r, s))
            if gap > metres:
                bad("7 attached", f"{e['part']} on {e['carrier']}", f, f"offset changed by {gap:.4f}")

    allowed = {frozenset(p) for p in checks["may_touch"]}
    wanted = {frozenset((a, b)) for i, a in enumerate(checks["solids"]) for b in checks["solids"][i + 1:]}
    if allowed - wanted:
        raise BadInput(f"checks: may_touch names a pair not in solids: {sorted(map(sorted, allowed - wanted))}")
    for f in range(first, last + 1):
        seen = {frozenset((p["a"], p["b"])): p for p in samples["frames"][str(f)]["pairs"]}
        for pair in sorted(wanted - allowed, key=sorted):
            if pair not in seen:
                raise BadInput(f"samples: pair {sorted(pair)} was not measured at frame {f}")
            p, what = seen[pair], " and ".join(sorted(pair))
            if p["crossings"]:
                bad("8 passing through", what, f, f"{p['crossings']} crossing faces")
            elif p["inside"]:
                bad("9 inside", what, f, f"one is inside the other ({p['inside']} mesh)",
                    "FAIL" if p["inside"] == "closed" else "WARN")
    return out


def report(found):
    """One line per level, rule and thing: how many frames, the first, and what it measured there."""
    groups = {}
    for level, rule, what, f, measured in found:
        groups.setdefault((level, rule, what), []).append((f, measured))
    return [f"{level} {rule}: {what}: frame {hits[0][0]} ({len({h[0] for h in hits})} frame(s)): {hits[0][1]}"
            for (level, rule, what), hits in sorted(groups.items())]


# --- selftest ---
def matrix(x, y, z, spin=0.0, yaw=0.0):
    """Turn about local Y by spin, then about Z by yaw, then move."""
    c, s, cy, sy = math.cos(spin), math.sin(spin), math.cos(yaw), math.sin(yaw)
    return [cy * c, -sy, cy * s, x, sy * c, cy, sy * s, y, -s, 0, c, z, 0, 0, 0, 1]


def box(size, shift=(0, 0, 0)):
    v = [[size * (i >> k & 1) - size / 2 + shift[k] for k in range(3)] for i in range(8)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return v, t


def good_scene():
    """A car drives a curve at more than half a wheel turn per frame, a ball falls and lands, water
    pours, a character sways with a hat on, and nothing touches."""
    checks = {"frames": [1, 24], "tolerance": {"metres": 0.002, "degrees": 1.0},
              "resting": [{"object": "Crate", "height": 0.0}],
              "vehicles": [{"object": "Car", "forward": "+X", "reversing": [[19, 24]]}],
              "wheels": [{"wheel": "Wheel", "vehicle": "Car", "axle": "Y", "radius": 0.1}],
              "falling": [{"object": "Ball", "frames": [1, 11], "lands_at": 0.0}],
              "liquid": [{"object": "Water", "direction": [0, 0, -1]}],
              "talking": ["Head#mouth"], "attached": [{"part": "Hat", "carrier": "Head"}],
              "solids": ["Car", "Crate", "Ball"], "may_touch": [["Ball", "Crate"]]}
    frames, x, y, spin = {}, 0.0, 0.0, 0.0
    for f in range(1, 25):
        yaw, step = 0.01 * f, 0 if f == 1 else (-0.4 if f >= 19 else 0.4)
        x, y, spin = x + step * math.cos(yaw - .005), y + step * math.sin(yaw - .005), spin + step / 0.1
        sway, drop = 0.02 * math.sin(f / 9), 5 * ((min(f, 11) - 1) / 10) ** 2
        frames[str(f)] = {
            "pose": {"Car": matrix(x, y, 0.1, 0, yaw), "Wheel": matrix(x, y, 0.1, spin, yaw),
                     "Head": matrix(5, 0, 1, sway), "Hat": matrix(5 + 0.3 * math.sin(sway), 0, 1 + 0.3 * math.cos(sway), sway)},
            "keys": {"Head#mouth": abs(math.sin(f))},
            "mesh": {"Crate": {"low": 0.0, "centre": [0, 9, 0.5]}, "Water": {"low": 0.0, "centre": [3, 3, 2 - f / 20]},
                     "Ball": {"low": 5.0 - drop, "centre": [0, 5, 5.2 - drop]}},
            "pairs": [{"a": a, "b": b, "crossings": 0, "inside": None}
                      for a, b in (("Car", "Crate"), ("Car", "Ball"))]}
    muted = {"frames": copy.deepcopy(frames)}
    for f in muted["frames"].values():
        f["keys"]["Head#mouth"] = 0.0
    return checks, {"frames": frames}, muted


def selftest():
    checks, samples, muted = good_scene()
    assert judge(checks, samples, muted) == [], report(judge(checks, samples, muted))

    def shift(m, k, by):
        m[4 * k + 3] += by

    def slip(fr):  # the wheel stops turning while the car drives on
        for f in range(12, 25):
            keep, m = fr["11"]["pose"]["Wheel"], fr[str(f)]["pose"]["Wheel"]
            for k in (0, 1, 2, 4, 5, 6, 8, 9, 10):
                m[k] = keep[k]

    def creep(fr):  # a slip far below the tolerance on each frame, visible only as a sum
        for f in range(2, 25):
            p = fr[str(f)]["pose"]["Car"]
            yaw = 0.01 * f
            spin = sum((-0.4 if n >= 19 else 0.4) / 0.1 for n in range(2, f + 1)) + math.radians(0.2) * f
            fr[str(f)]["pose"]["Wheel"] = matrix(p[3], p[7], p[11], spin, yaw)

    def sideways(fr):  # square to its facing, so the wheel distance along the car stays right
        dx = dy = 0.0
        for f in range(2, 25):
            dx, dy = dx - 0.1 * math.sin(0.01 * f - .005), dy + 0.1 * math.cos(0.01 * f - .005)
            for name in ("Car", "Wheel"):
                shift(fr[str(f)]["pose"][name], 0, dx)
                shift(fr[str(f)]["pose"][name], 1, dy)

    def hang(fr):  # the ball stops in mid-air for a frame
        fr["6"]["mesh"]["Ball"] = copy.deepcopy(fr["5"]["mesh"]["Ball"])

    def short(fr):  # it stops above the ground
        fr["11"]["mesh"]["Ball"]["low"] += 0.05

    faults = [
        ("1 resting", lambda fr: fr["7"]["mesh"]["Crate"].update(low=0.05)),
        ("1 resting", lambda fr: fr["7"]["mesh"]["Crate"].update(low=-0.05)),
        ("2 wheels", slip), ("2 wheels", creep), ("3 facing", sideways),
        ("4 falling", hang), ("4 falling", short),
        ("5 liquid", lambda fr: fr["8"]["mesh"]["Water"]["centre"].__setitem__(2, 9.0)),
        ("6 talking", lambda fr: shift(fr["9"]["pose"]["Head"], 2, 0.001)),
        ("7 attached", lambda fr: shift(fr["9"]["pose"]["Hat"], 0, 0.01)),
        ("8 passing through", lambda fr: fr["4"]["pairs"][0].update(crossings=3)),
        ("9 inside", lambda fr: fr["4"]["pairs"][1].update(inside="closed"))]
    for rule, plant in faults:
        broken = copy.deepcopy(samples)
        plant(broken["frames"])
        # Keep the muted scene in step, so only the talking fault differs from it.
        quiet = muted if rule == "6 talking" else copy.deepcopy(broken)
        got = {(level, r) for level, r, *_ in judge(checks, broken, quiet)}
        assert got == {("FAIL", rule)}, (rule, plant, got)
        print(f"caught: {rule}")

    # Reversing without declaring it, and a declared reverse that drives forward.
    for windows in ([], [[10, 24]]):
        wrong = copy.deepcopy(checks)
        wrong["vehicles"][0]["reversing"] = windows
        assert {r for _, r, *_ in judge(wrong, samples, muted)} == {"3 facing"}
    leaky = copy.deepcopy(samples)
    leaky["frames"]["4"]["pairs"][1]["inside"] = "open"
    assert [r[:2] for r in judge(checks, leaky, muted)] == [("WARN", "9 inside")]

    small, big, far = box(1), box(4), box(1, (9, 0, 0))
    lid_off = (big[0], big[1][2:])
    two = (far[0] + small[0], far[1] + [tuple(i + 8 for i in t) for t in small[1]])  # one part in, one out
    assert parts(8, big[1])[0][2] and not parts(8, lid_off[1])[0][2] and len(parts(16, two[1])) == 2
    decal = (big[0] + [(9, 9, 9), (9, 9, 8), (9, 8, 9)], big[1] + [(8, 9, 10)])  # an open patch beside a closed body
    shell = (big[0] + box(4.1)[0], big[1] + [(a + 8, c + 8, b + 8) for a, b, c in box(4.1)[1]])  # flipped copy around it
    assert enclosed(small, decal) == "closed" and enclosed(small, shell) == "closed"
    assert enclosed(small, big) == "closed" and enclosed(two, big) == "closed"
    assert enclosed(big, small) is None and enclosed(far, big) is None and enclosed(small, lid_off) == "open"
    print("caught: a mesh wholly inside another, by geometry")

    def refused(c, s, m):
        try:
            judge(c, s, m)
        except BadInput:
            return True
        return False
    for key in SECTIONS:
        assert refused({k: v for k, v in checks.items() if k != key}, samples, muted), key
    assert refused(checks, samples, None)
    gap = copy.deepcopy(samples)
    del gap["frames"]["12"]
    assert refused(checks, gap, muted)
    gap = copy.deepcopy(samples)
    gap["frames"]["12"]["pairs"].pop()
    assert refused(checks, gap, muted)
    assert refused({**checks, "resting": [{"object": "Ghost", "height": 0}]}, samples, muted)
    print("selftest ok")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("checks")
    p.add_argument("samples")
    p.add_argument("--muted")
    a = p.parse_args()
    try:
        data = []
        for path in (a.checks, a.samples, a.muted):
            if path:
                with open(path, encoding="utf-8") as f:
                    data.append(json.load(f))
        found = judge(*data)
    except (BadInput, OSError, ValueError, KeyError, TypeError) as e:
        print(f"BAD INPUT {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    print("\n".join(report(found)) or "PASS: no exact rule broke")
    return 1 if any(level == "FAIL" for level, *_ in found) else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main())

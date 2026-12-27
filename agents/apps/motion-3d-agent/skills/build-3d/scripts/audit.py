"""Look for build faults in a Stage: broken meshes, loose parts, framing, labels. No 3D engine.

judge(stage, checks) -> [(level, rule, what, frame, measured)], as in physics.py. Run by preflight.py.
Exact rules may FAIL; estimates only WARN. The rules are listed in check-3d's references/faults.md.
"""
import fnmatch
import json
import math
import re
from collections import Counter

import numpy as np

import spread
from meshes import winding
from physics import span
from shapes import Mesh, folded, volume
from stage import rotation, tris


def corners(m: Mesh):
    t = np.array(tris(m))
    return m.v[t[:, 0]], m.v[t[:, 1]], m.v[t[:, 2]]


def first_hit(eye, target, tri):
    """Nearest hit along eye -> target as a share of the way, or None."""
    a, b, c = tri
    d = target - eye
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = (e1 * p).sum(axis=1)
    ok = np.abs(det) > 1e-14
    inv = 1 / np.where(ok, det, 1)
    s = eye - a
    u = (s * p).sum(axis=1) * inv
    q = np.cross(s, e1)
    v, t = (q * d).sum(axis=1) * inv, (e2 * q).sum(axis=1) * inv
    hit = t[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)]
    return hit.min() if len(hit) else None


def project(st, pts, i):
    """Points -> (across, up) as 0..1 of the frame, and the distance in front of the camera."""
    m = np.linalg.inv(st.world("Camera", i))
    q = np.einsum("ij,nj->ni", m[:3, :3], pts) + m[:3, 3]
    far = -q[:, 2]
    k = st.lens / 36 / np.where(np.abs(far) < 1e-9, 1e-9, far)
    return np.stack([0.5 + q[:, 0] * k, 0.5 + q[:, 1] * k * st.size[0] / st.size[1]], axis=1), far


def ray(st, spot):
    """The direction, in the camera's axes, through a spot (across, up) of the frame."""
    k = 36 / st.lens
    return np.array([(spot[0] - 0.5) * k, (spot[1] - 0.5) * k * st.size[1] / st.size[0], -1.0])


def raster(st, i, names, lo=(0, 0), hi=(1, 1), cols=96, rows=54):
    """What the camera sees in a piece of the picture: (distance, index into names or -1) for each cell [col, row]."""
    view, (lo, hi), cells = np.linalg.inv(st.world("Camera", i)), np.array([lo, hi], float), np.array([cols, rows])
    depth, own = np.full((cols, rows), np.inf), np.full((cols, rows), -1)
    k = st.lens / 36 * np.array([1, st.size[0] / st.size[1]])
    for n, name in enumerate(names):
        q = np.einsum("ij,nj->ni", view[:3, :3], st.verts(name, i)) + view[:3, 3]
        if q[:, 2].max() < -0.05:
            at = 0.5 + q[:, :2] * k / -q[:, 2:]
            if (at.max(axis=0) < lo).any() or (at.min(axis=0) > hi).any():  # all of it is outside this piece
                continue
        t = q[np.array(tris(st.nodes[name].mesh))]
        if st.nodes[name].role == "" and not st.nodes[name].patch:  # a closed thing: its far side is never the nearest
            t = t[(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * t[:, 0]).sum(axis=1) < 0]
            if not len(t):
                continue
        done = []
        for _ in range(12):  # halve every triangle until it fits in one cell
            far = -t[..., 2]
            t, far = t[far.max(axis=1) > 0.05], far[far.max(axis=1) > 0.05]
            at = (0.5 + t[..., :2] * k / np.maximum(far, 0.05)[..., None] - lo) / (hi - lo) * cells
            near = ((at.max(axis=1) >= 0) & (at.min(axis=1) <= cells)).all(axis=1) | (far.min(axis=1) < 0.05)
            t, at, far = t[near], at[near], far[near]
            small = (np.ptp(at, axis=1).max(axis=1) <= 0.9) & (far.min(axis=1) >= 0.05)
            done.append(t[small].mean(axis=1))
            t = t[~small]
            if not len(t):
                break
            a, b, c = t[:, 0], t[:, 1], t[:, 2]
            d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
            t = np.concatenate([np.stack(x, axis=1) for x in ((a, d, f), (d, b, e), (f, e, c), (d, e, f))])
        m = np.concatenate(done)
        far = -m[:, 2]
        at = np.floor((0.5 + m[:, :2] * k / far[:, None] - lo) / (hi - lo) * cells).astype(int)
        ok = ((at >= 0) & (at < cells)).all(axis=1)
        mine = np.full((cols, rows), np.inf)
        np.minimum.at(mine, tuple(at[ok].T), far[ok])
        own[mine < depth] = n
        depth = np.minimum(depth, mine)
    return depth, own


def pieces(mask):
    """The connected pieces of a grid of True and False, each a list of cells."""
    left, out = set(zip(*np.nonzero(mask))), []
    while left:
        todo = [left.pop()]
        for a, b in todo:
            for c in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                if c in left:
                    left.remove(c)
                    todo.append(c)
        out.append(todo)
    return out


def words(x):
    """Every text inside a fact's check."""
    return {x} if isinstance(x, str) else set().union(*map(words, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list)) else set()


def contrast(a, b):
    def lum(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    x, y = sorted((lum(a), lum(b)))
    return (y + 0.05) / (x + 0.05)


def behind(st, part, hub, radius, i):
    """Whether the round thing `hub` hides this part, which stands on it or goes round it, on frame index i."""
    eye, c, p = (st.world(n, i)[:3, 3] for n in ("Camera", hub, part))
    p = c + (p - c) * 1.06  # a little above the ground it stands on
    way = p - eye
    t = np.clip((c - eye) @ way / (way @ way), 0, 1)
    return bool(np.linalg.norm(eye + t * way - c) < radius and t < 1)


def crossed(st, start, tip, part, i):
    """The part whose picture the line of a label runs over on its way to `part`, and for how long (a share of the picture's width).
    What encloses the target does not count: its line has to cross that."""
    eye, spots = st.world("Camera", i), np.linspace(start, tip, 26)[1:-1]
    own, best = set(st.family(part)), (None, 0.0)
    long = math.hypot(tip[0] - start[0], (tip[1] - start[1]) * st.size[1] / st.size[0])
    for o in st.nodes.values():
        if o.mesh is None or o.patch or o.name in own or o.name == "Floor" or o.role in ("label", "eye", "set", "backdrop", "sign") or st.value(o.name, "fade", i) > 0.5:
            continue
        v = st.verts(o.name, i)
        q, far = project(st, v, i)
        lo, hi = q.min(axis=0), q.max(axis=0)
        if far.min() <= 0 or ((lo <= tip) & (tip <= hi)).all():
            continue
        near = [p for p in spots if ((lo <= p) & (p <= hi)).all()]
        if len(near) * long / 25 > best[1]:
            tri = corners(Mesh(v, o.mesh.f, o.mesh.m))
            over = sum(first_hit(eye[:3, 3], eye[:3, 3] + 1e4 * eye[:3, :3] @ ray(st, p), tri) is not None for p in near) * long / 25
            best = max(best, (o.name, over), key=lambda b: b[1])
    return best


def judge(st, checks):
    out, n = [], len(st.frames)
    some = sorted({0, n // 4, n // 2, 3 * n // 4, n - 1})
    seen = lambda name, i: st.value(name, "fade", i) < 0.5  # noqa: E731

    def bad(rule, what, i, measured, level="FAIL"):
        out.append((level, rule, what, int(st.frames[i]), measured))
    solid = [p for p in st.nodes.values() if p.mesh is not None and p.role not in ("label", "eye") and p.name != "Floor"]

    # 16 mesh: closed, facing out, no crushed faces
    for p in solid:
        a, b, c = corners(p.mesh)
        area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
        if not p.patch:
            ways = Counter(e for q in p.mesh.f for e in zip(q, q[1:] + q[:1]))
            edges = Counter((min(e), max(e)) for e in ways.elements())
            # an odd count is a hole or an extra face; four faces on one edge is a closed surface that touches itself
            loose, crowd = (sum(1 for k in edges.values() if w(k)) for w in (lambda k: k % 2, lambda k: k > 2 and not k % 2))
            if crowd and not loose:
                bad("16 mesh", p.name, 0, f"{crowd} pinched edges: round the sharp rim there (a wider k) or use smaller cells, then look at it", "WARN")
            if loose:
                bad("16 mesh", p.name, 0, f"{loose} edges with one or three faces: a hole or a fold")
            elif (a * np.cross(b, c)).sum() <= 0 and p.role != "backdrop":
                bad("16 mesh", p.name, 0, "inside out: its faces point inwards")
            elif not crowd and max(ways.values()) > 1:  # two neighbours should run along their edge in opposite ways
                bad("16 mesh", p.name, 0, f"{sum(k > 1 for k in ways.values())} edges between faces that point opposite ways: some are turned over")
            if (area < 1e-12).any():
                bad("16 mesh", p.name, 0, f"{int((area < 1e-12).sum())} crushed faces", "WARN")
        if any(st.value(p.name, ch, i) <= 0 for ch in ("sx", "sy", "sz") for i in some):
            bad("16 mesh", p.name, 0, "a scale of zero or less turns it inside out")

    # 10 undeclared: whatever stands free in the scene is named by some rule that says what holds it up
    held = {e["object"] for k in ("support", "falling", "vehicles", "liquid") for e in checks[k]}
    held |= {e["part"] for e in checks["attached"]} | {x for e in checks["feet"] for x in e["feet"]}
    for p in st.nodes.values():
        fam = set(st.family(p.name)) if p.parent is None else set()
        if not fam & held and any(q.name in fam and q.role == "" for q in solid):
            bad("10 undeclared", p.name, 0, "no rule says what holds it up: add it to support", "WARN")
        several = [q for q in solid if q.name in fam and q.role == "" and not q.patch]
        if len(several) > 1 and p.name not in {e["object"] for e in checks["whole"]}:
            bad("10 undeclared", p.name, 0, f"{len(several)} parts, and whole does not name it: a loose one would pass", "WARN")
    sized = {x for e in checks["facts"] if isinstance(e["check"], dict) and (e["check"]["kind"] == "ratio" and "from" not in e["check"]
             or e["check"]["kind"] == "order" and "size" in e["check"]) for x in e["check"].get("of", e["check"].get("names"))}
    for e in checks["in_frame"]:
        if "tall" not in e and not e.get("turns") and e["object"] not in sized:
            bad("10 undeclared", e["object"], 0, "nothing says how big it is: give tall, or a ratio fact", "WARN")

    # 17 one piece: declared subjects have no part hanging loose, at up to nine moments of their frames
    def loose_parts(name, i, free=()):
        fam = [st.nodes[k] for k in st.family(name) if not any(k in st.family(x) for x in free) and st.nodes[k] in solid and st.nodes[k].role != "sign" and not st.nodes[k].patch and seen(k, i)]
        world = {p.name: st.verts(p.name, i) for p in fam}

        def apart(a, b):
            return max((world[a].min(axis=0) - world[b].max(axis=0)).max(), (world[b].min(axis=0) - world[a].max(axis=0)).max()) > 0.002
        left, reach = {p.name for p in fam}, []
        if left:
            reach = [max(left, key=lambda k: np.ptp(world[k], axis=0).prod())]
            left -= set(reach)
        for k in reach:
            for o in sorted(left):
                if not apart(o, k) and (touch(st, world, k, o) or touch(st, world, o, k)):
                    reach.append(o)
            left -= set(reach)
        return {o: "FAIL" if all(apart(o, k) for k in reach) else "WARN" for o in left}
    for e in checks["whole"]:
        if e.get("apart"):  # a stated reason why its parts do not all touch
            continue
        name, frames, was = e["object"], span(e, checks), None
        for f in sorted({frames[round(k * (len(frames) - 1) / 8)] for k in range(9)}):
            i = f - st.first
            root = np.linalg.inv(st.world(name, i))
            large = np.linalg.norm(st.world(name, i)[:3, 0])  # a gap in a thing that is still growing is too small to be seen
            now = np.concatenate([[*(root @ st.world(k, i)).ravel(), st.value(k, "fade", i), large, *(st.value(k, "#" + x, i) for x in st.nodes[k].keys)] for k in st.family(name)])
            if was is None or np.abs(now - was).max() > 1e-6:  # nothing moved or grew: same answer as before
                found, was = loose_parts(name, i, e.get("free", ())), now
            for o, level in sorted(found.items()):
                bad("17 one piece", f"{o} of {name}", i, "does not touch the rest", level)

    # 18 left and right: pairs named .L and .R mirror each other
    for p in solid:
        if p.name.endswith(".L") and p.name[:-1] + "R" in st.nodes:
            q = st.nodes[p.name[:-1] + "R"]
            a, b = (np.concatenate([x.mesh.v.min(axis=0), x.mesh.v.max(axis=0)]) for x in (p, q))
            at, bt = (np.array([x.rest[c] for c in "xyz"]) for x in (p, q))
            fits = [np.abs(at * f - bt).max() < 1e-3 and np.abs(np.sort(a.reshape(2, 3) * f, axis=0) - b.reshape(2, 3)).max() < 1e-3
                    for f in ((-1, 1, 1), (1, -1, 1))]
            if not any(fits):
                bad("18 left and right", p.name[:-2], 0, "the two sides do not mirror", "WARN")

    # 19 flicker: two parts share a flat plane
    planes = {}
    for p in solid:
        a, b, c = corners(Mesh(st.verts(p.name, 0), p.mesh.f, p.mesh.m))
        nrm = np.cross(b - a, c - a)
        area = np.linalg.norm(nrm, axis=1)
        big = (area > 2e-4) & (nrm[:, 2] > -0.99 * area)  # nobody sees two undersides
        nrm = nrm[big] / area[big][:, None]
        for w, off, x, y, z in zip(nrm.round(3) + 0.0, (nrm * a[big]).sum(axis=1), a[big], b[big], c[big]):
            planes.setdefault((*w, round(off, 4)), {}).setdefault(p.name, []).append((x, y, z))
    clash = set()
    for who in planes.values():
        for a in who:
            for b in who:
                if a < b and (a, b) not in clash:
                    if covers(who[a], who[b]) or covers(who[b], who[a]):
                        clash.add((a, b))
    for a, b in sorted(clash):
        bad("19 flicker", f"{a} and {b}", 0, "share a flat plane: set one 2 mm proud", "WARN")

    for p in solid:
        if p.shadow and st.shines(p):
            bad("19 flicker", p.name, 0, "a light or a flat symbol casts a shadow", "WARN")

    # 20 the look `real` is judged by eye in these two places only: a bright lawn or sky throws its colour on metal
    where = getattr(st, "place_name", "studio")
    if st.look == "real" and where not in ("space", "studio"):
        bad("20 framing", "PLACE", 0, f"real materials are ready for space and studio only, not for {where}", "WARN")
    # 20 framing: declared subjects stay in the picture, in front of the camera and large enough
    if "Camera" not in st.nodes:
        bad("20 framing", "Camera", 0, "the scene has no camera")
        return out
    for e in checks["in_frame"]:
        edge = e.get("margin", 0.02)
        shaped = [c["frames"][0] for c in checks.get("changed", []) if c["kind"] == "shape" and c["object"] in st.family(e["object"])]  # from then on it is meant to have another size
        for f in span(e, checks):
            i = f - st.first
            v = st.family_verts(e["object"], i)
            high = np.ptp(v[:, 2])
            if "tall" in e and f <= min(shaped, default=f) and abs(high / e["tall"] - 1) > (0.05 if f == span(e, checks)[0] else 0.3):  # room for a squash
                bad("20 framing", f"{e['object']} size", i, f"{high:.2f} m tall, planned {e['tall']:g}", "WARN")
            uv, far = project(st, v, i)
            if far.min() < 0.1:
                bad("20 framing", e["object"], i, "reaches the camera")
                continue
            lo, hi = uv.min(axis=0), uv.max(axis=0)
            if lo.min() < edge or hi.max() > 1 - edge:
                bad("20 framing", e["object"], i, f"spans {lo[0]:.2f}-{hi[0]:.2f} across, {lo[1]:.2f}-{hi[1]:.2f} up")
            if (hi - lo).max() < e.get("least", 0.15):
                bad("20 framing", e["object"], i, f"only {(hi - lo).max():.0%} of the frame", "WARN")
    for i in range(n):
        m = st.world("Camera", i)
        roll = np.degrees(np.arcsin(np.clip(m[2, 0], -1, 1)))
        if abs(roll) > 0.5:
            bad("20 framing", "Camera", i, f"tilted sideways {abs(roll):.0f} degrees: the picture leans", "WARN")
        turn = np.degrees(np.arctan2(*np.abs(m[:2, 2])))
        if st.floor and st.floor["wall"]:
            (a, b), far = project(st, np.array([(-2, 5.5, 0.3), (2, 5.5, 0.3)]), i)  # along the foot of the wall
            slant = np.degrees(np.arctan2((b[1] - a[1]) * st.size[1], (b[0] - a[0]) * st.size[0]))
            if turn > 25 or st.look != "real" and far.min() > 0 and abs(slant) > 1:  # in the look real the camera turns slowly on purpose, and there is only a soft glow to see
                bad("20 framing", "Camera facing", i, f"looks {turn:.0f} degrees off the back wall: the horizon slants; turn the subject instead", "WARN")
    main = {n: e["object"] for e in checks["in_frame"] for n in st.family(e["object"])}
    drawn = [p.name for p in solid + [p for p in st.nodes.values() if p.role == "eye"]]
    calm = np.linalg.norm(np.diff(st.path("Camera"), axis=0, append=st.path("Camera")[-1:]), axis=1)
    middle = min(range(n), key=lambda i: (calm[max(0, i - 6):i + 7].max() > 0.01, abs(i - n // 2)))  # not while the camera is on its way
    for i in {0, middle} if any(p.role == "backdrop" for p in solid) else ():
        names = [k for k in drawn if seen(k, i)]
        own = raster(st, i, names)[1]
        for j in sorted(set(own.ravel()) - {-1}):
            shows = own == j
            wide = shows[0].any() and shows[-1].any()  # scenery that leaves the picture on both sides belongs behind the subject
            parts = pieces(shows) if st.nodes[names[j]].role == "backdrop" and not wide else ()
            for cells in parts if len(parts) < 8 else ():  # stars are scattered by nature
                if not 3 <= len(cells) <= 50 or {0, 95} & {a for a, _ in cells}:
                    continue
                # hidden on one side by a subject, and ending in the open on the other: not a gap between two subjects
                sides = [[main.get(names[own[a + x, b]]) if own[a + x, b] >= 0 else None for a, b in cells if own[a + x, b] != j] for x in (-1, 1)]
                covered = [sum(q is not None for q in s) / len(s) for s in sides]
                if max(covered) > 0.5 and min(covered) < 0.3 and len(max(parts, key=len)) < 500:  # a hill seen at large elsewhere is no riddle
                    who = next(q for q in sides[covered.index(max(covered))] if q)
                    bad("20 framing", names[j], i, f"a small piece of it shows beside {who} and looks like a stray part: move it", "WARN")
    # what hangs on a thing (arrows, beads, eyes) shows before any solid part of that thing does. For beads that can be right: vapour comes before its cloud
    told = set()
    for p in st.nodes.values():
        up, body = p.parent if p.role in ("sign", "eye") and p.mesh is not None else None, []
        while up and not body:  # the nearest thing it hangs on that has a solid part
            body, on = [k for k in st.family(up) if st.nodes[k].mesh is not None and st.nodes[k].role == "" and not st.nodes[k].patch], up
            up = st.nodes[up].parent
        there = [i for i in range(n) if any(st.value(k, "fade", i) < 0.995 for k in body)]
        group = p.name.rsplit(".", 1)[0] if p.role == "sign" else p.name  # one word for all beads of one flow
        for i in range(there[0]) if there and group not in told else ():
            if seen(p.name, i):
                uv, far = project(st, st.verts(p.name, i), i)
                if ((far > 0) & (uv > 0).all(axis=1) & (uv < 1).all(axis=1)).any():
                    bad("20 framing", p.name, i, f"shows before {on} does, which it hangs on", "WARN" if p.role == "sign" else "FAIL")
                    told.add(group)
                    break
    for name, ends in st.arrows.items():
        on = [i for i in range(n) if seen(name, i)]
        if not on or not ends[0]:
            bad("20 framing", name, 0, "never shown" if not on else "an arrow that names no start and end", "WARN")
            continue
        for i in (on[0], on[len(on) // 2], on[-1]):
            tip = [st.world(name, i)[:3, :3] @ q + st.world(name, i)[:3, 3] for q in ends[1]]
            for q, part, word in zip((tip[0], tip[-1]), ends[0], ("start", "end")):
                v = st.family_verts(part, i)
                off = np.linalg.norm(np.maximum(0, np.maximum(v.min(axis=0) - q, q - v.max(axis=0))))
                if off > ends[2]:
                    bad("20 framing", name, i, f"its {word} is {off:.2f} m from {part}", "WARN")
            for part in ends[0]:
                hull, _ = project(st, st.family_verts(part, i), i)
                mid, _ = project(st, np.array(tip[8:-8]), i)
                over = ((mid > hull.min(axis=0)) & (mid < hull.max(axis=0))).all(axis=1).mean()
                if over > 0.5:
                    bad("20 framing", name, i, f"is drawn across {part}", "WARN")
    for p in solid:
        for i in some:
            if not p.patch and p.role != "backdrop" and seen(p.name, i):
                v = st.verts(p.name, i)
                eye = st.world("Camera", i)[:3, 3]
                if (v.min(axis=0) < eye).all() and (eye < v.max(axis=0)).all():
                    if winding([eye], *corners(Mesh(v, p.mesh.f, p.mesh.m)))[0] > 0.5:
                        bad("20 framing", p.name, i, "the camera is inside it")

    subjects = {e["object"] for e in checks["in_frame"]}.union(*[words({k: v for k, v in e["check"].items() if k != "kind"})
                                                                 for e in checks["facts"] if isinstance(e["check"], dict)])

    def named(o):
        """Is this scenery, or what carries it, named in a fact or in in_frame? Then a label may not cover it."""
        return any(fnmatch.fnmatchcase(k, w) for k in st.nodes if o.name in st.family(k) for w in subjects)

    # 21 labels: inside the safe area, apart, readable, long enough, pointing at something visible
    labels = [p for p in st.nodes.values() if p.role == "label" and p.name + ".text" in st.nodes]
    boxes, lines = {}, []
    for p in labels:
        text = st.nodes[p.name + ".text"]
        on = [i for i in range(n) if seen(p.name, i)]
        if not on:
            bad("21 labels", p.name, 0, "never shown")
            continue
        uv, _ = project(st, st.verts(p.name, on[len(on) // 2]), on[len(on) // 2])  # it grows a little when it comes
        lo, hi = uv.min(axis=0), uv.max(axis=0)
        boxes[p.name] = (lo, hi, set(on))
        if lo.min() < 0.05 or hi.max() > 0.95:
            bad("21 labels", p.name, on[0], "leaves the safe area, 5% from each edge")
        k = 0.3 * 36 / st.lens * min(st.size[1] / st.size[0], 9 / 16)  # of a wide picture; a square one is read from as near
        if text.fit[0] / k < 0.045:
            bad("21 labels", p.name, on[0], f"letters are {text.fit[0] / k:.1%} of the frame height; use 4.5% or more", "WARN")
        ratio = contrast(st.paints[p.paint[0]]["base"], st.paints[text.paint[0]]["base"])
        if ratio < 4.5:
            bad("21 labels", p.name, on[0], f"contrast {ratio:.1f}:1; use 4.5:1 or more")
        need = max(1.0, 0.5 + 0.3 * len(text.text.split()))
        if len(on) / st.fps < need:
            bad("21 labels", p.name, on[0], f"shown {len(on) / st.fps:.1f} s; its words need {need:.1f} s", "WARN")
        moments, full = {on[len(on) // 4], on[len(on) // 2], on[3 * len(on) // 4]}, set()
        for o in solid:  # the camera moves in until this reaches from edge to edge: no place is free of it
            for q, far in (project(st, st.verts(o.name, i), i) for i in moments):
                if far.min() > 0 and ((q.min(axis=0) < 0) & (q.max(axis=0) > 1)).any():
                    full.add(o.name)
        slides = np.ptp(st.path(p.name), axis=0).max() > 1e-6
        for i in moments:
            if slides:  # it goes along with its thing
                at = project(st, st.verts(p.name, i), i)[0]
                lo, hi = at.min(axis=0), at.max(axis=0)
            for o in solid:
                if o.name not in full and (o.role not in ("set", "backdrop") or named(o)) and o.name not in getattr(p, "over", ()) and seen(o.name, i):
                    v = st.verts(o.name, i)
                    q, far = project(st, v, i)
                    if far.min() > 0 and ((q.max(axis=0) < lo) | (q.min(axis=0) > hi)).any():
                        continue
                    eye, tri = st.world("Camera", i), corners(Mesh(v, o.mesh.f, o.mesh.m))
                    # look through a grid of spots on the plate: a plain block may have no corner behind it
                    if any(first_hit(eye[:3, 3], eye[:3, 3] + 1e4 * eye[:3, :3] @ ray(st, lo + (hi - lo) * (x, y)), tri) is not None
                           for x in np.linspace(0.05, 0.95, 9) for y in (0.1, 0.5, 0.9)):
                        bad("21 labels", p.name, i, f"covers part of {o.name}", "WARN")
        lo, hi, _ = boxes[p.name]
        if hasattr(p, "points_at"):
            part, points = p.points_at[0], np.broadcast_to(p.points_at[1], (n, 3))
            i = on[len(on) // 2]
            m = st.world(part, i)
            t2 = project(st, (m[:3, :3] @ points[i] + m[:3, 3])[None], i)[0][0]
            other, share = crossed(st, np.clip(t2, lo, hi), t2, part, i)
            if share > 0.06:
                bad("21 labels", p.name, i, f"its line runs across {other} on the way to {part}", "WARN")
            start = np.clip(t2, lo, hi)
            lines.append((p.name, part, i, start + (t2 - start) * np.linspace(0, 1, 100)[:, None]))
            if any(st.nodes[x].mesh is not None for x in st.family(part)):
                q, _ = project(st, st.family_verts(part, on[len(on) // 2]), on[len(on) // 2])
                if np.ptp(q, axis=0).max() < 0.6 * text.fit[0] / k:  # the marker is 0.4 of a letter's height wide
                    bad("21 labels", p.name, on[len(on) // 2], f"its marker hides {part}, which is that small: move closer", "WARN")
            for i in {on[0], on[len(on) // 2], on[-1]}:
                m = st.world(part, i)
                tip = m[:3, :3] @ points[i] + m[:3, 3]
                t2, _ = project(st, tip[None], i)
                if not (0 <= t2).all() or not (t2 <= 1).all():
                    bad("21 labels", p.name, i, f"points at {part} outside the picture")
                elif (lo < t2[0]).all() and (t2[0] < hi).all():
                    bad("21 labels", p.name, i, f"covers the spot on {part} it points at", "WARN")
                own = [corners(Mesh(st.verts(x, i), st.nodes[x].mesh.f, st.nodes[x].mesh.m)) for x in st.family(part) if st.nodes[x].mesh is not None]
                dot = 0.2 * text.fit[0] / k * np.array([st.size[1] / st.size[0], 1])  # half as wide as the marker
                eye = st.world("Camera", i)
                if own and all(first_hit(eye[:3, 3], eye[:3, 3] + eye[:3, :3] @ ray(st, t2[0] + dot * d), tri) is None
                               for tri in own for d in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):
                    bad("21 labels", p.name, i, f"its dot lies beside {part}, not on it", "WARN")
                eye = st.world("Camera", i)[:3, 3]
                for o in solid:
                    if (o.name != part or points[i].any()) and seen(o.name, i) and not any(st.paints[k]["shell"] for k in o.paint):
                        t = first_hit(eye, tip, corners(Mesh(st.verts(o.name, i), o.mesh.f, o.mesh.m)))
                        if t is not None and t < 0.995 - 0.01 / np.linalg.norm(tip - eye):
                            bad("21 labels", p.name, i, f"points at {part}, but {o.name} hides that spot", "WARN")
                            break
        for e in checks["facts"]:  # does the label say, and point at, what its fact is about?
            if p.name not in e.get("labels", []):
                continue
            about = words({k: v for k, v in e["check"].items() if k != "kind"}) if isinstance(e["check"], dict) else set()
            if about and hasattr(p, "points_at"):
                kin = [k for k in st.nodes if p.points_at[0] in st.family(k)] + st.family(p.points_at[0])
                if not any(fnmatch.fnmatchcase(k, w) for k in kin for w in about):
                    bad("21 labels", p.name, on[0], f"points at {p.points_at[0]}, which its fact {e['id']!r} does not check", "WARN")
            told = re.findall(r"\d+", re.sub(r"^\d+[.)] ", "", text.text).replace(",", ""))  # not the number of a step
            known = re.findall(r"\d+", json.dumps([e["claim"], e.get("number"), e.get("note"), e["check"]]).replace(",", ""))
            if set(told) - set(known):
                bad("21 labels", p.name, on[0], f"says {' '.join(sorted(set(told) - set(known)))}, a number its fact {e['id']!r} does not hold", "WARN")
    for name, part, i, line in lines:  # nor through the words of another label
        for o, (lo, hi, there) in boxes.items():
            if o != name and i in there and ((lo < line) & (line < hi)).all(axis=1).any():
                bad("21 labels", name, i, f"its line runs across the words of {o} on the way to {part}", "WARN")
    names = sorted(boxes)
    for k, a in enumerate(names):
        for b in names[k + 1:]:
            (la, ha, oa), (lb, hb, ob) = boxes[a], boxes[b]
            both = sorted(oa & ob)
            slide = [k for k in (a, b) if np.ptp(st.path(k), axis=0).max() > 1e-6]  # some labels go along with their part
            for i in both[::max(1, len(both) // 12)] if slide else both[:1]:
                if slide:
                    (la, ha), (lb, hb) = ((q.min(axis=0), q.max(axis=0)) for q in (project(st, st.verts(k, i), i)[0] for k in (a, b)))
                if (np.minimum(ha, hb) + 0.01 > np.maximum(la, lb)).all():
                    bad("21 labels", f"{a} and {b}", i, "overlap or touch")
                    break
    for p in labels:
        for part in (p.name, p.name + ".text"):
            half = [i for i in range(n) if 0.01 < st.value(part, "fade", i) < 0.99]
            if half:
                bad("21 labels", p.name, half[0], f"is half see-through on {len(half)} frames: that is grain, not words")
                break
    # 20 a place that a step speaks of can be seen, by day or by night as the step says
    for e in checks.get("shows", []):
        for i in np.linspace(*(f - st.first for f in e["frames"]), 6).astype(int):
            up, sun = (st.world(n, i)[:3, 3] - st.world(e["around"], i)[:3, 3] for n in (e["object"], e["lamp"]))
            high = up @ sun / np.linalg.norm(up) / np.linalg.norm(sun)
            fault = (f"is behind {e['around']} while its step speaks of it" if behind(st, e["object"], e["around"], e["radius"], i) else
                     "is in the dark, but its event is by day" if e["state"] == "day" and high < 0.15 else
                     "is in the light, but its event is by night" if e["state"] == "night" and high > -0.1 else None)
            if fault:
                bad("20 framing", e["object"], i, fault)
                break
    # 15 the words name one event and the picture shows another; a warning, because a line may speak of two
    for e in checks.get("odd", []):
        bad("15 facts", e["object"], e["frames"][0] - st.first, f"its words say {e['says']!r}, but EVENTS shows {e['event']!r} in this step", "WARN")
    # 20 a step in which only the camera and the words move explains nothing
    talkers = {k for e in checks.get("talking", []) for k in st.family(e.split(".")[0])}  # a character sways and points in every step
    for e in checks.get("lively", []) + checks.get("promised", []):
        f0, f1 = (f - st.first for f in e["frames"])
        look = (f0 + (f1 - f0) * np.array([0, 0.13, 0.31, 0.57, 0.83, 1])).astype(int)  # uneven: beads come round again at even times
        flows = [p.name for p in solid if p.role == "sign"]
        parts = [p.name for p in solid if p.role not in ("sign", "set", "backdrop") and p.name not in talkers]
        wide = np.ptp(np.concatenate([st.verts(k, f0) for k in parts]), axis=0).max()

        def lives(k, part):
            shown = [i for i in look if st.value(k, "fade", i) < 0.5]
            if part and 0 < len(shown) < len(look):
                return True
            if any(np.ptp(turn["share"][look]) > 0.02 for turn in st.nodes[k].turns):
                return True
            v = [st.verts(k, i) for i in shown]
            return any(np.abs(b - a).max() > 0.01 * wide for a, b in zip(v, v[1:]))
        if not any(lives(k, True) for k in parts) and not any(lives(k, False) for k in flows):
            bad("20 framing", e["object"], f0, "nothing but the camera moves in this step" + (f", but lines.json promises: {e['says']}" if "says" in e else ""), "WARN")
    # 28 a part that changes its shape or its look does what scene.py says, and one can see it
    for e in checks.get("changed", []):
        name, ends = e["object"], [f - st.first for f in e["frames"]]
        node, seconds = st.nodes[name], (ends[1] - ends[0]) / st.fps
        if e["kind"] == "shape":
            v = [st.verts(name, i) for i in ends]
            old, new = (volume(x, node.mesh.f) for x in v)
            if new <= 0:
                bad("28 change", name, ends[1], "its new shape is inside out")
            elif e["way"] == "larger" and new <= old or e["way"] == "smaller" and new >= old:
                bad("28 change", name, ends[1], f"is said to get {e['way']}, but its volume goes from {old:.4g} to {new:.4g} in the scene")
            a, b = (st.local(name, i) for i in ends)
            for share in (0.25, 0.5, 0.75) if new > 0 else ():  # every point goes straight to its new place, and what lies between was never drawn
                half = a + share * (b - a)
                left, least = volume(half, node.mesh.f), min(volume(a, node.mesh.f), volume(b, node.mesh.f))
                if left <= 0 or left < 0.6 * least or folded(a, half, node.mesh.f) > 0.02:
                    said = "is inside out" if left <= 0 else f"keeps only {left / least * 100:.0f}% of its volume" if left < 0.6 * least else "folds over itself"
                    bad("28 change", name, round(ends[0] + share * (ends[1] - ends[0])), f"{said} on the way to its new shape", "FAIL" if left <= 0 else "WARN")
                    break
            else:
                if new > 0 and folded(a, b, node.mesh.f) > 0.02:
                    bad("28 change", name, ends[1], "folds over itself in its new shape", "WARN")
            much = np.linalg.norm(v[1] - v[0], axis=1).max() / np.ptp(v[0], axis=0).max()
        else:
            turn = node.turns[e["layer"]]
            got = spread.covered(st, name, turn, ends)
            for i, have, said in zip(ends, got, e["share"]):
                if abs(have - said) > 0.03:
                    bad("28 change", name, i, f"its new look covers {have * 100:.0f}% of it, but scene.py says {said * 100:.0f}%")
            much = abs(got[1] - got[0])
            new, was = (st.paints[k] for k in (turn["paint"], node.turns[e["layer"] - 1]["paint"] if e["layer"] else node.paint[0]))
            if new["matter"] == was["matter"] and max(abs(int(new["base"][k:k + 2], 16) - int(was["base"][k:k + 2], 16)) for k in (1, 3, 5)) < 40:
                bad("28 change", name, ends[0], "its old and its new look are nearly alike", "WARN")
        if much < 0.05:
            bad("28 change", name, ends[1], f"changes by only {much * 100:.0f}%: too little to see", "WARN")
        if seconds < 1:
            bad("28 change", name, ends[0], f"changes within {seconds:.1f} s: too quick to follow", "WARN")
    # 12 two parts share a point on every frame, or the machine has come apart
    for e in checks.get("joined", []):
        gap = np.array([np.linalg.norm((st.world(e["part"], i) @ [*e["at"], 1] - st.world(e["to"], i) @ [*e["there"], 1])[:3]) for i in range(n)])
        if gap.max() > e["within"]:
            i = int(gap.argmax())
            bad("12 joints", f"{e['part']} and {e['to']}", i, f"the joint opens by {gap[i]:.3f} m; at its best it is {gap.min():.3f} m")
    # 20 a wheel that makes more than half a turn keeps its axle still, or it tumbles like a thrown coin
    for p in solid if checks.get("lively") else []:
        turn = np.array([st.value(p.name, c, slice(None)) * np.ones(n) for c in ("rx", "ry", "rz")]).T
        _, size, ways = np.linalg.svd(p.mesh.v - p.mesh.v.mean(axis=0), full_matrices=False)
        if np.ptp(turn, axis=0).max() < math.tau / 2 or size[1] < 0.98 * size[0] or size[2] > 0.7 * size[0]:
            continue  # it hardly turns, or it is not flat and round
        axle = np.array([rotation(*t) @ ways[2] for t in turn])
        off = np.degrees(np.arccos(np.clip(np.abs(axle @ axle[0]), 0, 1)))
        if off.max() > 20:
            bad("20 framing", p.name, int(off.argmax()), f"tumbles: its axle swings by {off.max():.0f} degrees while it turns", "WARN")
    return out


def covers(a, b):
    """Is the middle of a triangle of a inside a triangle of b? Both lie on one plane."""
    mid = np.array(a).mean(axis=1)
    p, q, r = (np.array(b)[:, k] for k in range(3))
    n = np.cross(q - p, r - p)
    side = [np.einsum("mtk,tk->mt", np.cross(y - x, mid[:, None] - x), n) for x, y in ((p, q), (q, r), (r, p))]
    return bool(((side[0] > 0) & (side[1] > 0) & (side[2] > 0)).any())


def touch(st, world, a, b):
    """Does part a reach into b, or come within 2 mm of its corners?"""
    m, other = st.nodes[b].mesh, st.nodes[a].mesh
    p, q, r = corners(Mesh(world[a], other.f, other.m))
    # its corners, then the middles of its edges and faces: a flat end sunk a little way into something round has its corners outside
    for v in (world[a], np.concatenate([(p + q) / 2, (q + r) / 2, (r + p) / 2, (p + q + r) / 3])):
        v = v[((v >= world[b].min(axis=0) - 0.002) & (v <= world[b].max(axis=0) + 0.002)).all(axis=1)]  # only what is near b can touch it
        if not len(v):
            continue
        v = v[np.random.default_rng(0).permutation(len(v))[:300]]  # not every n-th: equal pieces would show the same corner each time
        if (np.abs(winding(v, *corners(Mesh(world[b], m.f, m.m)))) > 0.5).any() or min(np.linalg.norm(world[b] - x, axis=1).min() for x in v) < 0.002:
            return True
    return False

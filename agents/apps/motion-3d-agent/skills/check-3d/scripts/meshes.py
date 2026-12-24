#!/usr/bin/env python3
"""Is one mesh inside another? Used by read_scene.py and preflight.py. Needs numpy, which Blender includes.

Usage: <blender> -b --factory-startup --python-exit-code 3 -P meshes.py -- --selftest
"""
import sys

import numpy as np


def winding(points, a, b, c):
    """How many times a surface wraps each point: about 1 inside a closed solid, 0 outside. a, b, c: triangle corners."""
    out = np.zeros(len(points))
    for i, p in enumerate(points):
        x, y, z = a - p, b - p, c - p
        lx, ly, lz = (np.linalg.norm(q, axis=1) for q in (x, y, z))
        det = (x * np.cross(y, z)).sum(axis=1)
        den = lx * ly * lz + (x * y).sum(axis=1) * lz + (y * z).sum(axis=1) * lx + (z * x).sum(axis=1) * ly
        out[i] = np.arctan2(det, den).sum() / (2 * np.arccos(-1.0))
    return out


def parts(count, tris):
    """[(faces, closed)] per loose part; closed when no edge has an odd number of faces."""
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
        out.append((np.array(faces), all(k % 2 == 0 for k in edges.values())))
    return out


def within(points, verts, tris):
    """Which points lie inside some part of a mesh: (inside a closed part, inside an open part, which is an estimate).
    Each part is judged alone, so the hollow of a closed shell counts as inside it."""
    points, verts = np.asarray(points, float), np.asarray(verts, float)
    sure, maybe = np.zeros(len(points), bool), np.zeros(len(points), bool)
    for faces, closed in parts(len(verts), tris):
        a, b, c = (verts[faces[:, k]] for k in range(3))
        near = ((points >= np.minimum(np.minimum(a, b), c).min(axis=0)) & (points <= np.maximum(np.maximum(a, b), c).max(axis=0))).all(axis=1)
        near &= ~(sure if closed else sure | maybe)
        if near.any():
            (sure if closed else maybe)[near] = np.abs(winding(points[near], a, b, c)) > 0.5
    return sure, maybe


def distance(points, verts, tris):
    """From each point to the nearest spot on the surface."""
    t = np.array(tris)
    a, b, c = (np.asarray(verts, float)[t[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
    out = np.zeros(len(points))
    for i, p in enumerate(points):
        over = np.ones(len(t), bool)
        best = np.full(len(t), np.inf)
        for q, r in ((a, b), (b, c), (c, a)):
            e = r - q
            over &= (np.cross(e, p - q) * n).sum(axis=1) >= 0
            k = np.clip(((p - q) * e).sum(axis=1) / np.maximum((e * e).sum(axis=1), 1e-15), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - q - k[:, None] * e, axis=1))
        out[i] = np.where(over, np.abs(((p - a) * n).sum(axis=1)), best).min()
    return out


def enclosed(a, b):
    """a, b: (verts, tris) whose surfaces do not cross. None, 'closed' when a part of a is inside a
    closed part of b, or 'open' when that part of b has holes, so inside is only an estimate."""
    sure, maybe = within([a[0][faces[0][0]] for faces, _ in parts(len(a[0]), a[1])], *b)
    return "closed" if sure.any() else "open" if maybe.any() else None


def watcher(slack):
    """Returns measure(name, inner verts, outer matrix, outer verts, outer tris) -> how much of inner is outside.
    slack: metres a point may stand out. A pair that did not move within its own frame is not measured again."""
    last = {}

    def measure(name, vi, m, vo, to):
        vi, vo, m = np.asarray(vi, float), np.asarray(vo, float), np.asarray(m, float).reshape(4, 4)
        turn = m[:3, :3] / np.maximum(np.linalg.norm(m[:3, :3], axis=0), 1e-12)
        own = [np.einsum("ji,nj->ni", turn, v - m[:3, 3]) for v in (vi, vo)]  # riding along with outer
        if name in last and all(x.shape == y.shape and np.abs(x - y).max() < 1e-5 for x, y in zip(own, last[name][0])):
            return last[name][1]
        far = np.argsort(-np.linalg.norm(vi - vo.mean(axis=0), axis=1))  # those furthest out, and a spread of the rest
        pick = vi[np.unique(np.concatenate([far[:300], far[::max(1, len(far) // 300)]]))]
        sure, maybe = within(pick, vo, to)
        out = ~(sure | maybe)
        out[out] = distance(pick[out], vo, to) > slack
        out = {"out": int(out.sum()), "of": len(pick), "closed": any(c for _, c in parts(len(vo), to))}
        last[name] = own, out
        return out
    return measure


# --- selftest ---
def box(size, shift=(0, 0, 0)):
    v = [[size * (i >> k & 1) - size / 2 + shift[k] for k in range(3)] for i in range(8)]
    t = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4),
         (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]
    return v, t


def ball(r, shift=(0, 0, 0), n=24):
    """A sphere: its box has corners that it does not fill."""
    v = [(0, 0, -r)] + [(r * np.sin(p) * np.cos(q), r * np.sin(p) * np.sin(q), -r * np.cos(p))
                        for p in np.linspace(0, np.arccos(-1.0), n + 1)[1:-1] for q in np.arange(n) * 2 * np.arccos(-1.0) / n] + [(0, 0, r)]
    t = []
    for i in range(n):
        j = (i + 1) % n
        t += [(0, 1 + j, 1 + i), (len(v) - 1, len(v) - 1 - n + i, len(v) - 1 - n + j)]
        for k in range(n - 2):
            a, b = 1 + k * n, 1 + (k + 1) * n
            t += [(a + i, a + j, b + j), (a + i, b + j, b + i)]
    return (np.array(v) + shift).tolist(), t


def selftest():
    small, big, far = box(1), box(4), box(1, (9, 0, 0))
    lid_off = (big[0], big[1][2:])
    two = (far[0] + small[0], far[1] + [tuple(i + 8 for i in t) for t in small[1]])  # one part in, one out
    assert parts(8, big[1])[0][1] and not parts(8, lid_off[1])[0][1] and len(parts(16, two[1])) == 2
    decal = (big[0] + [(9, 9, 9), (9, 9, 8), (9, 8, 9)], big[1] + [(8, 9, 10)])  # an open patch beside a closed body
    shell = (big[0] + box(4.1)[0], big[1] + [(a + 8, c + 8, b + 8) for a, b, c in box(4.1)[1]])  # flipped copy around it
    assert enclosed(small, decal) == "closed" and enclosed(small, shell) == "closed"
    assert enclosed(small, big) == "closed" and enclosed(two, big) == "closed"
    assert enclosed(big, small) is None and enclosed(far, big) is None and enclosed(small, lid_off) == "open"
    print("ok  caught a mesh wholly inside another, by geometry")
    sun, still = ball(1), np.eye(4)

    def out(inner, outer, m=still):
        return watcher(0.004)("x", inner[0], m, *outer)["out"]
    assert not out(ball(.3), sun) and not out(ball(.3), shell), "a core inside a ball, or in the hollow of a shell"
    assert not out(ball(1.003), sun), "standing out by less than the slack"
    assert out(ball(.3, (.6, .6, .6)), sun) and out(ball(1.02), sun) and out(far, sun)
    nook = box(2)  # one face of the inner box stands 3 mm proud of the outer one, as a cut face does
    assert not out(([(x, y, z if z < 0 else 1.003) for x, y, z in box(1.8)[0]], nook[1]), nook)
    assert out(([(x, y, z if z < 0 else 1.006) for x, y, z in box(1.8)[0]], nook[1]), nook)
    assert np.allclose(distance([(3, 0, 0), (2, 2, 0), (0, 0, 0)], *nook), [2, 2 ** 0.5, 1])
    print("ok  caught a core that pokes out of a ball but not out of its box")
    look, turn = watcher(0.004), np.eye(4)
    turn[:2, :2] = [[0.6, -0.8], [0.8, 0.6]]
    first = look("x", ball(.3)[0], still, *sun)
    assert look("x", (np.array(ball(.3)[0]) @ turn[:3, :3].T).tolist(), turn, (np.array(sun[0]) @ turn[:3, :3].T).tolist(), sun[1]) is first
    assert look("x", ball(.3, (.9, 0, 0))[0], still, *sun)["out"]
    print("meshes selftest: passes")


if __name__ == "__main__":
    selftest() if sys.argv[-1:] == ["--selftest"] else sys.exit(__doc__)

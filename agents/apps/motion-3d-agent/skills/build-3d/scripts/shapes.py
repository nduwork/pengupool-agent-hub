"""Closed cartoon meshes as plain numbers. No 3D engine: needs numpy, which Blender includes.

Axes: X forward, Y to the subject's left, Z up. Metres. A smooth body is a signed distance function
(negative inside); `skin` turns one into a closed mesh, so joined parts have no seam.
"""
from collections import namedtuple

import numpy as np

TAU = 2 * np.arccos(-1.0)
Mesh = namedtuple("Mesh", "v f m")  # vertices (N, 3), faces (index lists), material slot per face


def mesh(v, f, m=None):
    return Mesh(np.asarray(v, float), [tuple(int(i) for i in q) for q in f], list(m or [0] * len(f)))


# --- distance functions: points (N, 3) -> (N,) ---
def ellipsoid(centre, radii):
    """An egg or ball for union, cut and skin. centre (x, y, z), radii (along x, y, z)."""
    c, r = np.array(centre, float), np.array(radii, float)

    def f(p):
        a = np.linalg.norm((p - c) / r, axis=-1)
        b = np.linalg.norm((p - c) / (r * r), axis=-1)
        return np.where(b > 1e-9, a * (a - 1) / np.maximum(b, 1e-9), -r.min())
    return f


def capsule(a, b, ra, rb=None):
    """A rounded limb from a to b, with its own radius at each end."""
    a, d = np.array(a, float), np.array(b, float) - np.array(a, float)
    rb = ra if rb is None else rb

    def f(p):
        t = np.clip(((p - a) * d).sum(axis=-1) / (d * d).sum(), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
    return f


def box(centre, half, soft=0.03):
    """A box with soft edges for union, cut and skin. half: half its size along x, y, z."""
    c, h = np.array(centre, float), np.array(half, float) - soft

    def f(p):
        q = np.abs(p - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - soft
    return f


def cylinder(centre, radius, half, axis="Y", soft=0.01):
    """A round bar for union, cut and skin. half: half its length along axis."""
    c, k = np.array(centre, float), "XYZ".index(axis)

    def f(p):
        q = p - c
        r = np.sqrt(np.maximum((q * q).sum(axis=-1) - q[..., k] ** 2, 0)) - radius + soft
        h = np.abs(q[..., k]) - half + soft
        return np.hypot(np.maximum(r, 0), np.maximum(h, 0)) + np.minimum(np.maximum(r, h), 0) - soft
    return f


def union(*fs, k=0.05):
    """Join shapes; k is the width of the smooth blend in metres."""
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            e = g(p)
            h = np.maximum(k - np.abs(d - e), 0) / k if k else 0
            d = np.minimum(d, e) - h * h * k / 4
        return d
    return f


def cut(f, g, k=0.01):
    """f with g carved out."""
    a = union(lambda p: -f(p), g, k=k)
    return lambda p: -a(p)


def behind(point, way):
    """Everything on the far side of a flat cut: `cut(f, behind(p, n))` removes what n points at."""
    q, n = np.array(point, float), np.array(way, float) / np.linalg.norm(way)
    return lambda p: ((q - p) * n).sum(axis=-1)


def quarter(point, way_a, way_b):
    """The corner between two flat cuts, for the classic quarter cutaway."""
    a, b = behind(point, way_a), behind(point, way_b)
    return lambda p: np.maximum(a(p), b(p))


def both_sides(f):
    """f as drawn on the left (+Y), and its mirror image."""
    return lambda p: f(np.concatenate([p[..., :1], np.abs(p[..., 1:2]), p[..., 2:]], axis=-1))


def gradient(f, p, e=1e-4):
    g = np.stack([f(p + e * a) - f(p - e * a) for a in np.eye(3)], axis=-1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-12)


def skin(f, lo, hi, cell=0.03):
    """The surface of f inside the box lo..hi, as a closed quad mesh that keeps sharp cut edges."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    axes = [np.linspace(lo[k], hi[k], n[k]) for k in range(3)]
    size = np.array([a[1] - a[0] for a in axes])
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
    d = f(grid)
    d = np.where(d == 0, 1e-9, d)
    out = [f"{end}[{k}]" for k, a in enumerate((d, d.swapaxes(0, 1), d.swapaxes(0, 2))) for end, e in (("lo", a[0]), ("hi", a[-1])) if e.min() < 0]
    if out:
        raise ValueError(f"skin: the shape sticks out of the box lo..hi, at {', '.join(out)} (0 is x, 1 is y, 2 is z): make lo smaller or hi larger there")
    if d.min() > 0:
        raise ValueError("skin: nothing inside the box, or cell is too coarse")
    # Each grid edge that crosses the surface gives a point and a normal to the four cells around it.
    # A cell's vertex is the point that fits all its planes best: dual contouring.
    shape = tuple(n + 1)  # cells, with a spare layer so an index never goes negative
    fit, rhs = np.zeros(shape + (3, 3)), np.zeros(shape + (3,))
    mid, count, quads = np.zeros(shape + (3,)), np.zeros(shape), []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        cut_ends = [slice(None)] * 3
        cut_ends[a] = slice(0, -1)
        first = d[tuple(cut_ends)]
        cut_ends[a] = slice(1, None)
        g = np.argwhere((first < 0) != (d[tuple(cut_ends)] < 0))
        if not len(g):
            continue
        p0 = grid[tuple(g.T)]
        near, far, inside = np.zeros(len(g)), np.ones(len(g)), d[tuple(g.T)] < 0
        for _ in range(14):
            t = (near + far) / 2
            same = (f(p0 + (t * size[a])[:, None] * np.eye(3)[a]) < 0) == inside
            near, far = np.where(same, t, near), np.where(same, far, t)
        p = p0 + (t * size[a])[:, None] * np.eye(3)[a]
        normal = gradient(f, p, 1e-4)
        ring = []
        for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            q = g + 1
            q[:, b] += db
            q[:, c] += dc
            ring.append(q)
            at = tuple(q.T)
            np.add.at(fit, at, normal[:, :, None] * normal[:, None, :])
            np.add.at(rhs, at, normal * (normal * p).sum(axis=1)[:, None])
            np.add.at(mid, at, p)
            np.add.at(count, at, 1)
        quads.append((ring, inside))
    cells = np.argwhere(count > 0)
    at = tuple(cells.T)
    centre = mid[at] / count[at][:, None]
    left = fit[at] + 0.02 * np.eye(3)
    move = np.linalg.solve(left, (rhs[at] - np.einsum("nij,nj->ni", fit[at], centre))[:, :, None])[:, :, 0]
    corner = lo + (cells - 1) * size
    v = np.clip(centre + move, corner, corner + size)
    off = np.nonzero(np.abs(f(v)) > 0.01 * size.min())[0]  # the edge runs just outside their cell: let these few reach it
    new = np.clip((centre + move)[off], corner[off] - size / 2, corner[off] + 1.5 * size)
    better = np.abs(f(new)) < np.abs(f(v[off]))
    v[off[better]] = new[better]
    index = np.full(shape, -1)
    index[at] = np.arange(len(cells))
    faces = []
    for ring, inside in quads:
        q = np.stack([index[tuple(r.T)] for r in ring], axis=1)
        faces += np.where(inside[:, None], q, q[:, ::-1]).tolist()
    return mesh(v, faces)


def tube(points, radius, seg=16, head=0.0):
    """A closed rod along (x, y, z) points. radius: one number, or one for each point. head: length of an arrow head at the end, 0 for none."""
    p = np.array(points, float)
    r = np.array(np.broadcast_to(np.asarray(radius, float), (len(p),)))
    if head:
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        neck = run[-1] - head
        if neck <= 0:
            raise ValueError("tube: the arrow head is longer than the arrow")
        at = np.array([np.interp(neck, run, p[:, k]) for k in range(3)])
        keep = run < neck - 1e-6
        p = np.vstack([p[keep], at, at + (p[-1] - at) * 1e-3, p[-1]])
        r = np.concatenate([np.full(keep.sum() + 1, float(radius)), [radius * 2.6, 0]])
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.cross(way[0], (0, 0, 1) if abs(way[0][2]) < 0.9 else (1, 0, 0))
    v, a = [p[0]], np.arange(seg) * TAU / seg
    rows = len(p) - (1 if head else 0)
    for i in range(rows):
        side = side - way[i] * (side * way[i]).sum()  # carry the frame along, so the rod never twists
        side /= np.linalg.norm(side)
        other = np.cross(way[i], side)
        v += [p[i] + r[i] * (np.cos(t) * side + np.sin(t) * other) for t in a]
    v.append(p[-1])
    f = []
    for i in range(seg):
        j = (i + 1) % seg
        f += [(0, 1 + j, 1 + i), (len(v) - 1, 1 + (rows - 1) * seg + i, 1 + (rows - 1) * seg + j)]
        f += [(1 + k * seg + i, 1 + k * seg + j, 1 + (k + 1) * seg + j, 1 + (k + 1) * seg + i) for k in range(rows - 1)]
    return mesh(v, f)


# --- direct meshes ---
def lathe(profile, seg=48, axis="Z"):
    """A closed solid of revolution. profile: (radius, height) from bottom to top, radius 0 at both ends."""
    a = np.arange(seg) * TAU / seg
    v = [(0, 0, profile[0][1])] + [(r * np.cos(t), r * np.sin(t), z) for r, z in profile[1:-1] for t in a]
    v.append((0, 0, profile[-1][1]))
    f, rows = [], len(profile) - 2
    for i in range(seg):
        j = (i + 1) % seg
        f += [(0, 1 + j, 1 + i), (len(v) - 1, 1 + (rows - 1) * seg + i, 1 + (rows - 1) * seg + j)]
        f += [(1 + k * seg + i, 1 + k * seg + j, 1 + k * seg + seg + j, 1 + k * seg + seg + i) for k in range(rows - 1)]
    v = np.array(v, float)
    if axis == "Y":
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)
    if axis == "X":
        v = np.stack([v[:, 2], v[:, 0], v[:, 1]], axis=1)
    return mesh(v, f)


def ball(rx, ry=None, rz=None, seg=40, flat=None):
    """An ellipsoid; `flat` cuts it off at that height below its centre, for a sole that rests."""
    ry, rz = ry or rx, rz or rx
    n = seg // 2
    m = lathe([(np.sin(k * TAU / 2 / n) if 0 < k < n else 0, -np.cos(k * TAU / 2 / n)) for k in range(n + 1)], seg)
    v = m.v * (rx, ry, rz)
    if flat:
        v[:, 2] = np.maximum(v[:, 2], -flat)
    return mesh(v, m.f)


def limb(length, r0, r1, seg=28):
    """A rounded limb hanging from its own pivot at the origin down to z = -length."""
    up = [(r0 * np.cos(t), r0 * np.sin(t)) for t in np.linspace(0, TAU / 4, 9)]
    down = [(r1 * np.sin(t), -length - r1 * np.cos(t)) for t in np.linspace(0, TAU / 4, 9)]
    return lathe([(0, down[0][1])] + down[1:] + up[:-1] + [(0, r0)], seg)


def capsule_mesh(length, r0, r1, seg=20):
    """A rounded limb standing up from its own pivot at the origin to z = length."""
    m = limb(length, r0, r1, seg)
    return mesh(m.v * (1, -1, -1), m.f)


def block(size, soft=0.04, seg=4):
    """A box with rounded edges, centred on the origin."""
    h = np.array(size, float) / 2
    soft = min(soft, h.min() * 0.999)
    ticks = [np.concatenate([-h[k] + soft - soft * np.tan(np.linspace(TAU / 8, 0, seg + 1)),
                             h[k] - soft + soft * np.tan(np.linspace(0, TAU / 8, seg + 1))]) for k in range(3)]
    v, f = [], []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for side in (-1, 1):
            base, nb, nc = len(v), len(ticks[b]), len(ticks[c])
            for s in ticks[b]:
                for t in ticks[c]:
                    p = np.zeros(3)
                    p[a], p[b], p[c] = side * h[a], s, t
                    core = np.clip(p, -(h - soft), h - soft)
                    v.append(core + (p - core) * soft / np.linalg.norm(p - core))
            for i in range(nb - 1):
                for j in range(nc - 1):
                    q = [base + i * nc + j, base + (i + 1) * nc + j, base + (i + 1) * nc + j + 1, base + i * nc + j + 1]
                    f.append(q if side > 0 else q[::-1])
    keys, first, back = np.unique(np.round(v, 7), axis=0, return_index=True, return_inverse=True)
    back = back.reshape(-1)
    faces = [[back[i] for i in q] for q in f]
    return mesh(np.array(v)[first], [q for q in faces if len(set(q)) == 4])


def prism(outline, half, axis="Y"):
    """A flat plate cut to any outline of (a, z) points that does not cross itself."""
    n, p = len(outline), np.array(outline, float)
    q = np.roll(p, -1, axis=0)
    side = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
    if side.sum() < 0:  # given clockwise
        p = p[::-1]
        q = np.roll(p, -1, axis=0)
        side = p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]
    v = [(x, -half, z) for x, z in p] + [(x, half, z) for x, z in p]
    f = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    if side.min() > 1e-9 * np.ptp(p, axis=0).max() ** 2:  # seen whole from (0, 0): a fan from there
        v += [(0, -half, 0), (0, half, 0)]
        flat = [(2 * n, i, (i + 1) % n) for i in range(n)]
        f += flat + [(2 * n + 1, n + c, n + b) for _, b, c in flat]
    else:
        flat = _ears(p)
        f += flat + [(n + a, n + c, n + b) for a, b, c in flat]
    v = np.array(v, float)
    if axis == "X":
        v = np.stack([-v[:, 1], v[:, 0], v[:, 2]], axis=1)
    if axis == "Z":
        v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    return mesh(v, f)


def _ears(p):
    """The triangles of a flat outline, counter-clockwise, with no other points than its own: corners cut off one by one."""
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])  # noqa: E731
    left, out = list(range(len(p))), []
    while len(left) > 3:
        best = None
        for k in range(len(left)):
            a, b, c = left[k - 1], left[k], left[(k + 1) % len(left)]
            area = cross(p[a], p[b], p[c])
            if area > 0 and not any(cross(p[a], p[b], p[o]) >= 0 and cross(p[b], p[c], p[o]) >= 0 and cross(p[c], p[a], p[o]) >= 0 for o in left if o not in (a, b, c)):
                fat = area / max(np.hypot(*(p[i] - p[j])) for i, j in ((a, b), (b, c), (c, a))) ** 2
                if best is None or fat > best[0]:  # no needles while there is a better corner
                    best = fat, k, (a, b, c)
        if best is None:
            raise ValueError("prism: the outline crosses itself or goes back over the same line: list its corners once, in order round the edge")
        out.append(best[2])
        del left[best[1]]
    if cross(*(p[k] for k in left)) <= 0:
        raise ValueError("prism: the outline crosses itself or goes back over the same line: list its corners once, in order round the edge")
    return [*out, tuple(left)]


def strip(rows, half, axis="Y"):
    """An extruded height profile: rows of (a, low, high) along the strip. For a key, a saw, terrain, a road."""
    n, v = len(rows), []
    for side in (-half, half):
        v += [(a, side, lo) for a, lo, hi in rows] + [(a, side, hi) for a, lo, hi in rows]
    f = [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
    for i in range(n - 1):
        f += [(i, i + 1, n + i + 1, n + i), (2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1),
              (n + i, n + i + 1, 3 * n + i + 1, 3 * n + i), (i, 2 * n + i, 2 * n + i + 1, i + 1)]
    v = np.array(v, float)
    if axis == "X":
        v = np.stack([-v[:, 1], v[:, 0], v[:, 2]], axis=1)
    return mesh(v, f)


def join(*parts):
    """Several (mesh, offset, slot) as one object. Overlaps stay: use union and skin for one clean surface."""
    v, f, m, base = [], [], [], 0
    for part, offset, slot in parts:
        v.append(part.v + np.array(offset, float))
        f += [tuple(i + base for i in q) for q in part.f]
        m += [slot] * len(part.f)
        base += len(part.v)
    return mesh(np.concatenate(v), f, m)


# --- patches drawn on a body: eyes, mouth, belly, windows ---
def oval(cu, cv, ru, rv, bend=0.0, top=None):
    """A patch shape. bend curves it up at the sides; top is its own height above cv (a half-moon mouth)."""
    def shape(a, t):
        u, s = ru * t * np.cos(a), np.sin(a)
        return cu + u, cv + t * s * np.where(s > 0, rv if top is None else top, rv) + bend * u * u
    return shape


def dot(cu, cv):
    """A patch shrunk to nothing, for a face part that is hidden until a key opens it."""
    return oval(cu, cv, 5e-4, 5e-4)


def patch(f, centre, out, shapes, lift=0.01, clear=None, rings=8, seg=40):
    """Lay a patch on the surface of f, seen from direction `out`. Returns (mesh, {key: vertices}).

    shapes: {"": shape at rest, "key": shape at key = 1}. Shape keys move points in straight lines, so a
    patch dips under a curved surface half way; the lift grows until every half-way pose stays at least
    `clear` metres above it. Give a patch that slides over others a `clear` above their lift.
    """
    out = np.array(out, float) / np.linalg.norm(out)
    side = np.cross((0, 0, 1), out)
    side /= np.linalg.norm(side)
    up = np.cross(out, side)
    a = np.concatenate([[0]] + [np.arange(seg) * TAU / seg] * rings)
    t = np.concatenate([[0]] + [np.full(seg, k / rings) for k in range(1, rings + 1)])
    faces = [(0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)]
    faces += [(1 + k * seg + i, 1 + (k + 1) * seg + i, 1 + (k + 1) * seg + (i + 1) % seg, 1 + k * seg + (i + 1) % seg)
              for k in range(rings - 1) for i in range(seg)]
    clear = lift * 0.5 if clear is None else clear
    base, seated = {}, {}
    for key, shape in shapes.items():
        u, v = shape(a, t)
        p = np.array(centre, float) + u[:, None] * side + v[:, None] * up + 3 * out
        for _ in range(200):
            p = p - np.clip(f(p), None, 0.2)[:, None] * 0.8 * out
        if np.abs(f(p)).max() > 1e-3:
            raise ValueError(f"patch: shape {key or 'at rest'!r} runs off the edge of the body")
        base[key], seated[key] = p, gradient(f, p)
    for _ in range(60):
        v = {k: base[k] + seated[k] * lift for k in base}
        low = min(f(v[""] + s * (v[k] - v[""])).min() for k in v for s in (0, 0.25, 0.5, 0.75, 1))
        if low >= clear:
            return mesh(v[""], faces), {k: x for k, x in v.items() if k}
        lift *= 1.12
    raise ValueError("patch: cannot clear the surface; make the patch smaller or split the move")


# --- detail: uneven surfaces, and a second colour painted on ---
def volume(v, f):
    """How much a closed mesh holds; below 0 when it is inside out."""
    t = np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    return float(np.einsum("ij,ij->i", v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() / 6)


def _facing(v, f):
    """(the corners of each triangle, its normal, as long as twice its area)"""
    t = np.array([(q[0], q[i], q[i + 1]) for q in f for i in range(1, len(q) - 1)])
    return t, np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])


def swell(m, by):
    """The mesh with its surface moved outwards by a distance; below 0: inwards. by: a number, or a function of points (N, 3), such as lambda p: -0.05 - 0.05 * S.noise(0.3)(p)."""
    far = np.broadcast_to(np.asarray(by(m.v) if callable(by) else by, float), (len(m.v),))[:, None]
    t, n = _facing(m.v, m.f)
    out, size = np.zeros_like(m.v), np.zeros(len(m.v))
    for k in range(3):
        np.add.at(out, t[:, k], n)
        np.add.at(size, t[:, k], np.linalg.norm(n, axis=1))
    sharp = np.maximum(np.linalg.norm(out, axis=1) / np.maximum(size, 1e-12), 0.5)[:, None]  # a point on an edge goes further, so that the faces beside it go as far as asked
    unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1), 1e-12)[:, None]  # noqa: E731
    out = way = unit(out)
    plain = Mesh(m.v + out / sharp * far, m.f, m.m)
    if folded(m.v, plain.v, m.f) <= 0.005:
        return plain
    # many points on a flat face: those beside a sharp edge have to lean over to it, or the next face moves in past them
    ends = np.unique(np.sort([e for q in m.f for e in zip(q, q[1:] + q[:1])], axis=1), axis=0)
    long, most = np.median(np.linalg.norm(m.v[ends[:, 0]] - m.v[ends[:, 1]], axis=1)), np.abs(far).max()
    count = np.maximum(np.bincount(ends.ravel(), minlength=len(m.v)), 1)[:, None]

    def even(a, much=0.5):
        mid = np.zeros_like(a)
        np.add.at(mid, ends[:, 0], a[ends[:, 1]])
        np.add.at(mid, ends[:, 1], a[ends[:, 0]])
        return a + much * (mid / count - a)
    for _ in range(min(600, int((3 * most / long) ** 2))):
        way = even(way)
    way = unit(way)
    shift = way / np.maximum((way * out).sum(axis=1), 0.5)[:, None] * far  # as far as asked, measured straight out of the surface
    for _ in range(8):  # edges wear round, and what is left of a sharp corner lies flat
        shift = np.where(far == 0, 0, even(m.v + shift) - m.v)
    moved = Mesh(m.v + shift, m.f, m.m)
    return plain if strays(m.v, moved.v, far) else moved


def strays(was, new, far):
    """Does a point end further away than such a move allows? In a corner it is up to twice as far."""
    return bool(np.linalg.norm(new - was, axis=1).max() > 2.5 * np.abs(far).max() + 1e-9)


def rounded(p, centre, radius):
    """For X.reshape: a stone in a river. What lies further than radius from the centre comes in to it, so the corners go first."""
    c = np.array(centre, float)
    return c + (p - c) * np.minimum(1, radius / np.maximum(np.linalg.norm(p - c, axis=1), 1e-12))[:, None]


def folded(v, new, f):
    """The share of the surface that is turned over in the new shape."""
    (_, a), (_, b) = _facing(v, f), _facing(new, f)
    return float(np.linalg.norm(a, axis=1)[(a * b).sum(axis=1) < 0].sum() / np.linalg.norm(a, axis=1).sum())


def noise(size, seed=1):
    """A smooth random field, about -1..1, whose bumps are `size` metres wide."""
    table = np.random.default_rng(seed).uniform(-1, 1, (24, 24, 24))

    def f(p):
        q = np.asarray(p, float) / size
        i = np.floor(q).astype(int)
        t = q - i
        t = t * t * (3 - 2 * t)
        out = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = np.abs(1 - a - t[..., 0]) * np.abs(1 - b - t[..., 1]) * np.abs(1 - c - t[..., 2])
                    out = out + w * table[(i[..., 0] + a) % 24, (i[..., 1] + b) % 24, (i[..., 2] + c) % 24]
        return out
    return f


def rough(f, size, depth, seed=1):
    """f with an uneven surface: bumps `size` wide and up to `depth` high. For rock, soil, bark, bread, a mountain."""
    n, m = noise(size, seed), noise(size * 0.45, seed + 1)
    return lambda p: f(p) - depth * (0.7 * n(p) + 0.3 * m(p))


def patches(size, seed=1, share=0.0):
    """A pattern for `painted`: irregular blots, as on a cow. share: more than 0 for more of them, less for fewer."""
    n = noise(size, seed)
    return lambda p: (-n(p) - share) * size * 0.5


def tiles(size, gap, seed=1):
    """A pattern for `painted`: uneven tiles with lines `gap` wide between them, as on a giraffe or dry mud."""
    jitter = np.random.default_rng(seed).uniform(0.1, 0.9, (16, 16, 16, 3))

    def f(p):
        q = np.asarray(p, float) / size
        i, near = np.floor(q).astype(int), []
        for step in np.ndindex(3, 3, 3):
            j = i + np.array(step) - 1
            near.append(np.linalg.norm(q - j - jitter[j[..., 0] % 16, j[..., 1] % 16, j[..., 2] % 16], axis=-1))
        near = np.sort(np.stack(near), axis=0)
        return (gap - (near[1] - near[0]) * size) / 2
    return f


def stripes(wide, axis="X", wobble=0.3, seed=1):
    """A pattern for `painted`: bands across an axis, each `wide` metres. wobble 0 for straight ones."""
    k, n = "XYZ".index(axis), noise(wide * 3, seed)
    return lambda p: np.sin((np.asarray(p, float)[..., k] / wide + wobble * 2 * n(p)) * TAU / 2) * wide / 3.2


def painted(f, pattern, lo, hi, cell=0.03):
    """`skin` in two colours: the second where the pattern is below 0. Give st.part two colours: ["#base", "#pattern"]."""
    return recolour(skin(f, lo, hi, cell), pattern)


def recolour(m, pattern):
    """Any mesh in two colours, as `painted` does it."""
    d, v, new = pattern(m.v), m.v.tolist(), {}

    def border(a, b):  # the one point on this edge where the colour changes; both faces beside it share it
        key = (min(a, b), max(a, b))
        if key not in new:
            a, b = key
            t = min(0.85, max(0.15, d[a] / (d[a] - d[b])))
            new[key] = len(v)
            v.append((m.v[a] + t * (m.v[b] - m.v[a])).tolist())
        return new[key]
    faces, slots = [], []
    for q in m.f:
        inside = [d[i] < 0 for i in q]
        turns = [k for k in range(len(q)) if inside[k] != inside[k - 1]]
        if not turns:
            faces.append(q)
            slots.append(int(inside[0]))
            continue
        ring = []  # the corners in order, with the border points between them
        for k in range(len(q)):
            if inside[k] != inside[k - 1]:
                ring.append((border(q[k - 1], q[k]), None))
            ring.append((q[k], inside[k]))
        cuts = [k for k, (_, side) in enumerate(ring) if side is None]
        if len(cuts) == 4:  # both colours meet crosswise: the first colour goes through the middle
            for a, b in zip(cuts, cuts[1:] + [cuts[0] + len(ring)]):
                part = [ring[k % len(ring)] for k in range(a, b + 1)]
                if part[1][1]:
                    faces.append([i for i, _ in part])
                    slots.append(1)
            faces.append([i for i, side in ring if not side])
            slots.append(0)
            continue
        for a, b in ((cuts[0], cuts[1]), (cuts[1], cuts[0] + len(ring))):
            part = [ring[k % len(ring)] for k in range(a, b + 1)]
            faces.append([i for i, _ in part])
            slots.append(int(part[1][1]))
    return mesh(v, faces, slots)


def bend(points, radius):
    """The same path with its corners rounded off: for a wire or a pipe that turns. radius: of the bends, less where a stretch is short."""
    p = np.array(points, float)
    p = p[np.append(True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-9)]  # a point given twice is one corner
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = a - b, c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        half = np.arccos(np.clip(u @ w, -1, 1)) / 2
        if half > 0.49 * TAU / 2:  # straight on
            out.append(b)
            continue
        cut = min(radius / np.tan(half), 0.45 * lu, 0.45 * lw)
        middle = b + (u + w) / np.linalg.norm(u + w) * cut / np.cos(half)
        s, e = b + u * cut - middle, b + w * cut - middle
        far, turn = np.linalg.norm(s), TAU / 2 - 2 * half
        out += [middle + (s * np.sin((1 - t) * turn) + e * np.sin(t * turn)) / np.sin(turn) for t in np.linspace(0, 1, max(4, int(turn / 0.15)))] if far > 1e-9 and np.sin(turn) > 1e-3 else [b]
    return np.array([*out, *p[1:][-1:]])


def curve(points, count=16):
    """A smooth line through these points, for `tube`: a tail, a cable, a handle, a horn."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(p) - 3 - 1e-9, count):
        i, u = int(t), t % 1
        a, b, c, e = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3))
    return np.array(out)

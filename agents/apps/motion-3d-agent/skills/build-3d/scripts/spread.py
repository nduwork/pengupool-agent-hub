"""How far a new colour or material has spread over a part, for X.turn_into: one pattern, in numbers for the checks and in nodes for
the renderer. So the share that scene.py asks for is the share of its surface that the picture shows."""
import numpy as np

from shapes import TAU

SIDES = {"left": (-1, 0, 0), "right": (1, 0, 0), "front": (0, -1, 0), "back": (0, 1, 0), "bottom": (0, 0, -1), "top": (0, 0, 1)}
SOFT, RAGGED = 0.03, 0.06  # how wide the border is, and how far fine noise moves it, both against half the size of the part


def waves(seed):
    """Twelve waves, large to small, that add up to spots without any order: [(direction and pace, shift, height)]."""
    r = np.random.default_rng(seed)
    ways = r.normal(size=(12, 3))
    pace = np.repeat([4.0, 8.0, 16.0], 4)
    return list(zip(ways / np.linalg.norm(ways, axis=1)[:, None] * pace[:, None], r.uniform(0, TAU, 12), np.repeat([0.5, 0.28, 0.14], 4)))


def frame(mesh):
    """The middle of a part and half its largest size."""
    lo, hi = mesh.v.min(axis=0), mesh.v.max(axis=0)
    return (lo + hi) / 2, float((hi - lo).max()) / 2


def slope(start):
    """(how much the side counts, how much the spots count)"""
    return (np.zeros(3), 1.0) if start == "spots" else (-np.array(SIDES[start], float), 0.22)


def field(mesh, points, turn):
    """A number for each point: the lower, the sooner the new look gets there."""
    middle, half = frame(mesh)
    q = (points - middle) / half
    side, spots = slope(turn["start"])
    return q @ side + spots * sum(h * np.sin(q @ k + s) for k, s, h in waves(turn["seed"]))


def spots(mesh, count, seed):
    """Points spread evenly over the surface: (their triangles as corner numbers (n, 3), their weights (n, 3), the area each stands for)."""
    t = np.array([(q[0], q[i], q[i + 1]) for q in mesh.f for i in range(1, len(q) - 1)])
    size = area(mesh.v, t)
    r = np.random.default_rng(seed)
    pick = np.minimum(np.searchsorted(np.cumsum(size), (np.arange(count) + r.uniform(size=count)) / count * size.sum()), len(t) - 1)
    u, v = r.uniform(size=(2, count))
    u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
    return t[pick], np.stack([1 - u - v, u, v], axis=1), size[pick]


def area(v, t):
    return np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2


def sample(st, name, turn, frames, count, seed):
    """The field at points of the part, and how much surface each point stands for in each of these frames."""
    mesh = st.nodes[name].mesh
    t, w, was = spots(mesh, count, seed)
    value = field(mesh, np.einsum("nk,nkj->nj", w, mesh.v[t]), turn)
    now = np.array([area(st.verts(name, i), t) / np.maximum(was, 1e-12) for i in frames])  # a part that swells on one side has more surface there
    return value, now


def levels(st, name, turn):
    """One number per frame: the new look is wherever the field is below it."""
    value, now = sample(st, name, turn, range(len(st.frames)), 8000, 1)
    order = np.argsort(value)
    value = np.concatenate([[value.min() - 0.3], value[order], [value.max() + 0.3]])
    out = []
    for w, share in zip(now[:, order], turn["share"]):
        up = np.cumsum(w) - w / 2
        out.append(np.interp(share, np.concatenate([[0], up / w.sum(), [1]]), value))
    return np.array(out)


def covered(st, name, turn, frames):
    """The share of the surface with the new look in these frames, measured at other points than levels() takes."""
    value, now = sample(st, name, turn, frames, 5000, 2)
    return [float(w[value < x].sum() / w.sum()) for w, x in zip(now, levels(st, name, turn)[list(frames)])]


def nodes(t, mesh, turn, k):
    """The same in the renderer: a socket that is 1 where the new look is. The part brings its points as "rest" and the level as "turn<k>"."""
    from matter import _math, _node, _noise
    middle, half = frame(mesh)
    own = _node(t, "Attribute", attribute_name="rest").outputs["Vector"]
    q = _node(t, "VectorMath", {0: own, 1: middle.tolist()}, operation="SUBTRACT").outputs[0]
    q = _node(t, "VectorMath", {0: q, "Scale": 1 / half}, operation="SCALE").outputs[0]
    dot = lambda way: _node(t, "VectorMath", {0: q, 1: way.tolist()}, operation="DOT_PRODUCT").outputs["Value"]  # noqa: E731
    side, spots = slope(turn["start"])
    total = _math(t, "MULTIPLY_ADD", _noise(t, q, 14.0, 4.0).outputs[0], RAGGED, -RAGGED / 2)
    if side.any():
        total = _math(t, "ADD", total, dot(side))
    for way, shift, height in waves(turn["seed"]):
        total = _math(t, "MULTIPLY_ADD", _math(t, "SINE", _math(t, "ADD", dot(way), shift)), height * spots, total)
    level = _node(t, "Attribute", attribute_type="OBJECT", attribute_name=f"turn{k}").outputs["Fac"]
    on = _math(t, "MULTIPLY_ADD", _math(t, "SUBTRACT", level, total), 1 / SOFT, 0.5)
    return _math(t, "MINIMUM", _math(t, "MAXIMUM", on, 0.0), 1.0)

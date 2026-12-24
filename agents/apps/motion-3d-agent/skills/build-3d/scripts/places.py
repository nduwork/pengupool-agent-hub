"""Places to stand a subject in, and plain props. Every call adds named parts to a Stage."""
import numpy as np

import shapes as S
from characters import paint as _paint
from motion import TAU


# --- props: each stands on z = 0 at `at`; the first returned name is its root ---
def cloud(st, name, at, size=1.0, paint=None):
    f = S.union(*[S.ellipsoid(c, (r, r, r * 0.8)) for c, r in (
        ((-0.42, 0, -0.06), 0.26), ((0, 0, 0.06), 0.36), ((0.40, 0, -0.04), 0.28), ((0.1, -0.22, -0.08), 0.24))], k=0.12)
    m = S.skin(f, (-0.9, -0.7, -0.5), (0.9, 0.6, 0.7), 0.05)
    return st.add(name, S.mesh(m.v * size, m.f), paint or _paint(st, "Cloud", "#FFFFFF", rough=0.9, glow=0.2), at=at, line=0, role="backdrop")


def tree(st, name, at, size=1.0, kind="round"):
    st.add(name, at=at)
    st.add(name + ".trunk", S.lathe([(0, 0), (0.12 * size, 0), (0.07 * size, 0.3 * size), (0.06 * size, 0.9 * size), (0, 0.9 * size)], 20),
           _paint(st, "Bark", "#8A5A3C", rough=0.9), name, role="set")
    green = _paint(st, "Leaves", "#5FB071", rough=0.85)
    if kind == "round":
        f = S.union(*[S.ellipsoid(np.array(c) * size, (r * size,) * 3) for c, r in (
            ((0, 0, 1.25), 0.45), ((0.28, 0.05, 1.05), 0.32), ((-0.28, -0.05, 1.08), 0.34), ((0.02, -0.2, 1.0), 0.3))], k=0.1 * size)
        crown = S.skin(f, np.array((-0.9, -0.8, 0.4)) * size, np.array((0.9, 0.8, 1.95)) * size, 0.055 * size)
        st.add(name + ".crown", crown, green, name, role="set")
    else:
        for i, (z, r) in enumerate(((0.45, 0.5), (0.85, 0.4), (1.2, 0.29))):
            st.add(f"{name}.crown{i}", S.lathe([(0, 0), (r * size, 0.03 * size), (r * 0.92 * size, 0.09 * size), (0.02, 0.55 * size), (0, 0.56 * size)], 32),
                   green, name, (0, 0, z * size), role="set")
    return name


def bush(st, name, at, size=0.4):
    f = S.union(S.ellipsoid((0, 0, 0.6 * size), (size, size * 0.8, size * 0.8)), S.ellipsoid((size * 0.9, 0, 0.4 * size), (size * 0.6, size * 0.6, size * 0.55)), k=0.1 * size)
    f = S.cut(f, S.behind((0, 0, 0), (0, 0, -1)), k=0)
    return st.add(name, S.skin(f, (-1.3 * size, -size, -0.2 * size), (1.8 * size, size, 1.7 * size), 0.06 * size),
                  _paint(st, "Bush", "#4FA362", rough=0.85), at=at, role="set")


def rock(st, name, at, size=0.3, seed=1):
    rng = np.random.default_rng(seed)
    f = S.ellipsoid((0, 0, 0.35 * size), (size, size * 0.8, size * 0.7))
    for way in rng.normal(size=(7, 3)):
        way /= np.linalg.norm(way)
        f = S.cut(f, S.behind(way * size * 0.62 + (0, 0, 0.35 * size), way), k=0.05 * size)
    f = S.cut(f, S.behind((0, 0, 0), (0, 0, -1)), k=0)
    return st.add(name, S.skin(f, (-1.3 * size, -1.1 * size, -0.2 * size), (1.3 * size, 1.1 * size, 1.3 * size), 0.07 * size),
                  _paint(st, "Rock", "#9A9AA8", rough=0.9), at=at, role="set")


def table(st, name, at, size=(1.2, 0.6, 0.7), paint=None):
    """Its top is `name`.top; stand things on it with support {"on": "<name>.top"}."""
    paint = paint or _paint(st, "Wood", "#B9793F", rough=0.6)
    x, y, z = size
    st.add(name, at=at)
    st.add(name + ".top", S.block((x, y, 0.06), 0.02), paint, name, (0, 0, z - 0.03))
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        st.add(f"{name}.leg{i}", S.lathe([(0, 0), (0.028, 0), (0.04, z - 0.05), (0, z - 0.05)], 20), paint, name, (a * (x / 2 - 0.09), b * (y / 2 - 0.09), 0))
    return name


def stand(st, name, at, height=0.5, radius=0.35, paint=None):
    """A round pedestal for the thing being explained; its top is flat at `height`."""
    r, h = radius, height
    return st.add(name, S.lathe([(0, 0), (r, 0), (r + 0.02, 0.03), (r, 0.07), (r * 0.72, 0.1), (r * 0.68, h - 0.09), (r * 0.9, h - 0.05),
                                 (r * 0.92, h - 0.015), (r * 0.9, h), (0, h)]), paint or _paint(st, "Wood", "#B9793F", rough=0.6), at=at)


# --- places ---
def outdoors(st, grass="#A9D88F", sky="#8CCDEA", hills=True, clouds=2, seed=2):
    """A field, hills and drifting clouds. Keep the subject within 2 m of the origin."""
    _paint(st, "Grass", grass, rough=0.95)
    _paint(st, "SkyWall", sky)
    st.ground("Grass", "SkyWall")
    if hills:  # each runs out of the picture on both sides: the end of a hill beside a subject looks like a stray part of it
        for i, (x, y, z, sx, sy, sz, c) in enumerate(((-3.6, 5.0, -0.1, 11, 1.6, 1.15, "#8CCB85"), (4.4, 6.4, 0.1, 12, 1.4, 1.75, "#A9DAB4"))):
            st.add(f"Hill.{i}", S.ball(sx, sy, sz), _paint(st, "Hill" + c[1:], c, rough=0.95), at=(x, y, z), role="backdrop")
    rng = np.random.default_rng(seed)
    for i in range(clouds):
        x = -3.4 + 6.8 * (i + 0.5) / clouds + rng.uniform(-0.4, 0.4)
        cloud(st, f"Cloud.{i}", (x, 7.0, 3.3 + rng.uniform(0, 0.5)), rng.uniform(0.9, 1.3))
        st.move(f"Cloud.{i}", x=x + 0.03 * (st.frames - st.first) / st.fps)


def indoors(st, wall="#F3D9B8", floor="#C98F5B", rug="#5BA8A0", width=7.0, depth=3.2, height=3.6, window=True):
    """A room open towards the camera and the light: floor, back wall, right wall, rug, window."""
    f = _paint(st, "RoomFloor", floor, rough=0.7)
    w = _paint(st, "RoomWall", wall, rough=0.95)
    trim = _paint(st, "Trim", "#FFF8EC", rough=0.6)
    x = width / 2
    st.add("Room.floor", S.block((width + 14, depth + 12, 0.2), 0.02), f, at=(-7, (depth - 12) / 2, -0.1), line=0, role="set")
    st.add("Room.back", S.block((width + 14, 0.2, height), 0.02), w, at=(-7, depth + 0.1, height / 2 - 0.05), line=0, role="set")
    st.add("Room.right", S.block((0.2, depth + 12, height), 0.02), w, at=(x + 0.1, (depth - 12) / 2, height / 2 - 0.05), line=0, role="set")
    st.add("Room.skirting", S.block((width + 14, 0.05, 0.16), 0.015), trim, at=(-7, depth - 0.02, 0.08), line=0, role="set")
    if rug:
        st.add("Room.rug", S.lathe([(0, 0), (1.55, 0), (1.57, 0.008), (1.55, 0.016), (0, 0.016)], 64), _paint(st, "Rug", rug, rough=1.0), at=(0, 0.1, 0), line=0, role="set")
    if window:
        st.add("Room.window", S.block((1.5, 0.06, 1.2), 0.02), _paint(st, "Pane", "#BFE6F5", glow=0.7), at=(-1.9, depth - 0.02, 2.0), line=0, shadow=False, role="set")
        for i, (dx, dz, sx, sz) in enumerate(((0, 0.63, 1.66, 0.09), (0, -0.63, 1.66, 0.09), (0.79, 0, 0.09, 1.3), (-0.79, 0, 0.09, 1.3), (0, 0, 0.06, 1.2), (0, 0, 1.5, 0.06))):
            st.add(f"Room.frame{i}", S.block((sx, 0.09 + 0.004 * i, sz), 0.015), trim, at=(-1.9 + dx, depth - 0.05, 2.0 + dz), line=0, shadow=False, role="set")


def space(st, stars=1500, seed=4):
    """Black all round, with stars. No floor: declare `space` as the support of everything in it."""
    night = _paint(st, "Night", "#0B1030", flat=True)
    b = S.ball(60, seg=32)
    st.add("Sky", S.mesh(b.v, [q[::-1] for q in b.f]), night, line=0, role="backdrop")
    way = np.random.default_rng(seed).normal(size=(stars, 3))
    way /= np.linalg.norm(way, axis=1)[:, None]
    sizes = np.random.default_rng(seed + 1).uniform(0.04, 0.10, stars)
    st.add("Stars", S.join(*[(S.ball(s, seg=6), w * 55, 0) for w, s in zip(way, sizes)]), _paint(st, "Star", "#FFFFFF", flat=True), line=0, role="backdrop")


def underwater(st, sand="#E3D3A0", deep="#1F6FA8", weeds=9, bubbles=3, seed=5):
    """Sand, a deep blue distance, swaying weeds and rising bubbles."""
    from explain import flow
    _paint(st, "Sand", sand, rough=1.0)
    _paint(st, "Deep", deep)
    st.ground("Sand", "Deep")
    rng, f = np.random.default_rng(seed), st.frames
    for i in range(weeds):
        x, y = rng.uniform(-3.2, 3.2), rng.uniform(1.2, 3.2)
        up = st.add(f"Weed.{i}", at=(x, y, 0))
        for j in range(5):  # a chain, each part later than the one below
            up = st.add(f"Weed.{i}.{j}", S.capsule_mesh(0.24, 0.05 - 0.007 * j, 0.043 - 0.007 * j),
                        _paint(st, "Weed", "#3F9A6B", rough=0.8), up, (0, 0, 0.23 if j else 0), role="set")
            st.move(up, ry=0.13 * np.sin(TAU * (f / st.fps / 4.0) - 0.7 * j + x))
    _paint(st, "Bubble", "#DFF6FF", shell=0.25, rough=0.1)
    for i in range(bubbles):
        x, y = rng.uniform(-2.5, 2.5), rng.uniform(0.6, 2.4)
        flow(st, f"Bubbles.{i}", [(x, y, 0.1), (x + 0.12, y, 1.2), (x - 0.08, y, 2.4), (x + 0.05, y, 3.6)], 4, 5.0 + i, 0.05, "Bubble", st.first - 12, st.last + 12)

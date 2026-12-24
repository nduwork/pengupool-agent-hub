"""Ready things with their details on: animals on four legs, a person, a door, a house, a mountain.

Each call is maker(st, name, ...): it adds `name` with all its parts, standing on z = 0, in metres and in proportion.
Use one in THINGS as ("Giraffe", P.animal), or inside BUILD and SCENERY with parent=name, at=(x, y, z), turn=radians.
Animals face +X, the others face the camera. Shapes are simplified: right in proportion and number, not anatomy.
"""
import math
from collections import Counter

import numpy as np

import motion as M
import shapes as S
from characters import SIDES, on

# back height, hip to shoulder, half depth of the body, leg thickness, neck length, neck angle, head length, half height of
# the head, ears, tail, feet, coat, pattern colour, pattern; lengths but the first are shares of the back height
KINDS = {
    "dog": (0.6, 0.72, 0.21, 0.065, 0.34, 48, 0.42, 0.13, "flop", 0.5, "paw", "#C98548", "#8A5530", None),
    "cat": (0.27, 0.95, 0.21, 0.07, 0.26, 40, 0.34, 0.17, "point", 1.0, "paw", "#E39A4B", "#B9692B", lambda h: _bands(0.16 * h, 0.52 * h)),
    "horse": (1.6, 0.78, 0.2, 0.05, 0.5, 48, 0.42, 0.095, "point", 0.5, "hoof", "#A8683C", None, None),
    "zebra": (1.35, 0.78, 0.2, 0.05, 0.45, 48, 0.4, 0.095, "point", 0.4, "hoof", "#F5F3EC", "#2B2B33", lambda h: _bands(0.075 * h, 0.52 * h)),
    "cow": (1.45, 0.92, 0.27, 0.06, 0.3, 22, 0.4, 0.11, "side", 0.6, "hoof", "#F7F4EE", "#3A2E2B", lambda h: S.patches(0.27 * h, 6, -0.04)),
    "giraffe": (3.0, 0.56, 0.17, 0.042, 0.72, 62, 0.24, 0.05, "side", 0.35, "hoof", "#F3DDAA", "#B06A2C", lambda h: S.tiles(0.155 * h, 0.022 * h)),
    "elephant": (3.2, 0.62, 0.29, 0.1, 0.16, 20, 0.24, 0.17, "fan", 0.4, "pad", "#8D95A3", None, None),
}


def _bands(wide, belly):
    """Stripes round the body, and round the legs too: below the belly they lie across the leg, not along it."""
    body, legs = S.stripes(wide), S.stripes(wide * 0.8, "Z", 0.15)
    return lambda p: np.where(p[..., 2] > belly, body(p), legs(p))


def _root(st, name, parent, at, turn):
    if name not in st.nodes:
        st.add(name, parent=parent, at=at, turn=(0, 0, turn))
    return name


def animal(st, name, parent=None, at=(0, 0, 0), turn=0.0, kind=None, coat=None, pattern=None):
    """An animal standing on four legs. kind: one of KINDS; left out, the name says it: ("Giraffe", P.animal)."""
    kind = (kind or name.split(".")[0]).lower()
    if kind not in KINDS:
        raise ValueError(f"animal: there is no kind {kind!r}. Use one of: {', '.join(KINDS)}, with kind=")
    h, *part, ears, tail, foot, base, second, design = KINDS[kind]
    length, r, thick, neck, rise, head, skull = (x * h for x in part)
    rise = math.radians(rise / h)
    base, second = coat or base, pattern or second
    root, mid, x0 = _root(st, name, parent, at, turn), h - r, length / 2
    top = np.array([x0 + 0.45 * r, 0, mid + 0.35 * r])
    crown = top + neck * np.array([math.cos(rise), 0, math.sin(rise)])
    nose = crown + head * 0.62 * np.array([math.cos(0.45), 0, -math.sin(0.45)])

    def trunk(p):  # narrower than deep
        q = p * (1, 1.22, 1)
        return S.union(S.capsule((-x0, 0, mid), (x0, 0, mid), r * 0.94, r), S.ellipsoid((0, 0, mid - 0.12 * r), (length * 0.55, r, r)), k=0.3 * r)(q) / 1.22
    bits = [S.capsule(tuple(top), tuple(crown), min(0.78 * r, 0.3 * neck + 0.4 * r), skull * 0.85)]
    foot_at = []
    for s, _ in SIDES:
        for x, lean in ((x0, 0.0), (-x0, 0.12)):  # the left legs stand a little ahead, so that all four show
            x += s * 1.3 * thick
            y, knee = s * 0.52 * r, 0.47 * (h - 2 * r) + 0.1 * r
            bits.append(S.union(S.capsule((x, y, mid - 0.2 * r), (x + lean * thick * 4, y, knee), thick * 1.55, thick * 0.92),
                                S.capsule((x + lean * thick * 4, y, knee), (x, y, 0.07 * h), thick * 0.92, thick * 0.74), k=0.3 * thick))
            foot_at.append((x, y))
    f = S.union(trunk, *bits, k=0.42 * r)
    skullf = S.union(S.ellipsoid(tuple(crown), (skull * 1.15, skull, skull)), S.capsule(tuple(crown), tuple(nose), skull * 0.75, skull * 0.55), k=0.5 * skull)
    f = S.cut(S.union(f, skullf, k=0.35 * skull), S.behind((0, 0, 0.045 * h), (0, 0, -1)), k=0)
    lo = np.array([-x0 - 1.5 * r, -1.6 * r, -0.03 * h])
    hi = np.array([max(x0 + 1.6 * r, nose[0] + 1.5 * skull), 1.6 * r, max(h + 0.4 * r, crown[2] + 1.8 * skull)])
    cell = max(h / 85, thick / 3.2 if kind != "giraffe" else h / 100)
    if design and second:
        st.part(name + ".body", S.painted(f, design(h), lo, hi, min(cell, h / 95)), [base, second], root, rough=0.8)
    else:
        st.part(name + ".body", S.skin(f, lo, hi, cell), base, root, rough=0.8)
    dark = "#2E2A33"
    for (x, y), end in zip(foot_at, ("FL", "BL", "FR", "BR")):
        if foot == "paw":
            st.part(f"{name}.foot.{end}", S.mesh(*_shift(S.ball(thick * 1.4, thick * 1.0, 0.062 * h, flat=0.05 * h), (thick * 0.45, 0, 0.05 * h))), base, root, (x, y, 0), rough=0.8)
        else:
            wide = thick * (1.0 if foot == "hoof" else 0.93)
            st.part(f"{name}.foot.{end}", S.lathe([(0, 0), (wide, 0), (wide * 1.02, 0.01 * h), (wide * 0.82, 0.075 * h), (0, 0.075 * h)], 24), dark if foot == "hoof" else base, root, (x, y, 0), rough=0.6)
    for s, side in SIDES:
        p, n = on(skullf, (crown[0] + 0.35 * skull, 0, crown[2] + 0.3 * skull), (0.35, s, 0.1))
        e = 0.3 * skull if kind != "elephant" else 0.13 * skull
        st.eye(f"{name}.eye.{side}", root, p - n * e * 0.2, (e * 0.9, e * 0.55, e), st.colour(base, rough=0.8), (0, 0), M.blinks(st.frames, st.fps, every=4.5, seed=len(name)), math.atan2(n[0], -n[1]), 0)
        size, spot, tip = {"flop": ((0.42, 0.2, 0.85), (-0.3, 1.0, 0.0), s * 0.15), "point": ((0.3, 0.16, 0.62), (-0.4, 0.55, 1.15), -s * 0.25),
                           "side": ((0.22, 0.75, 0.32), (-0.5, 1.35, 0.55), s * 0.3), "fan": ((0.95, 0.16, 1.35), (-0.75, 1.25, -0.15), 0)}[ears]
        st.part(f"{name}.ear.{side}", S.ball(*(skull * x for x in size)), second if ears == "flop" else base, root, tuple(crown + skull * np.array([spot[0], s * spot[1], spot[2]])), (tip, 0, s * -0.45 if ears == "fan" else 0), rough=0.8)
        if kind == "giraffe":
            st.part(f"{name}.horn.{side}", S.capsule_mesh(skull * 1.1, skull * 0.16, skull * 0.24), second, root, tuple(crown + skull * np.array([-0.2, s * 0.4, 0.7])), (0, -0.25, 0))
        if kind == "cow":
            st.part(f"{name}.horn.{side}", S.tube(S.curve([(0, 0, 0), (0.1 * skull, s * 0.5 * skull, 0.25 * skull), (0.25 * skull, s * 0.7 * skull, 0.85 * skull)], 10), np.linspace(0.16, 0.03, 10) * skull), "#E9DDC4", root, tuple(crown + skull * np.array([-0.2, s * 0.5, 0.75])))
        if kind == "elephant":
            a = np.array(nose) + (-0.1 * skull, s * 0.5 * skull, -0.1 * skull)
            st.part(f"{name}.tusk.{side}", S.tube(S.curve([a, a + (0.55 * skull, s * 0.1 * skull, -0.7 * skull), a + (1.4 * skull, s * 0.1 * skull, -0.6 * skull)], 12), np.linspace(0.13, 0.03, 12) * skull), "#FBF3DF", root)
    if kind == "elephant":
        t = [(nose[0] - 0.1 * skull, 0, nose[2]), (nose[0] + 0.55 * skull, 0, nose[2] - 0.9 * skull), (nose[0] + 0.6 * skull, 0, nose[2] - 2.2 * skull), (nose[0] + 0.75 * skull, 0, 0.12 * h), (nose[0] + 1.25 * skull, 0, 0.1 * h)]
        size = np.linspace(0.44, 0.17, 5) * skull
        g = S.union(*[S.capsule(a, b, ra, rb) for a, b, ra, rb in zip(t, t[1:], size, size[1:])], k=0.2 * skull)
        st.part(name + ".trunk", S.skin(g, (t[0][0] - skull, -skull, 0), (t[-1][0] + skull, skull, nose[2] + skull), skull / 11), base, root, rough=0.8)
    else:
        st.part(name + ".nose", S.ball(skull * 0.2, skull * 0.28, skull * 0.2), dark, root, tuple(on(skullf, tuple(nose), (1, 0, -0.1))[0] - (0.08 * skull, 0, 0)))
    if ears == "point" and foot == "hoof":  # a mane of tufts along the back of the neck
        way = (crown - top) / neck
        back = np.array([-way[2], 0, way[0]])
        g = S.union(*[S.ellipsoid(tuple(top + way * neck * q + back * (0.36 * r * (1 - q) + 0.75 * skull * q + 0.12 * r)), (0.32 * r, 0.09 * r, 0.32 * r)) for q in np.linspace(0.12, 1.02, 8)], k=0.12 * r)
        st.part(name + ".mane", S.skin(g, tuple(top - (r, 0.5 * r, r)), tuple(crown + (r, 0.5 * r, 1.3 * r)), 0.05 * r), dark, root, rough=0.9)
    a, up = np.array([-x0 - 0.86 * r, 0, mid + 0.3 * r]), kind == "cat"  # kept high
    way = [(0, 0), (-0.25, 0.1), (-0.35, 0.45), (-0.3, 0.9)] if up else [(0, 0), (-0.45, 0.15), (-0.85, 0.5), (-0.95, 0.9)] if foot == "paw" else [(0, 0), (-0.16, -0.05), (-0.24, -0.4), (-0.26, -1.0)]
    st.part(name + ".tail", S.tube(S.curve([a + (tail * h * x, 0, tail * h * z) for x, z in way], 18), np.append(np.linspace(1.15, 0.7, 16), [0.55, 0.25]) * (0.05 if foot == "paw" else 0.022) * h), base, root, rough=0.8)
    if foot != "paw":
        st.part(name + ".tuft", S.ball(0.032 * h, 0.032 * h, (0.17 if kind in ("horse", "zebra") else 0.07) * h), dark, root, tuple(a + (tail * h * way[-1][0], 0, tail * h * way[-1][1])), rough=0.9)
    return name


def _shift(m, by):
    return m.v + np.array(by), m.f, m.m


def person(st, name, parent=None, at=(0, 0, 0), turn=0.0, shirt="#E8483F", trousers="#2C4A7C", skin="#D9A074", hair="#3A2A22", tall=1.7):
    """A grown person standing, arms at the sides. For a size comparison; a talking one is characters.blob."""
    root, k = _root(st, name, parent, at, turn), tall / 1.7

    def add(part, f, lo, hi, colour, cell=0.016):
        m = S.skin(f, lo, hi, cell)
        st.part(f"{name}.{part}", S.mesh(m.v * k, m.f), colour, root, rough=0.75)
    legs = S.both_sides(S.capsule((0, 0.1, 0.86), (0, 0.115, 0.1), 0.095, 0.06))
    # drawn facing +X like every body here, then turned to the camera by swapping the axes
    face = lambda f: (lambda p: f(np.stack([-p[..., 1], p[..., 0], p[..., 2]], axis=-1)))  # noqa: E731
    add("legs", face(S.union(legs, S.ellipsoid((0, 0, 0.9), (0.115, 0.165, 0.12)), k=0.06)), (-0.3, -0.3, -0.02), (0.3, 0.3, 1.1), trousers)
    arms = S.both_sides(S.union(S.capsule((0, 0.165, 1.345), (0, 0.245, 1.08), 0.056, 0.05), S.capsule((0, 0.245, 1.08), (0.04, 0.265, 0.86), 0.05, 0.042), k=0.02))
    add("shirt", face(S.union(S.capsule((0, -0.045, 0.98), (0, 0.045, 0.98), 0.125), S.capsule((0, -0.09, 1.27), (0, 0.09, 1.27), 0.118), S.capsule((0, 0, 1.0), (0, 0, 1.3), 0.13), arms, k=0.05)), (-0.42, -0.25, 0.75), (0.42, 0.25, 1.56), shirt)
    skull = face(S.union(S.ellipsoid((0, 0, 1.585), (0.108, 0.1, 0.12)), S.capsule((-0.01, 0, 1.4), (-0.01, 0, 1.5), 0.045), S.ellipsoid((0.108, 0, 1.57), (0.018, 0.014, 0.018)), k=0.02))
    add("head", skull, (-0.2, -0.2, 1.3), (0.2, 0.2, 1.75), skin, 0.011)
    add("hair", face(S.cut(S.ellipsoid((-0.012, 0, 1.605), (0.118, 0.113, 0.125)), S.behind((0.03, 0, 1.61), (0.75, 0, -0.66)), k=0.01)), (-0.2, -0.2, 1.4), (0.2, 0.2, 1.8), hair, 0.011)
    mouth = S.patch(skull, (0, 0, 1.527), (0, -1, 0), {"": S.oval(0, 0, 0.028, 0.006, 6.0)}, 0.003)[0]
    st.part(name + ".mouth", S.mesh(mouth.v * k, mouth.f), "#7A2E2A", root, patch=True)
    for s, side in SIDES:
        st.part(f"{name}.hand.{side}", S.ball(0.045 * k, 0.05 * k, 0.07 * k), skin, root, (s * 0.268 * k, -0.045 * k, 0.8 * k), rough=0.7)
        st.part(f"{name}.shoe.{side}", S.mesh(*_shift(S.ball(0.06 * k, 0.125 * k, 0.075 * k, flat=0.045 * k), (0, -0.045 * k, 0.045 * k))), "#33303A", root, (s * 0.115 * k, 0, 0))
        p, n = on(skull, (s * 0.036, 0, 1.6), (0, -1, 0))
        st.eye(f"{name}.eye.{side}", root, tuple((p - n * 0.004) * k), (0.021 * k, 0.012 * k, 0.025 * k), st.colour(skin, rough=0.7), (0, 0), M.blinks(st.frames, st.fps, every=4.0, seed=3), 0.0, 0.0)
    return name


def door(st, name, parent=None, at=(0, 0, 0), turn=0.0, colour="#B5623A", frame="#F1E7D6", size=(0.9, 2.0)):
    """A door in its frame, with four panels, hinges and a handle. size: the door itself; the frame goes round it."""
    (w, h), root = size, _root(st, name, parent, at, turn)
    st.part(name + ".leaf", S.block((w, 0.05, h), 0.008), colour, root, (0, 0, h / 2), rough=0.6)
    for i, (x, z, high) in enumerate(((-1, 0.27, 0.3), (1, 0.27, 0.3), (-1, 0.7, 0.42), (1, 0.7, 0.42))):
        st.part(f"{name}.panel.{i + 1}", S.block((0.36 * w, 0.078, high * h), 0.012), colour, root, (x * 0.22 * w, 0, z * h), rough=0.45)
        st.part(f"{name}.groove.{i + 1}", S.block((0.4 * w, 0.056, high * h + 0.04 * w), 0.004), "#6E3A22", root, (x * 0.22 * w, 0, z * h), rough=0.8)
    for s, side in SIDES:
        st.part(f"{name}.post.{side}", S.block((0.09, 0.14, h + 0.09), 0.012), frame, root, (s * (w / 2 + 0.04), 0.01, (h + 0.09) / 2), rough=0.7)
    st.part(name + ".lintel", S.block((w + 0.2, 0.15, 0.1), 0.012), frame, root, (0, 0.01, h + 0.045), rough=0.7)
    st.part(name + ".plate", S.block((0.05, 0.015, 0.2), 0.006), "#D9B65A", root, (0.41 * w, -0.03, 0.48 * h), rough=0.3)
    st.part(name + ".handle", S.tube([(0.41 * w, -0.03, 0.5 * h), (0.41 * w, -0.085, 0.5 * h), (0.38 * w, -0.09, 0.5 * h), (0.28 * w, -0.085, 0.5 * h)], 0.012), "#D9B65A", root, rough=0.3)
    for i, z in enumerate((0.15, 0.85)):
        st.part(f"{name}.hinge.{i + 1}", S.block((0.03, 0.03, 0.11), 0.01), "#D9B65A", root, (-w / 2, -0.03, z * h), rough=0.3)
    return name


def house(st, name, parent=None, at=(0, 0, 0), turn=0.0, wall="#F6E7C8", roof="#C4523A", size=(6.0, 5.0, 2.8)):
    """A house with a gable roof, a chimney, a door and windows with frames. size: width, depth, height of the walls."""
    (w, d, h), root = size, _root(st, name, parent, at, turn)
    st.part(name + ".walls", S.prism([(-w / 2, 0.01 - h / 2), (w / 2, 0.01 - h / 2), (w / 2, h / 2), (0, h / 2 + 0.36 * w), (-w / 2, h / 2)], d / 2), wall, root, (0, 0, h / 2), rough=0.9)
    st.part(name + ".foot", S.block((w + 0.16, d + 0.16, 0.3), 0.03), "#A59C90", root, (0, 0, 0.15), rough=0.95)
    slope, long = math.atan2(0.36 * w, w / 2), math.hypot(w / 2, 0.36 * w) + 0.45
    for s, side in SIDES:
        rows = [(S.block((long / 7 * 1.12, d + 0.7, 0.12), 0.05), ((i - 3) * long / 7, 0, 0.03 * (i % 2)), 0) for i in range(7)]
        st.part(f"{name}.roof.{side}", S.join(*rows), roof, root, (s * (w / 4 + 0.13), 0, h + 0.18 * w - 0.06), (0, s * slope, 0), rough=0.85)
    st.part(name + ".chimney", S.block((0.6, 0.6, 1.5), 0.04), "#A8553F", root, (0.27 * w, 0.4, h + 0.3 * w), rough=0.9)
    door(st, name + ".door", root, (0, -d / 2 - 0.02, 0.3), frame="#FFFFFF", size=(0.95, 2.0))
    for i, x in enumerate((-0.33 * w, 0.33 * w)):
        st.part(f"{name}.glass.{i + 1}", S.block((1.0, 0.06, 1.1), 0.01), "#9FD4EA", root, (x, -d / 2 - 0.01, 1.6), rough=0.15)
        bars = [(S.block((1.14, 0.08, 0.08), 0.01), (0, 0, z), 0) for z in (-0.57, 0.57)] + [(S.block((0.08, 0.085, 1.2), 0.01), (q, 0, 0), 0) for q in (-0.55, 0, 0.55)] + [(S.block((1.1, 0.075, 0.06), 0.01), (0, 0, 0), 0)]
        st.part(f"{name}.window.{i + 1}", S.join(*bars), "#FFFFFF", root, (x, -d / 2 - 0.05, 1.6), rough=0.6)
    return name


def mountain(st, name, parent=None, at=(0, 0, 0), turn=0.0, tall=1.3, wide=1.3, rock="#8A6B5C", top="#F7FBFF", line=0.7, crater=0.0, open_front=False, seed=9):
    """An uneven mountain. wide: its radius at the foot; top: the colour above `line` (a share of the height), such as snow or lava.
    crater: the radius of the hole in a volcano's top. open_front: cut in half to show the inside."""
    root, flat = _root(st, name, parent, at, turn), max(0.09 * wide, crater * 1.5)

    def cone(p):
        r = np.hypot(p[..., 0], p[..., 1])
        z = np.clip(p[..., 2] / tall, 0.07, 1)  # the foot is a low step: a wedge would be too thin to mesh
        edge = flat + (wide - flat) * (1 - z) ** 1.35  # steeper towards the top
        return (r - edge) * 0.62

    def way(p):  # its lower edge is one height for each direction, so that no island is left; and only a skin of it
        return np.maximum((line * tall - p[..., 2] + 0.16 * tall * n(p * (1, 1, 0) + (0, 0, line * tall))) * 0.8, -crust(p) - 0.05 * wide)
    lo, hi = (-1.2 * wide, -1.2 * wide if not open_front else -0.1 * wide, -0.08 * tall), (1.2 * wide, 1.2 * wide, 1.15 * tall)
    for k in range(seed, seed + 12):  # a chance dent can pinch a thin rim: then take the next shape
        f = S.cut(S.rough(cone, 0.3 * wide, 0.055 * wide, k), S.behind((0, 0, tall), (0, 0, 1)), k=0.05 * wide)
        f = S.cut(f, S.behind((0, 0, 0), (0, 0, -1)), k=0.04 * wide)
        if crater:
            f = S.cut(f, S.ellipsoid((0, 0, tall * 1.03), (crater, crater, 0.16 * tall)), k=0.03 * wide)
        crust = f
        if open_front:
            f = S.cut(f, S.behind((0, 0, 0), (0, -1, 0)), k=0.008 * wide)
        n = S.noise(0.22 * wide, k + 5)
        m = S.painted(f, way, lo, hi, wide / 42)
        edges = Counter(tuple(sorted((q[i - 1], q[i]))) for q in m.f for i in range(len(q)))
        if set(edges.values()) == {2}:
            break
    st.part(name + ".rock", m, [rock, top], root, rough=0.95)
    return name


LAND = [  # rough coastlines (longitude, latitude), drawn by hand: recognisable, not a map
    [(-168, 66), (-156, 71), (-128, 70), (-95, 72), (-82, 73), (-94, 60), (-82, 55), (-77, 62), (-65, 59), (-56, 52), (-70, 43), (-81, 31),
     (-80, 25), (-84, 30), (-97, 27), (-97, 19), (-87, 21), (-83, 9), (-95, 16), (-105, 20), (-117, 33), (-124, 40), (-135, 58), (-162, 56)],
    [(-78, 8), (-72, 12), (-62, 10), (-50, 0), (-35, -6), (-39, -14), (-48, -26), (-58, -38), (-66, -48), (-69, -54), (-74, -52), (-71, -30), (-70, -18), (-81, -5)],
    [(-6, 35), (10, 37), (32, 31), (43, 12), (51, 12), (40, -3), (40, -15), (35, -25), (25, -34), (18, -34), (12, -16), (9, 4), (-8, 4), (-17, 14), (-17, 21)],
    [(-9, 43), (-9, 37), (3, 42), (18, 40), (23, 37), (36, 36), (43, 13), (59, 23), (67, 25), (77, 8), (88, 22), (103, 2), (109, 12), (121, 29), (126, 38),
     (141, 52), (163, 59), (180, 66), (140, 73), (80, 73), (41, 66), (28, 71), (5, 61), (12, 56), (24, 60), (8, 54), (-4, 48)],
    [(114, -22), (130, -12), (140, -17), (142, -11), (153, -27), (144, -39), (130, -32), (116, -35)],
    [(-72, 78), (-30, 83), (-20, 75), (-45, 60)],
    [(-180, -78), (-75, -73), (-60, -64), (-30, -78), (50, -67), (110, -66), (180, -78), (180, -91), (-180, -91)]]


def _coast():
    """How far inside a coast each degree of the globe is, -0.5 sea .. 0.5 land, softened."""
    lon, lat = np.meshgrid(np.arange(-180, 180), np.arange(-90, 91))
    dry = np.zeros(lon.shape, bool)
    for shape in LAND:
        for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
            if y0 != y1:
                dry ^= ((y0 > lat) != (y1 > lat)) & (lon < (x1 - x0) * (lat - y0) / (y1 - y0) + x0)
    m = dry.astype(float)
    for _ in range(12):
        m = (np.roll(m, 1, 1) + np.roll(m, -1, 1) + np.vstack([m[:1], m[:-1]]) + np.vstack([m[1:], m[-1:]]) + 2 * m) / 6
    return m - 0.5


def _inland(middle):
    """How far inside a coast a point of a ball is; `middle` is the longitude that looks to -Y."""
    field = _coast()

    def f(p):
        r = np.linalg.norm(p, axis=-1)
        across = (np.degrees(np.arctan2(p[..., 1], p[..., 0])) + 90 + middle + 180) % 360
        up = np.degrees(np.arcsin(np.clip(p[..., 2] / np.maximum(r, 1e-9), -1, 1))) + 90
        i, j = np.minimum(up.astype(int), 179), across.astype(int) % 360
        a, b, k = up - i, across - np.floor(across), (j + 1) % 360
        return (field[i, j] * (1 - b) + field[i, k] * b) * (1 - a) + (field[i + 1, j] * (1 - b) + field[i + 1, k] * b) * a
    return f


def land(st, name, parent, opening=None, middle=-20, colour="#63B75A"):
    """The continents, for a globe of radius 1. middle: the longitude that faces the camera at rest; opening: a cut to leave free."""
    inland = _inland(middle)

    def dry(p):
        r, inside = np.linalg.norm(p, axis=-1), inland(p)
        return S.cut(lambda _: np.maximum(r - 1.014, 0.90 - r), lambda _: inside * 0.17, k=0.04)(p)  # rounded coasts
    m = S.skin(S.cut(dry, lambda p: opening(p) - 0.017, k=0) if opening else dry, (-1.1,) * 3, (1.1,) * 3, 0.0195)
    return st.part(name, m, colour, parent, rough=0.7, line=0)


def globe(st, name, parent=None, at=(0, 0, 0), radius=1.0, axis=False):
    """The Earth: sea, continents and, with axis=True, a rod through its poles with a knob, `name`.north, on top. Longitude 0 looks to -Y."""
    root = _root(st, name, parent, at, 0)
    inland, m = _inland(0), S.ball(1, seg=192)
    high = np.clip(inland(m.v) / 0.12, 0, 1)
    m = S.mesh(m.v * (1 + 0.006 * high * high * (3 - 2 * high))[:, None], m.f)  # the land stands a little out of the sea
    m = S.recolour(m, lambda p: -inland(p))
    st.part(name + ".ground", S.mesh(m.v * radius, m.f, m.m), ["#2F86D6", "#63B75A"], root, rough=0.7, line=0)
    if axis:  # a number: how far it reaches, in radii
        far = 1.16 if axis is True else axis
        rod = S.lathe([(0, -far), (0.03, -far), (0.03, far), (0, far)], 16)
        st.part(name + ".rod", S.mesh(rod.v * radius, rod.f), "#F4F1E8", root, flat=True, line=0)
        st.part(name + ".north", S.ball(0.06 * radius, seg=20), "#E8483F", root, (0, 0, far * radius), flat=True, line=0)
    return name


def moon(st, name, parent=None, at=(0, 0, 0), radius=1.0):
    """The Moon: grey, with darker plains and a few craters."""
    root = _root(st, name, parent, at, 0)
    f = S.ellipsoid((0, 0, 0), (1, 1, 1))
    ways = np.random.default_rng(3).normal(size=(16, 3))
    for k, w in enumerate(ways / np.linalg.norm(ways, axis=1)[:, None]):
        r = 0.09 + 0.09 * ((k * 7) % 5) / 4
        f = S.cut(f, S.ellipsoid(tuple(w * 1.02), (r, r, r)), k=0.05)
    m = S.painted(f, S.patches(0.62, 8, 0.12), (-1.1,) * 3, (1.1,) * 3, 0.0475)
    st.part(name + ".ground", S.mesh(m.v * radius, m.f, m.m), ["#D8D6CE", "#A3A4A8"], root, rough=0.95, line=0)
    return name


def sun(st, name, parent=None, at=(0, 0, 0), radius=1.0, colour="#FFC531"):
    """The Sun, or a lamp: it shines, with a soft glow, `name`Glow, around it. To light other things with it: st.sunlight(name, "Earth")."""
    root = _root(st, name, parent, at, 0)
    st.part(name + ".ball", S.ball(radius, seg=56), colour, root, line=0, flat=True)
    if name + "Halo" not in st.paints:
        st.paint(name + "Halo", "#FFE27A", halo=0.45)
    st.add(name + "Glow", S.ball(radius * 2.0, seg=48), name + "Halo", parent, at, line=0, shadow=False, role="backdrop")
    return name


def pin(st, name, parent=None, at=(0, 0, 0), turn=0.0, colour="#E8483F"):
    """A map pin, 1 high, its point at `at`."""
    root = _root(st, name, parent, at, turn)
    st.part(name + ".pin", S.lathe([(0, 0), (0.03, 0.02), (0.16, 0.45), (0.27, 0.62), (0.3, 0.76), (0.24, 0.92), (0.12, 0.99), (0, 1)], 28), colour, root, rough=0.4)
    st.part(name + ".eye", S.ball(0.31, 0.31, 0.1), "#FFFFFF", root, (0, 0, 0.77))
    return name

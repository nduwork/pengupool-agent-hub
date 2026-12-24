"""A talking face for any body, and a round presenter that stands, talks and points.

Everyone faces -Y at rest; L is their own left (+X). No fingers, so no gesture can read as rude.
"""
import math

import numpy as np

import motion as M
import shapes as S

SIDES = ((1, "L"), (-1, "R"))


def paint(st, name, colour, **more):
    if name not in st.paints:
        st.paint(name, colour, **more)
    return name


def on(f, point, out):
    """The point on the surface of f that you meet coming in from `out`, and the normal there."""
    out = np.array(out, float) / np.linalg.norm(out)
    p = np.array(point, float)[None] + 3 * out
    for _ in range(200):
        p = p - np.clip(f(p), None, 0.2)[:, None] * 0.8 * out
    if abs(f(p)[0]) > 1e-3:
        raise ValueError(f"face: {tuple(point)} is off the edge of the body")
    return p[0], S.gradient(f, p)[0]


def face(st, who, parent, f, z, lid, scale=1.0, apart=0.165, voice=None, gaze=(0, 0), blink=None, cheeks="#F58E88"):
    """Eyes, brows, cheeks and a talking mouth on the -Y side of f, a body in the axes of `parent`.

    z: height of the eyes. lid: paint of the eyelids, the skin's own. voice: the mouth curve, 0..1."""
    k = scale
    blink = M.blinks(st.frames, st.fps, seed=len(who)) if blink is None else blink
    dark, inside = paint(st, "Dark", "#241F3A", rough=0.3), paint(st, "MouthIn", "#7A2340", flat=True)
    for s, side in SIDES:
        p, n = on(f, (s * apart * k, 0, z), (0, -1, 0))
        size = (0.106 * k, 0.052 * k, 0.128 * k)
        st.eye(f"{who}.eye.{side}", parent, p - n * 0.02 * k, size, lid, gaze, blink, math.atan2(n[0], -n[1]), math.asin(n[2]) * 0.7)
        m, _ = S.patch(f, (0, 0, z), (0, -1, 0), {"": S.oval(s * apart * k, 0.19 * k, 0.056 * k, 0.013 * k, -2.6 / k)}, 0.016 * k)
        st.add(f"{who}.brow.{side}", m, dark, parent, patch=True)
        if cheeks:
            m, _ = S.patch(f, (0, 0, z), (0, -1, 0), {"": S.oval(s * 0.27 * k, -0.17 * k, 0.05 * k, 0.036 * k)}, 0.008 * k)
            st.add(f"{who}.cheek.{side}", m, paint(st, who + ".cheek", cheeks, rough=0.6), parent, patch=True)
    m, keys = S.patch(f, (0, 0, z - 0.21 * k), (0, -1, 0), {
        "": S.oval(0, 0, 0.115 * k, 0.012 * k, 2.4 / k), "open": S.oval(0, 0, 0.10 * k, 0.085 * k, 1.4 / k, top=0.018 * k)}, 0.012 * k)
    st.add(who + ".mouth", m, inside, parent, keys=keys, patch=True)
    if voice is not None:
        st.talk([(who + ".mouth", "open")], voice)


def _rig(st, who, **what):
    if not hasattr(st, "rigs"):
        st.rigs = {}
    st.rigs[who] = what
    return who


def blob(st, who, at=(0, 0), turn=0.0, skin="#2FB7A8", belly="#FFF1D0", feet="#FFC02E", voice=None, gaze=(0, 0), seed=1):
    """A round presenter 1.4 m tall with stubby wings: big face, clear shape, nothing to go wrong.
    Raise a wing with `wave`. Children of `<who>.body` sway with it. Returns the body's distance function."""
    root = st.add(who, at=(*at, 0), turn=(0, 0, turn))
    body = st.add(who + ".body", parent=root, at=(0, 0, 0.05))
    f = S.union(S.ellipsoid((0, 0, 0.48), (0.52, 0.48, 0.46)), S.ellipsoid((0, 0, 0.92), (0.42, 0.40, 0.42)), k=0.35)
    p = paint(st, who + ".skin", skin, rough=0.5)
    st.add(who + ".torso", S.skin(f, (-0.7, -0.65, -0.1), (0.7, 0.65, 1.5), 0.035), p, body)
    m, _ = S.patch(f, (0, 0, 0.36), (0, -1, 0), {"": S.oval(0, 0, 0.32, 0.27)}, 0.010, rings=14)
    st.add(who + ".belly", m, paint(st, who + ".belly", belly, rough=0.6), body, patch=True)
    face(st, who, body, f, 0.98, p, voice=voice, gaze=gaze, blink=M.blinks(st.frames, st.fps, seed=seed))
    b = S.ball(0.075, 0.14, 0.25)
    for s, side in SIDES:
        st.add(f"{who}.arm.{side}", S.mesh(b.v - (0, 0, 0.18), b.f), p, body, (s * 0.485, 0, 0.72), (0, -s * 0.25, 0))
        st.add(f"{who}.foot.{side}", S.ball(0.14, 0.19, 0.075, flat=0.06), paint(st, who + ".feet", feet, rough=0.5), root, (s * 0.2, -0.08, 0.06))
    st.move(body, ry=M.sway(st.frames, st.fps))
    _rig(st, who, legs={side: (0.08, s * 0.2, None, 1) for s, side in SIDES}, front=math.tau / 4, order=M.WALK, ankle=0.06, arms=None)
    return f


def wave(st, who, side, values):
    """Raise a blob's wing sideways: radians from hanging down, one value per frame. Point with it, one side only."""
    st.move(f"{who}.arm.{side}", ry=-(1 if side == "L" else -1) * np.maximum(values, 0.25))

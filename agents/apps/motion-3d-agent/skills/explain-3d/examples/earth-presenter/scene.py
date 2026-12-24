"""A presenter beside the thing explained: a penguin talks and points at a cut-open Earth.

Shows: a talking face, one planned gesture, layers in true proportion, and labels and highlights that
arrive with the spoken word. The words are in lines.json; voice.json holds the times and the mouth curve,
made from them by build-3d's voice_draft.py. Change the words, run it again, and the shot follows."""
import json
import os

import numpy as np

import characters as C
import explain as X
import motion as M
import places as P
import shapes as S
from stage import Stage

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice.json"), encoding="utf-8") as _f:
    VOICE = json.load(_f)
LAST, LINES, CUES = VOICE["frames"], VOICE["lines"], VOICE["cues"]
RADIUS = 0.72
INNER, OUTER = 1221 / 6371, 3480 / 6371  # radii as shares of the Earth's 6371 km
CRUST = 0.97  # the real crust would be 0.995: about 30 km under land. It is drawn thicker, and a label says so
STEPS = [(CUES[word], name) for word, name in (("crust", "Crust"), ("mantle", "Mantle"), ("outer core", "OuterCore"), ("inner core", "InnerCore"))]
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


def coast():
    """How far inside a coast each degree of the globe is, -0.5 sea .. 0.5 land, softened."""
    lon, lat = np.meshgrid(np.arange(-180, 180), np.arange(-90, 91))
    land = np.zeros(lon.shape, bool)
    for shape in LAND:
        for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
            if y0 != y1:
                land ^= ((y0 > lat) != (y1 > lat)) & (lon < (x1 - x0) * (lat - y0) / (y1 - y0) + x0)
    m = land.astype(float)
    for _ in range(12):
        m = (np.roll(m, 1, 1) + np.roll(m, -1, 1) + np.vstack([m[:1], m[:-1]]) + np.vstack([m[1:], m[-1:]]) + 2 * m) / 6
    return m - 0.5


def earth(st):
    field = coast()

    def opening(p):  # a quarter of the northern half, open towards the camera
        return np.maximum(S.quarter((0, 0, 0), (1, -1, 0), (-1, -1, 0))(p), S.behind((0, 0, 0), (0, 0, 1))(p))

    def land(p):
        r = np.linalg.norm(p, axis=-1)
        across = (np.degrees(np.arctan2(p[..., 1], p[..., 0])) + 70 + 180) % 360  # the Atlantic faces the camera
        up = np.degrees(np.arcsin(np.clip(p[..., 2] / np.maximum(r, 1e-9), -1, 1))) + 90
        i, j = np.minimum(up.astype(int), 179), across.astype(int) % 360
        a, b, k = up - i, across - np.floor(across), (j + 1) % 360
        inside = (field[i, j] * (1 - b) + field[i, k] * b) * (1 - a) + (field[i + 1, j] * (1 - b) + field[i + 1, k] * b) * a
        shell, sea = np.maximum(r - RADIUS - 0.010, RADIUS - 0.07 - r), inside * 0.12
        return S.cut(lambda _: shell, lambda _: sea, k=0.03)(p)  # rounded coasts: a knife edge would tear the mesh
    ball = lambda share: S.ellipsoid((0, 0, 0), (RADIUS * share,) * 3)  # noqa: E731
    P.stand(st, "Earth", (0.2, 0.1, 0), 0.24, 0.42)
    st.add("Globe", parent="Earth", at=(0, 0, 0.21 + RADIUS), turn=(0, np.radians(23.4), 0))
    box = (-0.8,) * 3, (0.8,) * 3
    for name, mesh in X.layers([("Crust", ball(1)), ("Mantle", ball(CRUST)), ("OuterCore", ball(OUTER))], opening, *box, 0.024).items():
        st.add(name, S.mesh(mesh.v, mesh.f, [int(name == "Crust" and np.linalg.norm(mesh.v[list(q)].mean(axis=0)) < RADIUS - 0.004) for q in mesh.f]),
               [("Sea" if name == "Crust" else name), "Rock"][:2 if name == "Crust" else 1], "Globe", line=0)
    st.add("InnerCore", S.ball(RADIUS * INNER), "InnerCore", "Globe", line=0)
    st.add("Land", S.skin(S.cut(land, lambda p: opening(p) - 0.012, k=0), *box, 0.014), "Land", "Globe", line=0)


def build(mute=False):
    st = Stage(1, LAST, VOICE["fps"])
    f = st.frames
    first, last = STEPS[0][0], LINES[-1][0]  # the first word with a label; the closing line
    for name, colour, more in (("Sea", "#2F86D6", {"rough": 0.5}), ("Rock", "#8A5A3C", {}), ("Land", "#63B75A", {"rough": 0.7}), ("Mantle", "#DE4B2C", {"glow": 0.05}),
                               ("OuterCore", "#FF9E2A", {"glow": 0.15}), ("InnerCore", "#FFE68A", {"glow": 0.4}), ("Cap", "#FFC02E", {}), ("Pom", "#E8483F", {})):
        st.paint(name, colour, **more)
    P.outdoors(st, clouds=0)
    earth(st)
    look = M.track(f, (first - 16, 0), (first - 4, 1), (last - 12, 1), (last, 0))  # at the Earth while explaining, at us before and after
    C.blob(st, "Pip", (-1.55, 0), 0.22, voice=np.zeros(LAST) if mute else np.array(VOICE["mouth"]), gaze=(0.1 + 0.6 * look, 0.05 * look))
    dome = [(0.30 * np.cos(a), 1.285 + 0.19 * np.sin(a)) for a in np.radians(np.linspace(0, 90, 12))[:-1]]
    st.add("Pip.cap", S.lathe([(0, 1.235), (0.31, 1.235), (0.35, 1.245), (0.36, 1.262), (0.345, 1.28), *dome, (0, 1.475)]), "Cap", "Pip.body")
    st.add("Pip.pom", S.ball(0.07), "Pom", "Pip.body", (0, 0, 1.50))
    C.wave(st, "Pip", "L", M.act(f, first - 22, first, 0.25, 1.75) - 1.5 * M.track(f, (last - 16, 0), (last + 6, 1)))
    for (a, name), b in zip(STEPS, [a for a, _ in STEPS[1:]] + [last]):
        X.show(st, [name], glow=0.45 * M.track(f, (a, 0), (a + 8, 1), (b - 8, 1), (b, 0)))
    at, aim = np.array([0, -7.0, 1.4]), np.array([0, 0, 0.84])
    near = np.array([-0.06, 0.5, -0.04]) * M.smooth((f - first) / (last - first))[:, None]  # a slow push in, straight at the wall
    st.camera(at + near, aim + near * (1, 0, 0.3))
    east = np.array([1, -1, 0]) / np.sqrt(2)  # along the right-hand cut face
    for (a, name), share, tilt, words, up in zip(STEPS, (0.985, 0.76, 0.40, INNER), (62, 47, 30, 0),
                                                 ("Crust", "Mantle", "Outer core:\nliquid", "Inner core:\nsolid"), (0.86, 0.71, 0.53, 0.33)):
        t = np.radians(tilt)
        spot = (east * np.cos(t) + np.array([0, 0, np.sin(t)])) * share * RADIUS + np.array([-1, -1, 0]) * 0.006
        if name == "InnerCore":
            spot = np.array([0, -0.8, 0.6]) * share * RADIUS
        X.label(st, "L." + name, words, (0.93, up), name, tuple(spot), a - 3, LAST + 20)
    X.label(st, "L.note", "Crust not to scale: drawn thicker", (0.93, 0.07), f0=first + 8, f1=LAST + 20, height=0.045)
    return st

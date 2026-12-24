"""TEMPLATE presenter: a character talks about a thing beside it, and each label arrives with its word.

Change only the lines between a CHANGE line and its END line, and facts.json. The words are in lines.json."""
import numpy as np

import motion as M
import parts as P
import shapes as S
import templates as T

# CHANGE STEPS: one per spoken line: (caption or "", part to point at or None)
STEPS = [("", None), ("", "Crust"), ("", "Mantle"), ("", "OuterCore"), ("", "InnerCore"), ("", None)]
# END

# CHANGE PARTS: the thing's name, and its layers from the outside in: (part, colour). facts.json gives their sizes
NAME = "Earth"
PARTS = [("Crust", "#2F86D6"), ("Mantle", "#DE4B2C"), ("OuterCore", "#FF9E2A"), ("InnerCore", "#FFE68A")]
SHAPE, HALF = None, (1, 1, 1)  # None is a ball; else share -> body, and how far the full body reaches along x, y, z
TILT = 23.4  # degrees it leans to the side
# END

# CHANGE OUTSIDE: what lies on its surface, or only: outside = None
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


def outside(st, body, opening):
    field = coast()

    def land(p):
        r = np.linalg.norm(p, axis=-1)
        across = (np.degrees(np.arctan2(p[..., 1], p[..., 0])) + 70 + 180) % 360  # the Atlantic faces the camera
        up = np.degrees(np.arcsin(np.clip(p[..., 2] / np.maximum(r, 1e-9), -1, 1))) + 90
        i, j = np.minimum(up.astype(int), 179), across.astype(int) % 360
        a, b, k = up - i, across - np.floor(across), (j + 1) % 360
        inside = (field[i, j] * (1 - b) + field[i, k] * b) * (1 - a) + (field[i + 1, j] * (1 - b) + field[i + 1, k] * b) * a
        return S.cut(lambda _: np.maximum(r - 1.014, 0.90 - r), lambda _: inside * 0.17, k=0.04)(p)  # rounded coasts
    st.part("Land", S.skin(S.cut(land, lambda p: opening(p) - 0.017, k=0), (-1.1,) * 3, (1.1,) * 3, 0.0195), "#63B75A", body, rough=0.7, line=0)
# END

# CHANGE BUILD: how the thing is made. Keep this line for a thing in layers; any other thing adds its own parts here
def build_thing(st, name):
    T.layered(st, name, PARTS, shape=SHAPE, half=HALF, surface=outside, tilt=np.radians(TILT))
# END


# CHANGE MARK: a hat or another mark for the character, or only: mark = None. Keep the name: do not delete this part
def mark(st, who):
    dome = [(0.30 * np.cos(a), 1.285 + 0.19 * np.sin(a)) for a in np.linspace(0, np.radians(90), 12)[:-1]]
    st.part(who + ".cap", S.lathe([(0, 1.235), (0.31, 1.235), (0.35, 1.245), (0.36, 1.262), (0.345, 1.28), *dome, (0, 1.475)]), "#FFC02E", who + ".body")
    st.part(who + ".pom", S.ball(0.07), "#E8483F", who + ".body", (0, 0, 1.50))
# END

# CHANGE PLACE: outdoors, indoors, underwater or studio; WING True: it raises a wing towards the thing while explaining
PLACE, WING = "outdoors", True
# END


def build(mute=False):
    return T.presenter(__file__, NAME, build_thing, STEPS, dress=mark, points=WING, place=PLACE, mute=mute)

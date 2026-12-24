"""The water cycle in four steps, on a model landscape. It ends as it began, so it can loop."""
import numpy as np

import explain as X
import shapes as S
from motion import track
from stage import Stage

SEA = 0.62  # height of the water in the model
STEPS = [(1, 108), (109, 204), (205, 312), (313, 432)]
TEXT = ["1. Evaporation: the sun's heat turns\nwater into vapour, which rises", "2. Condensation: the vapour cools\ninto droplets and forms clouds",
        "3. Precipitation: droplets grow\nheavy and fall as rain or snow", "4. Collection: water runs downhill\nand back to the sea"]


def land(x):
    return np.interp(x, [-3.2, -0.7, -0.2, 0.5, 1.2, 1.9, 2.3, 2.7, 3.2], [0.34, 0.42, 0.66, 0.86, 1.25, 1.95, 2.2, 1.95, 1.5])


def smooth_land(x):
    return np.mean([land(x + d) for d in np.linspace(-0.2, 0.2, 9)], axis=0)


def build(mute=False):
    st = Stage(1, 432, 24)
    for name, colour, more in (("Sea", "#2F86D6", {"rough": 0.15}), ("Land", "#7DBB62", {"rough": 0.85}), ("Snow", "#F7FBFF", {}),
                               ("River", "#4AA3E8", {"rough": 0.15}), ("Cloud", "#FFFFFF", {"rough": 0.9, "glow": 0.2}),
                               ("Sun", "#FFC93C", {"glow": 1.2}), ("Vapour", "#EAF7FF", {"glow": 0.5}), ("Rain", "#1F6FC4", {}),
                               ("Tree", "#3F8F55", {"rough": 0.8}), ("Trunk", "#8A5A3C", {}), ("Ground", "#F2D9A6", {}),
                               ("Wall", "#8CCDEA", {}), ("Arrow", "#E8483F", {"rough": 0.4})):
        st.paint(name, colour, **more)
    st.ground("Ground", "Wall")
    st.add("Model")
    xs = np.linspace(-3.2, 3.2, 90)
    st.add("Land", S.strip([(x, 0.0, smooth_land(x)) for x in xs], 1.0), "Land", "Model")
    st.add("Sea", S.block((2.86, 1.96, SEA - 0.36), 0.03), "Sea", "Model", (-1.755, 0, 0.36 + (SEA - 0.36) / 2))
    st.add("Snow", S.strip([(x, smooth_land(x) - 0.03, smooth_land(x) + 0.03) for x in np.linspace(1.95, 2.62, 16)], 1.012), "Snow", "Model")
    bed = [(x, -0.45 + 0.16 * np.sin(2.6 * x), smooth_land(x) + 0.012) for x in np.linspace(1.75, -0.42, 24)]
    st.add("River", S.tube(bed, 0.06), "River", "Model")
    for i, (x, y, k) in enumerate(((0.55, 0.45, 1.0), (0.95, 0.72, 0.8), (0.2, 0.75, 0.7), (1.25, 0.25, 0.75))):
        z = float(smooth_land(x)) - 0.03
        st.add(f"Trunk.{i}", S.lathe([(0, 0), (0.035 * k, 0), (0.03 * k, 0.25 * k), (0, 0.25 * k)], 16), "Trunk", "Model", (x, y, z))
        st.add(f"Tree.{i}", S.lathe([(0, 0), (0.17 * k, 0.02), (0.15 * k, 0.1 * k), (0.02, 0.52 * k), (0, 0.53 * k)], 28), "Tree", "Model", (x, y, z + 0.16 * k))
    st.add("SunBall", S.ball(0.3), "Sun", None, (-3.0, 1.2, 2.8), line=0, shadow=False)
    f = st.frames
    puffs = [((-0.42, 0, -0.06), 0.26), ((0, 0, 0.06), 0.36), ((0.40, 0, -0.04), 0.28), ((0.1, -0.22, -0.08), 0.24)]
    cloud = S.union(*[S.ellipsoid(c, (r, r, r * 0.8)) for c, r in puffs], k=0.12)
    st.add("Cloud", S.skin(cloud, (-0.9, -0.7, -0.5), (0.9, 0.6, 0.7), 0.05), "Cloud", None, (-1.7, 0, 3.0), line=0)
    size = track(f, (96, 0.02), (170, 1.0), (290, 1.0), (336, 0.02))  # it grows from vapour and rains itself away
    st.move("Cloud", sx=size, sy=size, sz=size, x=track(f, (150, -1.7), (215, 1.55), (336, 1.55), (425, -1.7)))
    X.appear(st, "Cloud", 96, 336)
    for i, (x, y) in enumerate(((-2.5, -0.5), (-1.9, 0.3), (-1.4, -0.4), (-0.95, 0.35))):
        X.flow(st, f"Vapour{i}", [(x, y, SEA + 0.02), (x + 0.12, y, 1.4), (x - 0.05, y, 2.1), (-1.7 + 0.25 * (x + 1.7), y * 0.4, 2.85)],
               5, 3.2, 0.045, "Vapour", 12, 176)
    for i, (x, y) in enumerate(((1.15, -0.2), (1.4, 0.15), (1.7, -0.25), (1.95, 0.1))):
        X.flow(st, f"Rain{i}", [(x, y, 2.85), (x, y, (2.85 + smooth_land(x)) / 2), (x, y, float(smooth_land(x)) + 0.02)], 5, 1.1, 0.035, "Rain", 212, 322)
    X.flow(st, "Run", [(x, y, z + 0.07) for x, y, z in bed], 9, 3.4, 0.05, "Vapour", 262, 428)
    X.arrow(st, "Up", [(-3.0, -0.9, 0.9), (-3.05, -0.9, 1.6), (-2.75, -0.8, 2.3)], 0.035, "Arrow", 20, 108)
    X.arrow(st, "Across", [(-0.8, -0.5, 3.0), (0.0, -0.5, 3.12), (0.75, -0.5, 3.0)], 0.035, "Arrow", 150, 214)
    X.arrow(st, "Down", [(2.6, -0.7, 2.95), (2.62, -0.75, 2.75), (2.6, -0.8, 2.35)], 0.035, "Arrow", 214, 312)
    X.arrow(st, "Back", [(1.35, -1.1, 1.45), (0.6, -1.1, 0.98), (-0.25, -1.1, 0.78)], 0.035, "Arrow", 318, 426)
    at, aim = st.fit(["Model", "SunBall"], side=-90, above=9, margin=0.17, frames=[1], pan=(0, -0.02))
    st.camera(at + np.array([0.55, 0.25, 0]) * np.sin(np.linspace(0, 2 * np.arccos(-1.0), len(f)))[:, None], aim)
    for i, ((a, b), text) in enumerate(zip(STEPS, TEXT)):
        X.label(st, f"Step{i + 1}", text, (0.55, 0.88), None, f0=a if i else -20, f1=b if i < 3 else 460, height=0.055)
    X.label(st, "Note", "Model, not to scale", (0.9, 0.06), None, height=0.045)
    return st

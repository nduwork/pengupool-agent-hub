"""TEMPLATE process: what happens, step by step, in one setting; a cycle ends as it began.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import numpy as np

import explain as X
import motion as M
import parts as P
import shapes as S
import templates as T

# CHANGE STEPS: one per thing that happens: (caption, part to point at or None)
STEPS = [("The sun turns water into vapour", None), ("Vapour cools and forms clouds", None), ("Droplets grow and fall as rain", None), ("Water runs back to the sea", None)]
CYCLE = True  # False when it does not end as it began
# END

# CHANGE SCENERY: the setting, every part under `name`, in any units, seen from -Y
# In place of a colour a ready material works too, such as "rock" or ("metal", "#B87333"): templates.md says which one. It takes no rough= and no glow=
NAME = "Model"
SEA = 0.62  # height of the water in the model
def land(x):
    return np.interp(x, [-3.2, -0.7, -0.2, 0.5, 1.2, 1.9, 2.3, 2.7, 3.2], [0.34, 0.42, 0.66, 0.86, 1.25, 1.95, 2.2, 1.95, 1.5])


def smooth_land(x):
    return np.mean([land(x + d) for d in np.linspace(-0.2, 0.2, 9)], axis=0)


def scenery(st, name):
    st.part("Land", S.strip([(x, 0.0, smooth_land(x)) for x in np.linspace(-3.2, 3.2, 90)], 1.0), "#7DBB62", name, rough=0.85)
    st.part("Sea", S.block((2.86, 1.96, SEA - 0.36), 0.03), "#2F86D6", name, (-1.755, 0, 0.36 + (SEA - 0.36) / 2), rough=0.5)
    st.part("Snow", S.strip([(x, smooth_land(x) - 0.03, smooth_land(x) + 0.03) for x in np.linspace(1.95, 2.62, 16)], 1.012), "#F7FBFF", name)
    st.part("River", S.tube(river(0.012), 0.06), "#4AA3E8", name, rough=0.15)
    for i, (x, y, k) in enumerate(((0.55, 0.45, 1.0), (0.95, 0.72, 0.8), (0.2, 0.75, 0.7), (1.25, 0.25, 0.75))):
        z = float(smooth_land(x)) - 0.03
        st.part(f"Trunk.{i}", S.lathe([(0, 0), (0.035 * k, 0), (0.03 * k, 0.25 * k), (0, 0.25 * k)], 16), "#8A5A3C", name, (x, y, z))
        st.part(f"Tree.{i}", S.lathe([(0, 0), (0.17 * k, 0.02), (0.15 * k, 0.1 * k), (0.02, 0.52 * k), (0, 0.53 * k)], 28), "#3F8F55", name, (x, y, z + 0.16 * k), rough=0.8)
    st.part("Sun", S.ball(0.3), "#FFC93C", name, (-2.9, 0.8, 3.0), glow=1.2, line=0)
    puffs = [((-0.42, 0, -0.06), 0.26), ((0, 0, 0.06), 0.36), ((0.40, 0, -0.04), 0.28), ((0.1, -0.22, -0.08), 0.24)]
    cloud = S.union(*[S.ellipsoid(c, (r, r, r * 0.8)) for c, r in puffs], k=0.12)
    st.part("Cloud", S.skin(cloud, (-0.9, -0.7, -0.5), (0.9, 0.6, 0.7), 0.05), "#FFFFFF", name, (-1.7, 0, 3.0), rough=0.9, glow=0.2, line=0)


def river(up):
    return [(x, -0.45 + 0.16 * np.sin(2.6 * x), float(smooth_land(x)) + up) for x in np.linspace(1.75, -0.42, 24)]
# END


# CHANGE ACTIONS: one function per step, in order. st.during(n, a, b) runs 0..1 between two shares of step n;
# X.flow sends beads along a path from frame f0 to f1
def vapour_rises(st, n):
    f0, f1 = st.step(n)
    for i, (x, y) in enumerate(((-2.5, -0.5), (-1.9, 0.3), (-1.4, -0.4), (-0.95, 0.35))):
        X.flow(st, f"Vapour{i}", [(x, y, SEA + 0.02), (x + 0.12, y, 1.4), (x - 0.05, y, 2.1), (-1.7 + 0.25 * (x + 1.7), y * 0.4, 2.85)],
               5, 3.2, 0.045, st.colour("#EAF7FF", glow=0.5), f0 + 8, st.step(n + 1)[1] - 24, NAME)


def cloud_forms(st, n):
    size = 0.02 + 0.98 * (st.during(n, 0.0, 0.55) - st.during(4, 0.0, 0.3))  # it grows here and has rained itself away by step 4
    st.move("Cloud", sx=size, sy=size, sz=size, fade=size < 0.05, x=-1.7 + 3.3 * (st.during(n, 0.6, 1.0) - st.during(4, 0.35, 0.95)))


def rain_falls(st, n):
    f0, f1 = st.step(n)
    for i, (x, y) in enumerate(((1.2, -0.2), (1.45, 0.15), (1.75, -0.25), (2.0, 0.1))):
        X.flow(st, f"Rain{i}", [(x, y, 2.85), (x, y, (2.85 + smooth_land(x)) / 2), (x, y, float(smooth_land(x)) + 0.02)], 5, 1.1, 0.035, st.colour("#1F6FC4"), f0 + 6, f1, NAME)


def water_runs_back(st, n):
    X.flow(st, "Run", river(0.07), 9, 3.4, 0.05, st.colour("#EAF7FF", glow=0.5), st.step(n - 1)[1] - 40, st.last, NAME)


ACTIONS = [vapour_rises, cloud_forms, rain_falls, water_runs_back]
# END

# CHANGE ARROWS: (step, from part, to part), or none: ARROWS = []
ARROWS = [(2, "Cloud", "Snow"), (4, "Snow", "Sea")]
# END

# CHANGE FREE: parts that hang in the air, fly or fall. Every other part must touch the setting. None: FREE = []
FREE = ["Sun", "Cloud"]
# END

# CHANGE PLACE: outdoors, indoors, space, underwater or studio
PLACE = "studio"
# END


def build(mute=False):
    return T.process(__file__, NAME, scenery, ACTIONS, STEPS, cycle=CYCLE, arrows=ARROWS, free=FREE, place=PLACE, mute=mute)

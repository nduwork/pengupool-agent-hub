"""How a key opens a lock: a cutaway. Sizes in decimetres-as-metres, so 1 unit is about 2 cm."""
import numpy as np

import explain as X
import shapes as S
from motion import smooth, track
from stage import Stage

PINS = [-0.56, -0.28, 0.0, 0.28, 0.56]
CUTS = [0.02, 0.12, -0.02, 0.09, 0.05]  # height of the key under each pin
SHEAR, FLOOR, TOP = 0.30, -0.10, 1.00  # where plug meets housing; bottom and top of the pin holes
R, DRIVER = 0.058, 0.24
LIFT = 1.0  # the lock stands on a base


def key_top(x):
    """Height of the key's edge x metres along the blade: a flat under each pin, slopes between."""
    xs, zs = [-1.2, -0.72], [0.17, 0.17]
    for p, c in zip(PINS, CUTS):
        xs += [p - 0.045, p + 0.045]
        zs += [c, c]
        if p < PINS[-1]:
            xs.append(p + 0.14)
            zs.append(max(c, CUTS[PINS.index(p) + 1]) + 0.09)
    xs, zs = xs + [0.70, 0.80], zs + [0.0, -0.12]
    return np.interp(x, xs, zs, left=0.17, right=FLOOR)


def build(mute=False):
    st = Stage(1, 344, 24)
    for name, colour, more in (("Case", "#8E9BB3", {"rough": 0.35}), ("Plug", "#F2B632", {"rough": 0.3}),
                               ("KeyPin", "#E8483F", {}), ("Driver", "#2F86D6", {}), ("Spring", "#EEF2F7", {"rough": 0.25}),
                               ("Key", "#2FB7A8", {"rough": 0.3}), ("Base", "#7A5C46", {"rough": 0.7}),
                               ("Ground", "#F2D9A6", {}), ("Wall", "#8CCDEA", {}), ("Line", "#C2185B", {"flat": True})):
        st.paint(name, colour, **more)
    st.ground("Ground", "Wall")
    st.add("Lock")
    st.add("Base", S.block((2.3, 1.3, 0.16), 0.05), "Base", "Lock", at=(0, 0, 0.08))
    st.add("Post", S.lathe([(0, 0), (0.16, 0), (0.12, 0.2), (0.12, 0.45), (0, 0.45)]), "Base", "Lock", at=(0, 0.2, 0.14))
    f = st.frames
    # the case and the plug, each in a back half that stays and a front half that fades away
    bores = S.union(*[S.cylinder((x, 0, (FLOOR + TOP) / 2), 0.066, (TOP - FLOOR) / 2, "Z", 0.002) for x in PINS], k=0)
    body = S.cut(S.box((0, 0, 0.36), (0.86, 0.42, 0.80), 0.05), S.cylinder((0, 0, 0), 0.306, 2, "X", 0.001), k=0)
    body = S.cut(body, bores, k=0)
    plug = S.cut(S.cylinder((0, 0, 0), 0.298, 0.88, "X", 0.01), S.union(bores, S.box((0, 0, -0.03), (2, 0.036, 0.215), 0.002), k=0), k=0)
    back, front = S.behind((0, 0.002, 0), (0, -1, 0)), S.behind((0, -0.002, 0), (0, 1, 0))
    lo, hi = (-0.95, -0.5, -0.5), (0.95, 0.5, 1.25)
    up = (0, 0, LIFT)
    st.add("Case", S.skin(S.cut(body, back, k=0), lo, hi, 0.022), "Case", "Lock", up)
    st.add("Case.front", S.skin(S.cut(body, front, k=0), lo, hi, 0.03), "Case", "Lock", up)
    st.add("Turn", None, None, "Lock", up)
    st.add("Plug", S.skin(S.cut(plug, back, k=0), lo, hi, 0.018), "Plug", "Turn")
    st.add("Plug.front", S.skin(S.cut(plug, front, k=0), lo, hi, 0.026), "Plug", "Turn")
    X.appear(st, ["Case.front", "Plug.front"], f1=52, ease=20)
    # the key slides in, and every pin rides on its edge
    xs = np.unique(np.concatenate([np.linspace(-1.2, 0.795, 160), [p + d for p in PINS for d in (-0.045, 0.045)]]))
    blade = S.strip([(x, FLOOR - 0.03, key_top(x)) for x in xs if key_top(x) > FLOOR - 0.029], 0.026)
    bow = S.skin(S.cut(S.cylinder((-1.52, 0, 0.02), 0.36, 0.045, "Y", 0.02), S.cylinder((-1.62, 0, 0.02), 0.1, 1, "Y", 0.01), k=0),
                 (-2, -0.2, -0.5), (-1.0, 0.2, 0.5), 0.012)
    st.add("Key", blade, "Key", "Turn")
    st.add("Key.bow", bow, "Key", "Key")
    slide = track(f, (120, -2.1), (184, 0))
    st.move("Key", x=slide)
    st.move("Turn", rx=np.radians(track(f, (264, 0), (304, 32))))
    coil = np.linspace(0, 1, 150)
    turns = 7 * 2 * np.arccos(-1.0) * coil
    helix = S.tube(np.stack([0.042 * np.cos(turns), 0.042 * np.sin(turns), -coil], axis=1), 0.009, 8)
    for i, (x, cut) in enumerate(zip(PINS, CUTS)):
        long = SHEAR - cut
        tip = np.max([key_top(x - slide + d) for d in (-0.02, 0, 0.02)], axis=0)
        low = np.maximum(FLOOR, tip)
        n = i + 1
        st.add(f"KeyPin.{n}", S.lathe([(0, 0), (0.02, 0), (R, 0.04), (R, long - 0.006), (R - 0.006, long), (0, long)], 32), "KeyPin", "Turn", (x, 0, 0))
        st.move(f"KeyPin.{n}", z=low)
        top = low + long
        st.add(f"Driver.{n}", S.lathe([(0, 0), (R - 0.006, 0), (R, 0.006), (R, DRIVER - 0.006), (R - 0.006, DRIVER), (0, DRIVER)], 32), "Driver", "Lock", (x, 0, 0))
        st.move(f"Driver.{n}", z=LIFT + top + 0.001)
        st.add(f"Spring.{n}", helix, "Spring", "Lock", (x, 0, LIFT + TOP))
        st.move(f"Spring.{n}", sz=TOP - top - DRIVER)
    st.add("ShearLine", S.block((1.72, 0.012, 0.014), 0.004), "Line", "Lock", (0, -0.075, LIFT + SHEAR))
    X.appear(st, "ShearLine", 58)
    # The lock turns to face us; the camera looks straight at the wall all the time, so the horizon is level.
    st.move("Lock", rz=np.radians(track(f, (30, 24), (96, 0))))
    # The key stays whole in the picture: the camera closes in only while the key slides home.
    wide = st.fit(["Lock"], side=-90, above=10, margin=0.15, frames=[1, 110], pan=(-0.07, -0.03))
    near = st.fit(["Case", "Base"], side=-90, above=8, margin=0.12, frames=[110], pan=(0.05, -0.04))
    X.zoom(st, wide, near, 126, 190)
    X.label(st, "L.driver", "Driver pins", (0.86, 0.62), "Driver.5", (0, -R, 0.12), 100, 256)
    X.label(st, "L.keypin", "Key pins", (0.86, 0.40), "KeyPin.5", (0, -R, 0.12), 106, 256)
    X.label(st, "L.shear", "Shear line", (0.14, 0.70), "ShearLine", (-0.80, 0, 0), 112, 344)
    X.label(st, "L.step1", "No key: blue pins block the shear line", (0.5, 0.91), f0=66, f1=166, step=1)
    X.label(st, "L.step2", "The right key lifts each gap to the shear line", (0.5, 0.91), f0=172, f1=266, step=2)
    X.label(st, "L.step3", "Now the plug can turn", (0.5, 0.91), f0=270, f1=360, step=3)
    X.focus(st, ["KeyPin.%d" % n for n in range(1, 6)], [], 176, 264, glow=0.5)
    return st

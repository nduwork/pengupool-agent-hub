"""TEMPLATE mechanism: how a thing works. Its front fades away, then its parts move, one step at a time.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import numpy as np

import explain as X
import motion as M
import parts as P
import shapes as S
import templates as T

# CHANGE STEPS: the whole first, then one per movement: (caption, part or parts to point at, or None)
STEPS = [("A pin tumbler lock", None), ("No key: blue pins block the shear line", ["Driver.5", "KeyPin.5", "ShearLine"]),
         ("The right key lifts each gap to the shear line", None), ("Now the plug can turn", None)]
# END

# CHANGE BUILD: every part goes under `name`, in any units, facing -Y. Move parts with st.during(step, from, to), which
# runs 0..1 between two shares of that step, whatever its length. Turn a wheel with st.spin(part, turns). FRONT: parts that fade away in step 1
# In place of a colour a ready material works too, such as "metal" or ("metal", "#B87333"): templates.md says which one. It takes no rough= and no glow=
# JOINTS: every point where two moving parts are held together: [("Rod", (x, y, z), "Pin", (x, y, z))], each point in its own mesh. None: []
NAME, FRONT = "Lock", ["Case.front", "Plug.front"]
JOINTS = []  # pins and key only slide past each other
PINS = [-0.56, -0.28, 0.0, 0.28, 0.56]
CUTS = [0.02, 0.12, -0.02, 0.09, 0.05]  # height of the key under each pin
SHEAR, FLOOR, TOP = 0.30, -0.10, 1.00  # where plug meets housing; bottom and top of the pin holes
R, DRIVER = 0.058, 0.24
LIFT = 1.0  # the lock stands on a base
GREY, GOLD, RED, BLUE, STEEL, TEAL, WOOD = "#8E9BB3", "#F2B632", "#E8483F", "#2F86D6", "#EEF2F7", "#2FB7A8", "#7A5C46"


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


def build_thing(st, name):
    st.part("Base", S.block((2.3, 1.3, 0.16), 0.05), WOOD, name, (0, 0, 0.08), rough=0.7)
    st.part("Post", S.lathe([(0, 0), (0.16, 0), (0.12, 0.2), (0.12, 0.45), (0, 0.45)]), WOOD, name, (0, 0.2, 0.14), rough=0.7)
    # the case and the plug, each in a back half that stays and a front half that fades away
    bores = S.union(*[S.cylinder((x, 0, (FLOOR + TOP) / 2), 0.066, (TOP - FLOOR) / 2, "Z", 0.002) for x in PINS], k=0)
    body = S.cut(S.box((0, 0, 0.36), (0.86, 0.42, 0.80), 0.05), S.cylinder((0, 0, 0), 0.306, 2, "X", 0.001), k=0)
    body = S.cut(body, bores, k=0)
    plug = S.cut(S.cylinder((0, 0, 0), 0.298, 0.88, "X", 0.01), S.union(bores, S.box((0, 0, -0.03), (2, 0.036, 0.215), 0.002), k=0), k=0)
    back, front = S.behind((0, 0.002, 0), (0, -1, 0)), S.behind((0, -0.002, 0), (0, 1, 0))
    lo, hi = (-0.95, -0.5, -0.5), (0.95, 0.5, 1.25)
    up = (0, 0, LIFT)
    st.part("Case", S.skin(S.cut(body, back, k=0), lo, hi, 0.022), GREY, name, up)
    st.part("Case.front", S.skin(S.cut(body, front, k=0), lo, hi, 0.03), GREY, name, up)
    st.part("Turn", None, None, name, up)
    st.part("Plug", S.skin(S.cut(plug, back, k=0), lo, hi, 0.018), GOLD, "Turn")
    st.part("Plug.front", S.skin(S.cut(plug, front, k=0), lo, hi, 0.026), GOLD, "Turn")
    # the key slides in, and every pin rides on its edge
    xs = np.unique(np.concatenate([np.linspace(-1.2, 0.795, 160), [p + d for p in PINS for d in (-0.045, 0.045)]]))
    blade = S.strip([(x, FLOOR - 0.03, key_top(x)) for x in xs if key_top(x) > FLOOR - 0.029], 0.026)
    bow = S.skin(S.cut(S.cylinder((-1.52, 0, 0.02), 0.36, 0.045, "Y", 0.02), S.cylinder((-1.62, 0, 0.02), 0.1, 1, "Y", 0.01), k=0),
                 (-2, -0.2, -0.5), (-1.0, 0.2, 0.5), 0.012)
    st.part("Key", blade, TEAL, "Turn")
    st.part("Key.bow", bow, TEAL, "Key")
    slide = -2.1 * (1 - st.during(3, 0, 0.6))
    st.move("Key", x=slide)
    st.spin("Turn", 32 / 360 * st.during(4, 0.1, 0.7), axis="X")
    coil = np.linspace(0, 1, 150)
    turns = 7 * M.TAU * coil
    helix = S.tube(np.stack([0.042 * np.cos(turns), 0.042 * np.sin(turns), -coil], axis=1), 0.009, 8)
    for i, (x, cut) in enumerate(zip(PINS, CUTS)):
        long = SHEAR - cut
        tip = np.max([key_top(x - slide + d) for d in (-0.02, 0, 0.02)], axis=0)
        low = np.maximum(FLOOR, tip)
        n = i + 1
        st.part(f"KeyPin.{n}", S.lathe([(0, 0), (0.02, 0), (R, 0.04), (R, long - 0.006), (R - 0.006, long), (0, long)], 32), RED, "Turn", (x, 0, 0))
        st.move(f"KeyPin.{n}", z=low)
        top = low + long
        st.part(f"Driver.{n}", S.lathe([(0, 0), (R - 0.006, 0), (R, 0.006), (R, DRIVER - 0.006), (R - 0.006, DRIVER), (0, DRIVER)], 32), BLUE, name, (x, 0, 0))
        st.move(f"Driver.{n}", z=LIFT + top + 0.001)
        st.part(f"Spring.{n}", helix, STEEL, name, (x, 0, LIFT + TOP))
        st.move(f"Spring.{n}", sz=TOP - top - DRIVER)
    st.part("ShearLine", S.block((1.72, 0.012, 0.014), 0.004), "#C2185B", name, (0, -0.075, LIFT + SHEAR), flat=True)
    X.appear(st, "ShearLine", st.step(2)[0])
# END


# CHANGE PLACE: outdoors, indoors, space, underwater or studio. TURN: degrees it is turned at the start; then it turns to face us, or, with (24, -50), to -50 and stays so. CLOSE: None, or (step, parts that fill the picture from then on), or a list of these
PLACE, TURN, CLOSE = "studio", 24, (3, ["Case", "Base", "Key"])
# END


def build(mute=False):
    return T.mechanism(__file__, NAME, build_thing, STEPS, front=FRONT, joints=JOINTS, turn=TURN, close=CLOSE, place=PLACE, mute=mute)

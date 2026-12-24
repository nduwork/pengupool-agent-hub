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
def outside(st, body, opening):
    P.land(st, "Land", body, opening)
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

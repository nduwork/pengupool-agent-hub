"""TEMPLATE layers: what is inside a thing. A quarter is cut away, and each step names one layer.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import numpy as np

import motion as M
import shapes as S
import templates as T

# CHANGE STEPS: one per layer, after a first look: (caption, part to point at or None)
STEPS = [("Inside the Sun", None), ("Hot gas rises and sinks here", "Convection"), ("Energy takes about 170,000 years to cross", "Radiative"),
         ("Fusion here powers the Sun", "Core")]
# END

# CHANGE PARTS: the thing's name, and its layers from the outside in: (part, colour). facts.json gives their sizes.
# For real materials write "rock", "paste", "gel", "molten" or "metal" in place of a colour: templates.md says which one
NAME = "Sun"
PARTS = [("Convection", "#F47C20"), ("Radiative", "#FFB52E"), ("Core", "#FFF3B0")]
SHAPE, HALF = None, (1, 1, 1)  # None is a ball; else share -> body, and how far the full body reaches along x, y, z
TILT = 0  # degrees it leans to the side
# END

# CHANGE OUTSIDE: what lies on its surface: def outside(st, body, opening), or only: outside = None
outside = None
# END

# CHANGE VIEWS: None: the helper makes the list. Or your own, each until the next: [(1, "wide"), (2, "close", "Convection"), (4, "inside", "Core")]
VIEWS = None
# END

# CHANGE PLACE: outdoors, indoors, space, underwater or studio; in space nothing gets a stand
PLACE = "space"
# END


def build(mute=False):
    return T.layers(__file__, NAME, PARTS, STEPS, shape=SHAPE, half=HALF, surface=outside, tilt=np.radians(TILT), place=PLACE, views=VIEWS, mute=mute)

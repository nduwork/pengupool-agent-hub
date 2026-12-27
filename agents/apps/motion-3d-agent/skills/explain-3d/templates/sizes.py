"""TEMPLATE sizes: how big things are, side by side, all by one factor. The numbers in facts.json set the sizes.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import numpy as np

import explain as X
import motion as M
import parts as P
import shapes as S
import templates as T

# CHANGE STEPS: (caption, thing to point at or None). Each thing comes with the first line that names it: the smallest first shows it best
STEPS = [("Three worlds, one scale", None), ("Mars is about half as wide as the Earth", "Mars"), ("The Moon is less than a third as wide", "Moon")]
# END

# CHANGE THINGS: (name, mesh, colour), or (name, make) with def make(st, name) for one of several parts. Any units.
# In place of a colour a ready material works too, such as "rock" or ("metal", "#B87333"): templates.md says which one
# MEASURE: what the numbers in facts.json measure: height, length, width, radius or diameter
MEASURE = "radius"
THINGS = [("Earth", S.ball(1), "#2F86D6"), ("Mars", S.ball(1), "#D2603A"), ("Moon", S.ball(1), "#C9CCD6")]
# END

# CHANGE PLACE: outdoors, indoors, space, underwater or studio
PLACE = "space"
# END


def build(mute=False):
    return T.sizes(__file__, THINGS, STEPS, measure=MEASURE, place=PLACE, mute=mute)

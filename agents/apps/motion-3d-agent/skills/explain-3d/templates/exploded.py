"""TEMPLATE exploded: what a thing is made of. A stack that opens along its axis, is named, and closes again.

Change only the lines between a CHANGE line and its END line, and facts.json."""
import numpy as np

import explain as X
import motion as M
import shapes as S
import templates as T

# CHANGE STEPS: whole, then open with its parts named, last closed again: (caption, part or parts to point at, or None)
STEPS = [("A solar panel", None), ("Clear sheets seal the cells", ["FrontSheet", "RearSheet"]), ("Glass above, a tough sheet below", ["Glass", "Back"]),
         ("The cells turn light into electricity", "Cells"), ("Heat bonds it into one panel", None)]
OPEN, CLOSE = 2, None  # the steps in which it opens and closes; None is the last one
# END

# CHANGE PARTS: from the bottom up: (part, mesh, colour, how far it sinks into the part below). Any units.
# colour: "#RRGGBB", or ("#RRGGBB", 0.25) for something clear, or a ready material such as "metal". S.join makes one part of many pieces
NAME = "Panel"
cells = S.join(*[(S.block((0.15, 0.15, 0.012), 0.005, 1), (0.17 * i, 0.17 * j, 0), 0) for i in np.arange(-2.5, 3) for j in np.arange(-1.5, 2)])
PARTS = [("Back", S.block((1.1, 0.76, 0.02), 0.008), "#F4F6FA", 0), ("RearSheet", S.block((1.08, 0.74, 0.012), 0.005), ("#CDEBF7", 0.3), 0),
         ("Cells", cells, "#24408E", 0), ("FrontSheet", S.block((1.08, 0.74, 0.012), 0.005), ("#CDEBF7", 0.3), 0), ("Glass", S.block((1.1, 0.76, 0.03), 0.01), ("#9ED8EE", 0.25), 0)]
# END

# CHANGE PLACE: outdoors, indoors, space, underwater or studio. TURN: degrees it is turned to show two sides
PLACE, TURN = "studio", 25
# END


def build(mute=False):
    return T.exploded(__file__, NAME, PARTS, STEPS, turn=TURN, open_step=OPEN, close_step=CLOSE, place=PLACE, mute=mute)

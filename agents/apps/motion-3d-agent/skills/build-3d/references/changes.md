# A thing changes its shape or its look

Two calls, for a function of `ACTIONS` in `process` or for `BUILD` in `mechanism`. Each change starts and ends inside step `n`.

| The line says that a thing | Call |
| --- | --- |
| grows, swells, rises, gets thicker | `X.reshape(st, "Dough", 0.2, n, "larger")`: its surface moves outwards by 0.2, in the units of the model |
| shrinks, melts, is used up | `X.reshape(st, "Ice", -0.1, n, "smaller")` |
| is worn away unevenly | `X.reshape(st, "Cliff", lambda p: -0.1 - 0.08 * S.noise(0.4)(p), n, "smaller")`: another depth at each place |
| loses its corners, gets round | `X.reshape(st, "Pebble", lambda p: S.rounded(p, (0, 0, 0.6), 0.6), n, "smaller")`: all that lies more than 0.6 from its middle `(0, 0, 0.6)` goes |
| is worn or melts away for the greater part | `X.reshape(st, "Block", lambda p: p * (0.5, 0.5, 0.2), n, "smaller")`: the function gives the new points, here half as wide and a fifth as high, with its foot at z = 0 |
| changes from the middle outwards, or shows what is inside it | Two parts, one inside the other: `X.reshape` makes the outer one smaller until the inner one stands free, or the inner one larger until it comes out. Third example. What happens inside something solid is not seen: cut a window in the outer part, as below, or make it clear with a plain colour and `shell=0.25`; then name the inner part only in the step in which it comes out |
| gets its first shape back, as `CYCLE = True` needs | `X.reshape(st, "Block", st.nodes["Block"].mesh, n, "larger")`: the mesh it was made with. A number does not bring it back exactly |
| gets longer, lower, wider | `X.reshape(st, "Candle", S.lathe(...), n, "smaller")`: a mesh from the same `S.` call with other numbers and as many points |
| bends, or is flattened, with no word about its size | the same with `"other"` |
| rusts, ripens, gets a crust, is painted, cools | `X.turn_into(st, "Gate", ("rock", "#8C3B1E"), n)`: the new colour or material spreads in spots |
| changes from one side | `start="top"`, or `"bottom"`, `"left"`, `"right"`, `"front"`, `"back"` |
| changes only in part | `share=(0, 0.4)`: from none to 40% of its surface. Later on: `share=(0.4, 1)` with the same look. Back again: `share=(1, 0)` |

- One part, one change of a kind at a time: a second one starts when the first has ended. `a=0.1, b=0.6` are the shares of the step in which it happens.
- A change needs 2 seconds or more, and one can see it: more than a tenth of the size of the part, or two looks that differ clearly.
- What stands on something keeps its foot: draw both meshes from z = 0, or let the function give 0 there: `lambda p: -0.2 * np.clip(p[:, 2] / 0.3, 0, 1)`.
- `S.block` lies round its own middle, not on z = 0: lower it with `st.move` while it shrinks, or use `S.skin(S.box(...))` with its foot at z = 0.
- A window in the front of a block, to see a part inside it: `st.part("Block", S.skin(S.cut(S.box((0, 0, 0.75), (1.2, 0.8, 0.75), 0.06), S.box((0, -0.5, 1.2), (0.7, 0.5, 0.75), 0.02), k=0.01), (-1.4, -1.0, -0.1), (1.4, 1.0, 1.7), 0.06), "#D8B878", name)`. The first box is the block, the second one the window, open to the front and the top.
- What sits on a part that changes does not follow by itself: move it with `st.move` and the same `st.during(n, a, b)`.
- A block or a lathe has points only at its edges. To wear it unevenly, make it with `S.skin(S.box(...), lo, hi, 0.05)`.
- `S.skin` never gives the same faces twice: change such a part with a number or a function, not with a second mesh.
- For a thing that comes out of nothing, `st.move(name, sx=..., sy=..., sz=...)` is right, not `X.reshape`. Name it in `STEPS` one step later: in the first one it is still too small for a label.
- A turn is no change of shape: `st.spin`, or `st.move` with `rx`, `ry` or `rz`.

## Example: a new shape

A candle burns down, its flame sinks with it, and the wax on the plate spreads.

```python
# STEPS
STEPS = [("The flame melts the wax", "Flame"), ("The candle gets shorter", "Candle")]
CYCLE = False
# SCENERY
NAME = "Model"


def candle(tall):
    return S.lathe([(0, 0), (0.3, 0), (0.3, tall), (0.24, tall + 0.04), (0, tall)])


def pool(wide):
    return S.lathe([(0, 0), (wide, 0), (wide - 0.03, 0.05), (0, 0.06)])


def scenery(st, name):
    st.part("Plate", S.lathe([(0, 0), (0.9, 0), (1.0, 0.1), (0, 0.08)]), "#5B7FA6", name)
    st.part("Pool", pool(0.36), "#E9D9A8", name, (0, 0, 0.07))
    st.part("Candle", candle(1.6), "#F3E6BE", name, (0, 0, 0.07))
    st.part("Wick", S.lathe([(0, 0), (0.02, 0), (0.02, 0.2), (0, 0.2)]), "#3A3230", name, (0, 0, 1.63))
    st.part("Flame", S.lathe([(0, 0), (0.09, 0.12), (0.05, 0.3), (0, 0.45)]), "#FFB02E", name, (0, 0, 1.76), glow=1.2)
# ACTIONS
def melts(st, n):
    X.reshape(st, "Pool", pool(0.55), n, "larger", 0.2, 1.0)


def burns_down(st, n):
    X.reshape(st, "Candle", candle(0.7), n, "smaller", 0.1, 0.9)
    X.reshape(st, "Pool", pool(0.8), n, "larger", 0.1, 0.9)
    lower = 0.9 * st.during(n, 0.1, 0.9)
    st.move("Wick", z=1.63 - lower)
    st.move("Flame", z=1.76 - lower)


ACTIONS = [melts, burns_down]
```

## Example: a new look

An apple ripens from the top, then goes bad in spots and shrinks.

```python
# STEPS
STEPS = [("In the sun the apple turns red", "Apple"), ("Later it goes brown in spots", "Apple")]
CYCLE = False
# SCENERY
NAME = "Model"


def scenery(st, name):
    st.part("Table", S.block((2.6, 1.8, 0.12), 0.03), "#8A6A4A", name, (0, 0, 0.06))
    apple = S.cut(S.union(S.ellipsoid((0, 0, 0.7), (0.66, 0.66, 0.5)), S.ellipsoid((0, 0, 0.42), (0.5, 0.5, 0.42)), k=0.15), S.ellipsoid((0, 0, 1.25), (0.2, 0.2, 0.17)), k=0.12)
    st.part("Apple", S.skin(apple, (-0.8, -0.8, -0.1), (0.8, 0.8, 1.3), 0.05), "#7DB13F", name, (0, 0, 0.11))
    st.part("Stalk", S.tube([(0, 0, 0.8), (0.02, 0, 1.15), (0.08, 0, 1.36)], 0.025), "#5A4632", name, (0, 0, 0.11))
# ACTIONS
def ripens(st, n):
    X.turn_into(st, "Apple", "#C9281E", n, share=(0, 0.9), start="top", a=0.1, b=0.9)


def goes_bad(st, n):
    X.turn_into(st, "Apple", "#5A3A1C", n, share=(0, 0.35), a=0.1, b=0.9)
    X.reshape(st, "Apple", lambda p: -0.14 * np.clip((p[:, 2] - 0.05) / 0.3, 0, 1), n, "smaller", 0.1, 0.9)


ACTIONS = [ripens, goes_bad]
```

## Example: something comes out from inside

A ball of ice melts, its water spreads, and the berry inside is left standing on the plate.

```python
# STEPS
STEPS = [("The ice begins to melt", None), ("Its water spreads on the plate", "Water"), ("The berry inside thaws and gets darker", "Berry")]
CYCLE = False
# SCENERY
NAME = "Model"


def water(wide):
    return S.lathe([(0, 0), (wide, 0), (wide - 0.04, 0.03), (0, 0.04)])


def scenery(st, name):
    st.part("Plate", S.lathe([(0, 0), (1.2, 0), (1.35, 0.12), (0, 0.08)]), "#5B7FA6", name)
    st.part("Water", water(0.3), "#A9DDF2", name, (0, 0, 0.07))
    st.part("Berry", S.ball(0.36), "#C2264B", name, (0, 0, 0.42))
    st.part("Ice", S.ball(0.8), "#DDF3FC", name, (0, 0, 0.86), rough=0.15)
# ACTIONS
def begins(st, n):
    X.reshape(st, "Ice", lambda p: S.rounded(p, (0, 0, -0.2), 0.6), n, "smaller", 0.0, 0.9)


def spreads(st, n):
    X.reshape(st, "Ice", lambda p: S.rounded(p, (0, 0, -0.44), 0.34), n, "smaller", 0.0, 0.9)
    X.reshape(st, "Water", water(1.05), n, "larger", 0.0, 0.9)


def thaws(st, n):
    X.turn_into(st, "Berry", "#7A1230", n, start="bottom", a=0.1, b=0.9)


ACTIONS = [begins, spreads, thaws]
```

At its smallest the ice (0.34) lies inside the berry (0.36), so nothing of it is seen any more. No step names the ice: a label stays to the end of the shot, and would point at nothing.

In all three, write `ARROWS = []` and `FREE = []`.

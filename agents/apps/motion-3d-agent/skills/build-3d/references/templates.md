# Templates: the marked parts and what they take

`explain-3d` picks the template. Each one is a finished shot: change its marked parts and its `facts.json`, nothing
else. Sizes, support, camera, label places, timing and `checks.json` are worked out for you.

## Marked parts

| Name | Write | In |
| --- | --- | --- |
| `STEPS` | One row for each spoken line: `("caption", "Part")`. No caption: `""`. No part to point at: `None`. Several: `["A", "B"]` | all |
| `PARTS` | `(name, colour)` from the outside in | layers, presenter |
| `PARTS` | `(name, mesh, colour, how far it sinks into the part below)` from the bottom up | exploded |
| `THINGS` | `(name, mesh, colour)`, or `(name, make)` for a thing of several parts | sizes |
| `BUILD` | A function that adds each part with `st.part` and moves it with `st.move` | mechanism, presenter |
| `SCENERY`, `ACTIONS`, `ARROWS` | The setting; one function for each step; `(step, from part, to part)` | process |
| `FREE` | Names of the parts that hang in the air, fly or fall. Any other loose part is a fault | process |
| `OUTSIDE`, `MARK` | Extra details, or only `outside = None`, `mark = None`. Keep the name | layers, presenter |
| `PLACE` | `outdoors`, `indoors`, `space`, `underwater` or `studio` | all |

Keep every name that a marked part sets, such as `CYCLE` or `TILT`: change its value only.

In `presenter`, the character points at each part you name in `STEPS`: the whole arm, one smooth move for each step, back
to rest after the last. The voice never drives it: it moves the mouth only. `WING = False` keeps the arm down.

## Calls inside the marked parts

| Call | For |
| --- | --- |
| `st.part(name, mesh, "#E8483F", parent, (x, y, z), (rx, ry, rz))` | A part. Any units: the whole is sized for you. `glow=0.4` shines, `rough=0.9` is dull |
| `st.during(n, a, b)` | 0 before, 1 after, and a smooth change between the shares `a` and `b` of step `n`: `st.move("Lid", z=0.5 * st.during(2))` |
| `st.step(n)` | First and last frame of step `n`, for `X.flow` and `X.appear` |
| `st.colour("#E8483F", glow=0.5)` | A paint for `X.flow` |

## Ready things

Take one before you build your own. They stand on z = 0, in metres, with their details on. In `THINGS`: `("Giraffe", P.animal)`.
In `BUILD` and `SCENERY`: `P.house(st, "House", name, (1, 0, 0))`.

| Call | Gives |
| --- | --- |
| `P.animal` | `Dog`, `Cat`, `Horse`, `Zebra`, `Cow`, `Giraffe`, `Elephant`: the name says which, or `kind="cow"`. Another coat: `coat=`, `pattern=` |
| `P.person`, `P.door`, `P.house` | For a size comparison, or a setting |
| `P.mountain` | `top="#F7FBFF"` is snow. A volcano: `crater=0.2`, and `open_front=True` to look inside |

A thing of your own looks bare in one smooth colour. Add detail in this order:

```python
f = S.rough(f, 0.3, 0.02)                                       # uneven: rock, bread, bark, soil
mesh = S.painted(f, S.stripes(0.1), lo, hi, 0.03)               # a second colour: S.stripes, S.patches, S.tiles
st.part("Body", mesh, ["#F5F3EC", "#2B2B33"], name)             # two colours: base, pattern
st.part("Rim", S.tube(S.curve(points), 0.02), "#D9B65A", name)  # then small parts: a rim, a handle, screws
```

An animal, a person or a vehicle must show the right number of legs, arms and wheels. `sizes` turns things by itself
when it compares heights; elsewhere give `turn=-0.5`.

A comparison in a caption, such as "as tall as three doors", is checked against the numbers. Not exact? Say "almost" or "about".

Recipes, inside a function of `ACTIONS` or `BUILD`, for step `n`:

```python
size = 0.02 + 0.98 * st.during(n, 0.05, 0.8)          # grow out of nothing; never use a size of 0
st.move("Root", sz=size, fade=size < 0.05)            # it grows from the point (0, 0, 0) of its own mesh
st.move("Lid", z=1.2 + 0.5 * st.during(n))            # x, y, z replace the place given in st.part: add to it
st.move("Wheel", ry=6.28 * st.during(n))              # one turn; angles are radians here
f0, f1 = st.step(n)                                   # beads along a path; NAME is the parent of the whole
X.flow(st, "Water", [(-1, 0, 2), (0, 0, 1)], 5, 2.4, 0.06, st.colour("#4AA3E8"), f0 + 8, f1, NAME)
```

The camera looks from -Y: x is right, y is away from you, z is up. To show something inside a block, put it on the
front face, half sunk in. Parts that belong together overlap by 0.02 or more.

Never type a frame number: steps change length with the voice. A part name has letters only; `Pin.1`, `Pin.2` for equal ones.

## Limits

- A step lasts 1.2 s, and 0.4 s more for each part it names, up to 25 s. The check says which line is too short or long.
- The picture is at least as wide as it is high, such as 1280x720 or 1080x1080.
- `layers`: five labels at most. When the last steps name two or more small layers, under 0.3 of the whole, the camera
  moves in on them and the outer labels leave. So name the layers from the outside in.
- A caption takes two lines at most; a label one to three words. `\n` breaks a label.
- A layer thinner than 2% of the whole, or a thing smaller than 3% of the largest, cannot be seen: the check says what to do.

## `check` in a row of `facts.json`

Leave it out: a row with a `number` is then checked by itself; any other row you compare with its page by eye, on one
sheet for each shot. Otherwise:

| Write | Proves |
| --- | --- |
| `"plain"` | Nothing: a title. It needs only `words` |
| `"note"` | Nothing: what differs from life. It needs `shown`, `note` and, if the screen says it, `words`; no source |
| `"order"` | The parts lie in the order you listed them (layers, exploded, sizes) |
| `"together"`, `"returns"` | It closes again (exploded); the cycle ends as it began (process) |
| `{"kind": "count", "match": "Pin.*", "equals": 5, "step": 2}` | How many there are |
| `{"kind": "moves", "object": "Piston", "way": [0, 0, 1], "step": 3}` | It moves up in that step |
| `{"kind": "sequence", "names": ["Key", "Bolt"]}` | The first begins before the second |

`step` stands for the frames of that step. All kinds: `check-3d`'s [facts.md](../../check-3d/references/facts.md).

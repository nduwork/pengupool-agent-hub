# Templates: the marked parts and what they take

`explain-3d` picks the template. Each one is a finished shot: change its marked parts and its `facts.json`, nothing
else. Sizes, support, camera, label places, timing and `checks.json` are worked out for you.

## Marked parts

| Name | Write | In |
| --- | --- | --- |
| `STEPS` | One row for each spoken line: `("caption", "Part")`. No caption: `""`. No part to point at: `None`. Several: `["A", "B"]` | all |
| `PARTS` | `(name, colour)` from the outside in | layers, presenter |
| `PARTS` | In place of a colour a ready material, chosen from the table under this one: `"rock"`, or with its colour and how much it glows by itself, 0 to 2: `("metal", "#FFE9BE", 0.9)`. The first row takes a third value, what lies on the outside: a colour, a material, or a map of the globe beside `scene.py`, twice as wide as high: `("Crust", ("rock", "#9A7450"), "earth.png")`. One material or picture gives the whole shot the look `real` | layers |
| Any colour in `SCENERY`, `ACTIONS`, `BUILD`, `THINGS` | In place of it a ready material as in `layers`: `st.part("Pipe", mesh, ("metal", "#B87333"), name)`, or for beads `st.colour(("metal", "#B87333"))`. One gives the whole shot the look `real`. Each part has the grain of its own size, so a pebble and a boulder both look like rock. Rock keeps smooth edges here, and there is no map picture. Clear: a plain colour and `shell=0.25` in `st.part`. `glow=`, `rough=` or `shell=` beside a ready material is refused: its glow is its third value. In this look a part that a step names gets its label, but does not light up | process, mechanism, sizes |
| `PARTS` | `(name, mesh, colour, how far it sinks into the part below)` from the bottom up. The colour may be `("#9ED8EE", 0.25)` for something clear, or a ready material as in `layers`, which gives the whole shot the look `real`. Rock keeps smooth edges here, and there is no map picture | exploded |
| `THINGS` | `(name, mesh, colour)`, or `(name, make)` for a thing of several parts: `def make(st, name)` adds them with `name` as their parent | sizes |
| `BUILD` | A function that adds each part with `st.part` and moves it with `st.move` | mechanism, presenter |
| `FRONT` | Names of the parts that fade away in step 1, so that the inside shows. Nothing hides the inside: `[]` | mechanism |
| `JOINTS` | Points where two moving parts are held together, or `[]` | mechanism |
| `SCENERY`, `ACTIONS`, `ARROWS` | The setting; one function for each step; `(step, from part, to part)` | process |
| `FREE` | Names of the parts that hang in the air, fly or fall. Any other loose part is a fault | process |
| `BODIES` | `(name, look, radius, what it goes round, distance)`; the last two only for a body that goes round another | turning |
| `EVENTS` | `{step: (who, what)}`: what that step shows. The motion is timed to it, whatever the length of the voice | turning |
| `LEAN`, `PLACES`, `HALVES`, `SEEN`, `ECLIPSE` | A leaning axis; a house or pin on a globe; "Day" and "Night" under its halves; how a moon looks from a planet; the shadow of the Earth on the Moon | turning |
| `OUTSIDE`, `MARK` | Extra details, or only `outside = None`, `mark = None`. Keep the name | layers, presenter |
| `TURN` | Degrees that the thing is turned at the start, such as 24. In `mechanism` it then turns to face us in step 1; `(24, -50)` turns it to -50 and it stays so: use that when one part hides another | mechanism, exploded |
| `CLOSE` | `(step, ["Part", "Part"])`: from that step on these parts fill the picture, and the rest may leave it. Use it when a caption speaks of something small, such as teeth. Several moves: `[(3, ["Ring", "Chain"]), (5, ["Bike"])]`; the name of the whole goes back out. No move: `None` | mechanism |
| `OPEN`, `CLOSE` | The steps in which it opens and closes; `CLOSE = None` is the last one | exploded |
| `VIEWS` | The pictures that the film cuts between, each until the next: `[(1, "wide"), (2, "close", "Crust"), (4, "inside", "Core")]`. `wide`: the whole thing, with a label for every layer named so far. `close`: the cut face where that layer shows. `inside`: from above into the opening, as far as that layer. `None`: the helper makes the list: a picture for each layer that a step names, a wide one for steps that name none, so a `layers` shot has cuts unless you write `[(1, "wide")]`: one picture for the whole shot. With ready materials and `None`, a line of more than 7 s about one layer gets a second picture, cut in a pause of the voice; write `VIEWS` yourself to decide it | layers |
| `PLACE` | `outdoors`, `indoors`, `space`, `underwater` or `studio`. With ready materials only `studio`, or `space` for a thing in space | all but turning, which is in space |

Which material? Ask what the layer or part is made of, and take the first row that fits:

| The layer or part is | Write | Not for |
| --- | --- | --- |
| Hot and liquid: lava, melted metal | `"molten"` | Cool liquids; hot things that are solid |
| Metal: steel, brass, copper, a solid iron core | `"metal"`; hot and solid: `("metal", "#FFB648", 1.15)` | Painted things that do not shine |
| Soft and wet: gel, jelly, flesh, wet clay, fruit | `"gel"` | Clear water: `"water"` |
| Clear water, drops, beads and threads of water, in `process`, `mechanism` and `sizes` only | `"water"`, or tinted: `("water", "#3E8FD0")` | A body that stands inside another: `layers`, `exploded` |
| Powder, paste or a dry even mass: battery paste, chalk, plaster, sand, concrete | `"paste"` | Broken stone |
| Rough and broken: rock, soil, ore | `"rock"` | Anything smooth |
| Glass or a clear sheet | `exploded`: `("#9ED8EE", 0.25)`; process, mechanism, sizes: a plain colour and `shell=0.25`; not in `layers` | Alone it does not turn on the look `real` |
| None of these: plastic, paper, wood, paint | a plain colour such as `"#C8A06A"` | |

- Give the colour of the real thing as the second value: `("paste", "#2E2E33")` is black battery paste.
- A map of the globe: the person supplies the file, such as Blue Marble from NASA's Visible Earth site. It needs a credit: put it in the `note` of a row of `facts.json`: `{"shown": "simplified", "note": "The outside is a satellite map. Earth imagery: NASA Earth Observatory, Blue Marble Next Generation", "check": "note"}`, and in your report. That row does not show in the film: say in the report that the credit must stand below it. Only `.png` and `.jpg` work.
- Leave the third value out unless the layer is hot enough to glow. Rock, paste and gel do not glow.
- Two layers or parts that touch need colours that differ clearly in brightness: they are told apart by that, not by their material.

Keep every name that a marked part sets, such as `CYCLE` or `TILT`: change its value only.

In `mechanism`, a label shows in the step that names its part, then it leaves. To keep it, name the part again in the next step. In the other templates
the labels stay and add up, but in `layers` a label leaves at the cut, and a later wide view names all again. The dot finds a spot that the camera sees, and stands still when the part turns: add no part only to hold a dot. In `layers` and `presenter` it sits on the cut wall.
To choose the spot yourself, write `st.dot("Part", (x, y, z))`, a point on the surface of its mesh, after the part is made: in `BUILD`, in `OUTSIDE` of `layers`, or in `SCENERY` or `ACTIONS` of `process`.

In `sizes`, each thing comes up out of the ground in the first step that names it, with its label. One that no step names is there from step 1. The camera
starts close to the first one and moves back for each larger one: so name the smallest first. A thing that is only a dot in the picture is refused.

In `presenter`, the character points at each part you name in `STEPS`: the whole arm, one smooth move for each step, back
to rest after the last. The voice never drives it: it moves the mouth only. `WING = False` keeps the arm down.

In `turning`, the light comes from the Sun by itself, with a soft edge between day and night. The events:

| Who | Events | Example |
| --- | --- | --- |
| A place on a globe | `morning`, `night`; also `sunrise`, `noon`, `midnight`; or `afternoon`, `sunset` with the Sun on the left | Day and night: `LEAN = {"Earth": 23.4}`, `PLACES = [("Home", "Earth", 48, 10, "house")]`, `HALVES = ("Earth", "Day", "Night")`, `EVENTS = {4: ("Earth", "turn"), 5: ("Home", "morning"), 6: ("Home", "night")}` |
| A moon | `new`, `first quarter`, `full`, `last quarter` | The template itself |
| A leaning globe that goes round the Sun | `spring`, `summer`, `autumn`, `winter`, in the north | Seasons: `("Earth", "earth", 0.9, "Sun", 2.1)`, `EVENTS = {3: ("Earth", "summer"), 4: ("Earth", "winter")}` |
| Any | `turn`, once round in that step; or degrees from the side of the Sun | `{2: ("Mars", "turn")}` |

Give the row of an event's caption no `check`: it is then checked by itself. The thing gets there in the first third
of the step and stays until the step ends, so the caption must speak of that event and of nothing later: name it, such as "New Moon", and a mix-up is found. `morning` and `night` show a place best: in the light,
then in the dark. Seasons: `summer` and `winter` show the lean best; at `spring` and `autumn` the Earth is behind or in front of the Sun.
Eclipses: `ECLIPSE = True` with the Moon at `full` and `SEEN = None` shows an eclipse of the Moon. An eclipse of the Sun cannot be shown: the small shadow falls on the edge of the
globe, where nobody sees it.

## Calls inside the marked parts

| Call | For |
| --- | --- |
| `st.part(name, mesh, "#E8483F", parent, (x, y, z), (rx, ry, rz))` | A part. Any units: the whole is sized for you. `glow=0.4` shines, `rough=0.9` is dull |
| `st.during(n, a, b)` | 0 before, 1 after, and a smooth change between the shares `a` and `b` of step `n`: `st.move("Lid", z=0.5 * st.during(2))` |
| `st.spin(name, turns)` | The only way to turn a wheel, a gear or a crank. `axis="Z"`: like a top; `"X"`: a roller across the picture |
| `st.step(n)` | First and last frame of step `n`, for `X.flow` and `X.appear` |
| `st.colour("#E8483F", glow=0.5)` | A paint for `X.flow` |
| `X.reshape(st, "Ice", -0.1, n, "smaller")` | A part grows, shrinks, is worn away or gets another shape: [changes.md](changes.md) |
| `X.turn_into(st, "Gate", "#8C3B1E", n)` | A new colour or ready material spreads over a part: [changes.md](changes.md) |

## Ready things

Take one before you build your own. They stand on z = 0, in metres, with their details on. In `THINGS`: `("Giraffe", P.animal)`.
In `BUILD` and `SCENERY`: `P.house(st, "House", name, (1, 0, 0))`.

| Call | Gives |
| --- | --- |
| `P.animal` | `Dog`, `Cat`, `Horse`, `Zebra`, `Cow`, `Giraffe`, `Elephant`: the name says which, or `kind="cow"`. Another coat: `coat=`, `pattern=` |
| `P.person`, `P.door`, `P.house` | For a size comparison, or a setting. `P.house(..., size=(6, 5, 2.8))` is width, depth and height of the walls: door and windows fit any size, and `(6, 5, 5.6)` has two storeys |
| `P.mountain` | `top="#F7FBFF"` is snow. A volcano: `crater=0.2`, and `open_front=True` to look inside |
| `P.globe`, `P.moon`, `P.sun` | The Earth with its continents, `radius=`, `axis=True`; the Moon; a Sun that glows |
| `P.pin` | Marks a place |
| `P.gear(st, "Ring", "Crank", (0, -0.1, 0), teeth=32, pitch=0.06)` | A toothed wheel that faces us. `pitch` is from tooth to tooth: the same for all wheels on one chain. Its radius is `teeth * pitch / 6.283` |
| `P.pulley(st, "Pulley", name, (0, 0, 1), radius=0.3)` | A smooth wheel for a belt |
| `P.chain(st, "Chain", name, "Ring", "Sprocket", turns)` | A chain round two gears, or a belt round two pulleys, with the same y. `turns` of the first one, such as `2 * st.during(3)`. It turns both wheels and what carries them on the same axle, such as a crank, at the right speeds: no `st.spin` for those |
| `P.gears(st, ["Big", "Small"], turns)` | Two or more `P.gear` whose teeth meet: each turns the next one the other way, at the right speed. Same pitch and y. Their axles are the two radii and half a tooth apart; if not, the message says where to put them. No `turns` when a chain or other gears turn the first one already |
| `X.wire(st, "Cable", name, [(0, 0, 0), (0, 0, 2), (3, 0, 2)], 0.05, 2.0, f0)` | A wire or a pipe with round bends, and beads that run along it from frame `f0` to the end: electricity, water, blood. 0.05 is its radius, 2.0 the seconds for one bead. `beads=None`: the wire alone |
| `X.wind(st, "Wind", name, (0, -1, 2), (0, 1, 0), 4, 4, 3)` | Five arrows that glide along, again and again: wind, or a push over a whole width. The camera makes them thick enough to see. The point they blow towards, their direction, how wide and how high they cover, how far each one goes. `f1=st.step(1)[1]`: only in step 1. Seen from the side they show best |
| `st.sunlight("Sun", "Earth")` | Lights everything under `Earth` from where `Sun` is, wherever that moves. Call it last |
| `X.rays(st, "Light", (2, 0, 0), (0, 0, 0), 0.4, 0.6, parent=NAME)` | Light or heat: a soft beam with arrows, from one place to another, with its width at both ends. Beads (`X.flow`) are for things that flow |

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
st.spin("Wheel", 2 * st.during(n))                    # two turns, clockwise. Its mesh faces us: S.lathe(profile, axis="Y")
f0, f1 = st.step(n)                                   # beads along a path, to the end of the shot; NAME is the parent of the whole
X.flow(st, "Water", [(-1, 0, 2), (0, 0, 1)], 5, 2.4, 0.06, st.colour("#4AA3E8"), f0 + 8, parent=NAME)  # f1=f1: they leave with the step
```

The camera looks from -Y: x is right, y is away from you, z is up. To show something inside a block, put it on the
front face, half sunk in. Parts that belong together overlap by 0.02 or more.

What two moving parts share, such as a rod and the pin that pushes it, goes into `JOINTS`: the same point, once in the mesh of each. The check
follows it on every frame, and a joint that opens is a fault. A pin on a wheel is a child of the wheel. If it starts above the middle, it moves with
`x + R * np.sin(M.TAU * turns)`, `z + R * np.cos(M.TAU * turns)`.

Never type a frame number: steps change length with the voice. A part name has letters only; `Pin.1`, `Pin.2` for equal ones.

## Limits

- A step lasts 1.2 s, and 0.4 s more for each part it names, up to 25 s. The check says which line is too short or long.
- The picture is at least as wide as it is high, such as 1280x720 or 1080x1080.
- `layers`: five labels at most. Name the layers from the outside in, one in each step, and end with a step
  that names none: it shows the whole again with every label.
- A caption takes two lines at most; a label one to three words. `\n` breaks a label.
- A layer thinner than 2% of the whole, or a thing smaller than 3% of the largest, cannot be seen: the check says what to do.
- The camera comes as close as the words allow, by itself. Is a thing still small? Then the whole is too wide or too high for it: leave out empty ground, or use `CLOSE`.

## `check` in a row of `facts.json`

Leave it out: a row with a `number` is then checked by itself; any other row you compare with its page by eye, on one
sheet for each shot. Otherwise:

| Write | Proves |
| --- | --- |
| `"plain"` | Nothing: a title. It needs only `words` |
| `"note"` | Nothing: what differs from life. It needs `shown`, `note` and, if the screen says it, `words`; no source. One that names a part, such as `Crust not to scale`, leaves the close views of the other parts |
| `"order"` | The parts lie in the order you listed them (layers, exploded, sizes) |
| `"together"`, `"returns"` | It closes again (exploded); the cycle ends as it began (process) |
| `{"kind": "count", "match": "Pin.*", "equals": 5, "step": 2}` | How many there are |
| `{"kind": "moves", "object": "Piston", "way": [0, 0, 1], "step": 3}` | It moves up in that step |
| `{"kind": "sequence", "names": ["Key", "Bolt"]}` | The first begins before the second |

`step` stands for the frames of that step. All kinds: `check-3d`'s [facts.md](../../check-3d/references/facts.md).

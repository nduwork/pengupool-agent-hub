# Scene library

For a scene written by hand. With a template, read [templates.md](templates.md) instead: the camera, the labels and
`checks.json` are made there by code.

A scene is one file, `scene.py`, with `build(mute) -> Stage`. The Stage is plain data, so
`preflight.py` checks it before anything is built; `to_blender.py` then builds it with `looks.py`
and `eyes.py` and stops if Blender holds any part elsewhere than the checks saw it. Both commands are in
[stack.md](stack.md). In `scene.py`, import the library by plain name: `import shapes as S`.

Write `build_scene.py` by hand against `looks.py` only for what a Stage cannot hold: armatures,
simulation, painted textures, node effects. `check-3d` works on either.

**Axes.** X right, Y away from the camera, Z up, metres. The camera looks roughly along +Y. Characters
face -Y; vehicles and animals travel along their own +X. Angles are radians, in the order Y, X, Z.

## `stage.py`: the scene

| Call | For |
| --- | --- |
| `Stage(first, last, fps, size, look)` | Frame range and output. `st.frames` is the array every motion uses |
| `st.paint(name, "#hex", rough, glow, flat, shell)` | A paint. `shell` 0..1 is see-through |
| `st.ground(paint, wall)` | Floor that curves up into a wall |
| `st.add(name, mesh, paint, parent, at, turn, keys, patch, role)` | A part. No mesh: a pivot. Name pairs `X.L` and `X.R` |
| `st.eye(name, parent, at, size, lid, gaze, blink, turn, tilt)` | An eye |
| `st.move(name, x=, rz=, sz=, ...)` | Motion: one number, or one per frame |
| `st.key(name, key, values)`, `st.talk([(part, key)], curve)` | Shape keys; `talk` is the only way in for the voice |
| `st.place(name, at, turn)`, `st.path(name)` | World positions, whatever the parent does |
| `st.carry(thing, hand, f0, f1)` | Pick up, hold, put down |
| `st.fit(names, side, above, margin, pan)`, `st.camera(at, aim, lens, focus)` | A camera that holds the subject |

## `shapes.py`: parts

- **Bodies that flow together**: `ellipsoid`, `capsule`, `box`, `cylinder`, joined by `union(..., k=)`
  where `k` is the width of the blend, mirrored by `both_sides`, carved by `cut`, meshed once by
  `skin(f, lo, hi, cell)`. One skin has no seams and cannot come apart.
- **Simple solids**: `ball`, `limb` (hangs from its own pivot), `block`, `lathe`, `tube`, `prism` (a flat plate of any outline), `strip`, `join`.
  `bend` rounds off the corners of a path for `tube`.
- **Drawn on a body**: `patch(f, centre, out, {"": rest, "open": shape})` with `oval` and `dot`.
- `cell` sets the detail: about 1/40 of the part. Use smaller cells for thin or visible edges.

## `motion.py`: values per frame

`track` (keys with rests), `act` (wind-up, move, settle), `sway`, `blinks`, `fall`, `hop`, `squash` with
`keep_volume`, `drive` and `along` (a path), `roll` (wheels), `gait` (steps that cannot slide), `flap`,
`mouth` (loudness of a voice file).

## `characters.py`: a presenter

`blob(st, name, at, turn, voice=, gaze=)` stands, blinks, sways and talks; `wave(st, name, side, curve)`
raises an arm; `face(...)` puts the same talking face on any body. Speaking moves only the mouth.

## `places.py`: where it happens

`outdoors`, `indoors`, `space`, `underwater` set the floor, the background and its colours. Things to put in them:
`cloud`, `tree` (`kind="round"` or `"pine"`), `bush`, `rock`, `table`, `stand`.

## `parts.py`: ready things

`animal`, `person`, `door`, `house`, `mountain`, `gear`, `pulley`, `chain`, with their details on: [templates.md](templates.md#ready-things). For your own:
`rough` makes a surface uneven, `painted` lays a second colour on it (`stripes`, `patches`, `tiles`), `curve` smooths a path for `tube`.

## `voice_draft.py`: a placeholder voice

Turns `lines.json` into `voice.wav` and `voice.json`: the shot's length, the frame of every *starred* word
and the mouth curve. Read all three in `scene.py`, never type them. It uses the system voices of macOS, whose
licence covers personal, non-commercial use only: a published video needs the real voice, put through
the same `voice_draft.write`.

## `shot.py` and `templates.py`: finished shots

What the templates of `explain-3d` call. How to fill them: [templates.md](templates.md). For a new kind of shot, take
`Shot(__file__, steps, place)`: `st.put(name, on, tall)` sets a thing on another, `st.subject(names)` frames it,
`st.label(part, words, step)` finds a free spot, `st.arrow(a, b, step)` goes from one to the other, `st.finish()` ends it.

## `explain.py`: showing an idea

`layers`, `explode`, `flow`, `wire`, `wind`, `arrow`, `appear`, `focus`, `to_scale`, `zoom`, `label`. Use them through the
`explain-3d` skill.

## Order of work

1. Parts at rest; preflight; four views. 2. Contacts and paths. 3. Main motion. 4. Face and small motion.
5. Camera, then labels. 6. Preflight again, build, stills, `check-3d`.

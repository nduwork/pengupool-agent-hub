# Scene library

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
- **Simple solids**: `ball`, `limb` (hangs from its own pivot), `block`, `lathe`, `tube`, `prism`, `strip`, `join`.
- **Drawn on a body**: `patch(f, centre, out, {"": rest, "open": shape})` with `oval` and `dot`.
- `cell` sets the detail: about 1/40 of the part. Use smaller cells for thin or visible edges.

## `motion.py`: values per frame

`track` (keys with rests), `act` (wind-up, move, settle), `sway`, `blinks`, `fall`, `hop`, `squash` with
`keep_volume`, `drive` and `along` (a path), `roll` (wheels), `gait` (steps that cannot slide), `flap`,
`mouth` (loudness of a voice file).

## `explain.py`: showing an idea

`layers`, `explode`, `flow`, `arrow`, `appear`, `focus`, `to_scale`, `zoom`, `label`. Use them through the
`explain-3d` skill.

## Order of work

1. Parts at rest; preflight; four views. 2. Contacts and paths. 3. Main motion. 4. Face and small motion.
5. Camera, then labels. 6. Preflight again, build, stills, `check-3d`.

---
name: check-3d
description: Checks a 3D animation for broken physics, body movement while talking and rude-looking gestures before anyone sees it. Use on every still, preview and final.
triggers:
  - check the animation
  - physics check
  - review before showing
---

# Check before showing

First the exact rules by script, then a fresh reviewer on the frames. Reading the scene runs the
engine, so `build-3d`'s `references/stack.md` decides where it may run and what `<blender>` is.

## 1. Exact rules: may block

Each shot has a `checks.json` from `plan-3d`; the format is in
[references/checks.md](references/checks.md). Sample the scene, then judge it. When anyone talks,
sample a second scene built without the voice; the two samples can run at the same time.

```bash
<blender> -b -Y <scene>.blend --python-exit-code 3 -P <skill folder>/scripts/read_scene.py -- <checks.json> <scratch>/samples.json
<blender> -b -Y <scene-muted>.blend --python-exit-code 3 -P <skill folder>/scripts/read_scene.py -- <checks.json> <scratch>/muted.json
python3 <skill folder>/scripts/physics.py <checks.json> <scratch>/samples.json --muted <scratch>/muted.json
```

1. **Resting.** The lowest point of a resting object is at the height of its support.
2. **Wheels.** Wheel rotation times radius equals distance travelled, summed over the shot.
3. **Facing.** A vehicle moves along its forward axis, or backwards where reversing is declared.
4. **Falling.** A falling object keeps falling on every frame until contact, and lands at the
   declared height on the declared frame.
5. **Liquid.** Declared liquid moves in its declared direction.
6. **Talking.** Nothing but the declared face controls differs between the voiced and muted scenes.
7. **Attached.** Each attached part keeps its offset from what carries it.
8. **Passing through.** The surfaces of two solids do not cross unless the pair may touch.
9. **Inside.** No solid is wholly inside another: rule 8 cannot see that. When the outer mesh has
   holes this is an estimate and only warns.

Exit 0: no rule broke. Exit 1: a rule broke. Exit 2: a declaration or sample is missing. Exit 2 is
not a pass: fix the declaration in `plan-3d` or the object name in `build-3d`.

Rule 6 compares transforms, bones and shape keys. It cannot see a modifier or material that follows
the voice; look for those by eye.

## 2. Fresh reviewer: only warns

When no exact rule broke, render the shot's frames with the frame-range command in `stack.md` (a small
frame size is enough) and make strips: every sixth frame, 24 to a sheet.

```bash
ffmpeg -start_number <first> -i <scratch>/frames/%05d.png \
  -vf "select='not(mod(n,6))',scale=320:-1,tile=6x4" -fps_mode vfr <scratch>/strip-%02d.png
```

Give them to a reviewer who did not build the scene: a sub-agent if your agent can, otherwise ask
your parent for a member. The reviewer gets the strips, `shots.md` and this list, not the builder's
notes, and names the frame for each finding:

10. An object looks unsupported, or its weight, speed or bounce looks wrong.
11. The sway looks fast or large, or the face looks detached from the head.
12. A hand pose could read as rude from the camera, at full size or as a thumbnail. Replace it with
    a non-hand symbol instead of arguing the case.
13. A pose, joint or face reads as broken, or a side looks flat or unfinished.

Fix what you agree with. After two rounds without progress, stop and report what is still weak.

## Verdict

- **FAIL**: exit 1 or 2. Go to `build-3d` with the rule, shot and frame, or to `plan-3d` for a
  missing declaration. Do not show the work.
- **WARN**: no exact rule broke, but the script or the reviewer warned. The work may be shown, with
  each warning and its frame beside it. The owner judges by eye.
- **PASS**: nothing fired.

After PASS or WARN: stills go to the approver the plan names; approved stills go to `export-3d`;
the exported video comes back here once for section 2, then is delivered.

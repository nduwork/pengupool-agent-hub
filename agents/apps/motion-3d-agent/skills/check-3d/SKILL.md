---
name: check-3d
description: Checks a 3D animation for broken physics, body movement while talking and rude-looking gestures before anyone sees it. Use on every still, preview and final.
triggers:
  - check the animation
  - physics check
  - review before showing
---

# Check before showing

Measure in the scene, on every frame of the shot, against the declarations in `shots.md`. Then look
at the frames. Write one line per rule and shot in the check report: rule, frame, measured value,
result.

## Exact rules: may block

Apply a rule only where the plan declared its values. A missing declaration goes back to `plan-3d`;
it is not a pass.

1. **Resting objects.** The lowest point of an object declared at rest is at the ground height.
2. **Wheels.** Distance travelled equals wheel rotation in radians times radius, on every declared
   no-slip frame.
3. **Facing.** A moving vehicle's velocity points along its forward axis, unless the shot declares
   reversing.
4. **Liquid.** Declared liquid moves in its declared direction.
5. **Talking.** Evaluate the shot with the voice drive on and off. Every control and object outside
   the declared face controls has the same transform in both.
6. **Attached parts.** Each attached part keeps its offset from the bone or object that carries it.
7. **Passing through.** Meshes of a pair not declared to touch do not intersect, measured on the
   mesh surface, not on bounding boxes.

## Heuristics: only warn

8. Bounding boxes overlap, or an object with no declared support looks unsupported.
9. Weight, speed or a bounce looks wrong; the sway looks fast or large.
10. A hand pose could read as rude from the camera, at full size or as a thumbnail. Show the
    frame. Replace the gesture with a non-hand symbol instead of arguing the case.
11. A pose or face reads as broken in a still.

## Verdict

- **FAIL**: an exact rule broke. Go to `build-3d` with the rule number, shot and frame. Do not
  show the work.
- **WARN**: only heuristics fired. The work may be shown, with each warning and its frame beside it.
- **PASS**: nothing fired.

After PASS or WARN: stills go to the approver the plan names; approved stills go to `export-3d`;
the exported video comes back here once for a look at its frames, then is delivered.

---
name: build-3d
description: Builds or fixes the 3D scene, rig and animation from code, with stills reviewed before any full render. Use after plan-3d passes, or when check-3d names a defect.
triggers:
  - build the 3D scene
  - rig a character
  - fix the animation
---

# Build the scene

Use the one stack the plan named. Its commands and limits are in
[references/stack.md](references/stack.md).

1. Build the scene from a script kept in the project folder, so a fix is an edit and a re-run.
2. A frame's picture depends only on its frame number. Seed every random value. Bake or cache every
   simulation before rendering: parallel workers render frames out of order.
3. Set every key pose, contact and speed as a number in the script. Keep names from `shots.md` on
   the objects, so the check can find them.
4. **Talking.** Drive only the face controls (jaw, lips, cheeks, brows, eyes) from the voice. Never
   connect the voice to the head, body, limbs or root.
5. **Idle sway.** One slow, small loop on the body root, with its own fixed period. Attach hats,
   glasses, bags and other parts to the rig so they move with it.
6. **Vehicles.** Travel along the forward axis. Set wheel rotation from distance divided by radius,
   never by hand.
7. **Signals.** Use a tick, star, light or sign, not a hand gesture.
8. Render one still per shot at its main pose, plus the first frame and every contact. Look at each
   one and fix what is wrong before any preview.

## Verdict

- **PASS**: the script rebuilds the scene from nothing and you looked at every still. Go to
  `check-3d` with the scene, the stills and `shots.md`.
- **FAIL**: name the shot and frame, fix it, and render that still again.

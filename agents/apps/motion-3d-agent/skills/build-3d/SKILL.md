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
[references/stack.md](references/stack.md), and its look in
[references/look.md](references/look.md).

Write the scene with the library in [references/library.md](references/library.md), starting from the
nearest example in `explain-3d`'s `examples/`. When none is near, work through
[references/new-subject.md](references/new-subject.md) first.

1. Build the scene from a script kept in the project folder, so a fix is an edit and a re-run.
2. A frame's picture depends only on its frame number. Seed every random value. Bake or cache every
   simulation before rendering: parallel workers render frames out of order. Prefer motion computed
   from the frame number (a fall, a roll, a swing) to the engine's physics solver.
3. Set every key pose, contact and speed as a number in the script. Keep names from `shots.md` on
   the objects, so the check can find them.
4. **Parts.** Parent every face part (eyes, brows, mouth, teeth) to the character's root, directly
   or through its head. Join and skin only the parts that bend; keep the rest rigid.
5. **Four views first.** Before animating anything, run the four-view command in `stack.md` on every
   subject: characters, vehicles and the object being explained. Look at all four sides and fix flat,
   missing or unfinished ones.
6. **Talking.** Drive only the face controls (jaw, lips, cheeks, brows, eyes) from the voice. Never
   connect the voice to the head, body, limbs or root.
7. **Idle sway.** One slow, small loop on the body root, with its own fixed period. Attach hats,
   glasses, bags and other parts to the rig so they move with it.
8. **Vehicles.** Travel along the forward axis. Set wheel rotation from distance divided by radius,
   never by hand.
9. **Signals.** Use a tick, star, light or sign, not a hand gesture.
10. **Preflight.** Run the preflight command in `stack.md` after every change. It judges build faults,
    framing, labels, contacts and facts before anything is built. Fix every FAIL; explain every WARN.
11. Render one still per shot at its main pose, plus the first frame, every contact, the mouth
    fully open, each face control at both ends, a blink both half shut and shut, and the middle of
    every fade and label. Look at each one and fix what is wrong before any preview.

## Verdict

- **PASS**: preflight shows no FAIL, the script rebuilds the scene from nothing, with and without the
  voice, and you looked at the four views and every still. Go to `check-3d` with both scenes, the stills, `shots.md` and
  each shot's `checks.json`.
- **FAIL**: name the shot and frame, fix it, and render that still again.

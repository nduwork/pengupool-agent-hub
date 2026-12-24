---
name: plan-3d
description: Fixes the brief, shot list and 3D stack for one cartoon animation before anything is built. Use first for every 3D animation request.
triggers:
  - 3D animation
  - 3D cartoon
  - animate a 3D character
---

# Plan a 3D animation

1. Fill every input below from the assignment. Ask once, in one message, for what is missing.
   Never default one.

| Input | Meaning |
| --- | --- |
| Goal | What the viewer knows or feels afterwards, in one sentence |
| Story | The approved script or beats |
| Output | Width, height, fps, length in seconds |
| Look | Palette as hex, materials, reference pictures |
| Voice | The finished voice file, or "none" |
| Stack | The engine and its version, from the assignment or `build-3d`'s `references/stack.md` |
| Approval | Who approves stills: the owner, or the team against written rules |
| Paths | Project folder, scratch folder, finished video |

2. Name one stack. If none fits or it is not installed, stop and say what is missing.
3. Write `shots.md`: per shot, the frame range, one main action, the camera and the transition.
   With a voice, time the shots to the finished voice file.
4. Declare what `check-3d` will measure, per shot: the ground height, objects that rest on it,
   pairs that may touch, each vehicle's forward axis and wheel radius, which way each liquid
   flows, each talking character's face controls, and the tolerance for each measure.

## Verdict

- **PASS**: every input is filled, one stack is named, and every shot has its declarations. Go to
  `build-3d` with the brief and `shots.md`.
- **FAIL**: name what is missing and stop.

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
| Facts | For a video that explains: each claim with its source, from `explain-3d` |
| Voice | The finished voice file, or "none" |
| Stack | The engine and its version, from the assignment or `build-3d`'s `references/stack.md` |
| Approval | Who approves stills: the owner, or the team against written rules |
| Paths | Project folder, scratch folder, finished video |

2. Name one stack, by the table in that file. If none fits or it is not installed, stop and say
   what is missing.
3. When the video explains something, follow steps 1 to 4 of `explain-3d` now, then return here.
4. Write `shots.md`: per shot, the frame range, one main action, the camera and the transition.
   With a voice, time the shots to the finished voice file.
5. Write one `checks.json` per shot, in the format of `check-3d`'s `references/checks.md`: what holds
   each thing up, what rolls, falls, pours, talks, is attached, is solid and may touch, and the
   tolerances. Add feet, joints, whole subjects and framing from its `references/contacts.md`, and every
   fact the picture claims from its `references/facts.md`.

## Verdict

- **PASS**: every input is filled, one stack is named, and every shot has its `checks.json`. Go to
  `build-3d` with the brief, `shots.md` and those files.
- **FAIL**: name what is missing and stop.

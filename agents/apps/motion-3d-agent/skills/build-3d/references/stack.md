# Stack

A part marked UNTESTED has not been run by this helper yet. Check its first result by eye, and do
not report it as working before it has run.

## Pick one

| Stack | Use when |
| --- | --- |
| Blender 5.2 LTS, scripted | The default for this helper |
| three.js in `motion-video-agent`'s `render.mjs` | Simple rigid characters only, and Blender is not installed or may not run here |

If neither fits, stop and say what is missing. Do not mix them in one video.

## Blender

| Part | Choice |
| --- | --- |
| Version | 5.2 LTS. Another version means re-checking every command here |
| Driving it | A script run with `blender -b`. No live connection to an open Blender |
| Isolation for generated scene code | See "Where scene code may run" below |
| Renderer | EEVEE; Cycles for the look `real`. Both need a GPU. Pass `-P scripts/use_gpu.py` when you render a `real` scene by hand; the first picture on a machine can take minutes |
| Cartoon look | The `round` preset in [look.md](look.md), unless the brief asks for `ink` |
| Characters | Built from code: few smooth parts on one root |
| Rig | One root empty, or a small armature. A full rig only for a character that walks |
| Face | Shape keys: mouth open, blink, brows, smile |
| Mouth | The loudness curve below |
| Frames | PNG, five-digit absolute frame numbers |

## Where scene code may run

- **Directly on the Mac**, only when all of this holds: the owner has approved direct runs, the agent
  wrote the script itself, and it runs through `scripts/blender_sandbox.sh`. The wrapper blocks the
  network and other programs, and allows writes only in the work folder, which must lie in a temp folder, and in
  Blender's own cache folder. It does not limit reading: a scene can read every file that the user can read.
- **Otherwise** in a VM or container. If there is none, stop and say so.
- Never run a downloaded scene, add-on or script directly, sandbox or not.
- Never loosen `scripts/blender.sb` to make a scene work. Report the error instead.

`movie.py` runs the probe itself before the first check of a movie, and stops if it fails. Only for an engine that
`movie.py` does not cover, run it yourself once per session, and continue only on `PROBE PASSED`:

```bash
<skill folder>/scripts/blender_sandbox.sh <scratch> --probe
```

## Commands

`movie.py` of `plan-3d` runs all of these for you, in order, with the right folders. They are listed for a repair of
the helper, or for an engine it does not cover.

`<scratch>` is a folder inside a temp folder; scenes and frames go there. `<blender>` in every skill
means `<skill folder>/scripts/blender_sandbox.sh <scratch>` for a direct run, or the Blender program
in a VM or container. Set `BLENDER` when Blender is not in the Applications folder. Keep the options
in this order: Blender applies them left to right. Give `-o` an absolute path. `-Y` stops scripts
stored inside the file from running.

```bash
# preflight: judge scene.py against checks.json. Exit 0 pass, 1 a rule broke, 2 bad input, 3 scene.py failed
<blender> -b --factory-startup --python-exit-code 3 -P <skill folder>/scripts/preflight.py -- <project>/scene.py <project>/checks.json
# build the scene; the second run leaves the voice out, for check-3d rule 6, and is needed only if someone talks
<blender> -b --factory-startup --python-exit-code 3 -P <skill folder>/scripts/to_blender.py -- <project>/scene.py --out <scratch>/<scene>.blend
<blender> -b --factory-startup --python-exit-code 3 -P <skill folder>/scripts/to_blender.py -- <project>/scene.py --out <scratch>/<scene-muted>.blend --mute
# four views of each subject, by the name of its root object, and one sheet: views.png
<blender> -b -Y <scene>.blend --python-exit-code 3 -P <skill folder>/scripts/views.py -- <scratch>/views <Subject> <Subject>
# still of one frame; a list such as 1,90,150 also works
<blender> -b -Y <scene>.blend -o <scratch>/stills/##### -F PNG -x 1 -f <frame>
# PNG frames for one block
<blender> -b -Y <scene>.blend -o <scratch>/frames/##### -F PNG -x 1 -s <first> -e <last> -a
```

A subject is taken to face -Y before its root turns; for another side add `--front=+X`, or one per
subject, such as `--front=-Y,+X`.

`scene.py` is yours to write per video, with [library.md](library.md). A scene the library cannot hold
gets a `build_scene.py` instead: it takes the place of `to_blender.py -- <project>/scene.py`, must accept
`--out` and `--mute`, and has no preflight.

**Workers.** `movie.py` picks 1 to 3 processes from the processors and the memory: they share one GPU. To compare two
renders of a frame, compare the decoded pixels: the PNG files differ in their stored time. In the
`round` look the pixels may also differ by rounding from run to run, too little to see: compare with a
tolerance.

## Mouth from loudness

1. Measure the voice's loudness (RMS) once per video frame.
2. Scale it to 0..1 between the voice's quiet floor and its loud level. Below the floor the mouth
   is shut.
3. Smooth it lightly: open fast, close slower, so the mouth does not flicker.
4. Key the mouth-open shape key with that value on each frame. Nothing else reads the curve.

## three.js fallback (UNTESTED)

Follow the render contract in `motion-video-agent`'s `motion-video` skill, with three.js pinned to an
exact version, a toon material and `--gpu`. Morph targets take the place of shape keys. Its scene
must also write the samples `check-3d` judges, in the format of `check-3d`'s `references/checks.md`.
Without them the exact rules are not checked and the video is not ready.

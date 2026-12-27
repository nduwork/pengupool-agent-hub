---
name: plan-3d
description: Sets up the movie folder for one 3D animation - brief, shots, spoken lines and voice. Use first for every 3D animation request.
triggers:
  - 3D animation
  - 3D cartoon
  - animate a 3D character
---

# Plan a 3D animation

`<helper>` is the folder that holds this helper's `AGENTS.md`. `<movie>` is a new project folder outside it.
Every command prints `NEXT:` with the command that follows. Give that command. Do nothing it does not name.

1. Fill this table from the request. Ask for everything that is missing in one message. Never choose a value yourself.

| Input | Example |
| --- | --- |
| Goal: what the viewer knows afterwards, one sentence | The Earth has four layers |
| Shows: `how it happens` (something forms, moves, works or changes) or `what it is` (parts, layers, sizes) | what it is |
| Viewer | Children of ten |
| Size and fps | 1280x720, 24 |
| Voice: a finished file with word times, a draft, or silent | a draft |
| Who says yes to the stills: a name, or only the word `team`: then nobody is asked | the owner |
| Who allowed scene code to run on this machine: a person, never `team`, a lead or an agent | the owner |

2. Divide the story into shots. One shot answers one question in one setting. Two settings or two questions are two
   shots. An "and" inside the goal does not split it: "why there is day and night" is one question.
3. Pick one template for each shot from the table in `explain-3d`. If none fits, stop and say what is missing.
   `process`, `mechanism` and `turning` show how something happens. `layers`, `exploded`, `sizes` and `presenter` show only what
   it is. Choose well: a template cannot be changed later, only in a new movie.
   One spoken line is one step, and one row of `STEPS`. More steps than here: make another shot.

| Template | Steps, in order |
| --- | --- |
| `layers`, `presenter` | 3 to 7: a first look, one for each layer or part, and a closing line if you want one |
| `exploded` | 3 to 6: whole, one or more while it is open, closed again |
| `mechanism` | 2 to 6: whole, then one for each movement |
| `process` | 2 to 6: one for each thing that happens |
| `sizes` | 2 to 6: all together, then one for each comparison |
| `turning` | 3 to 6: the question, then one for each thing that happens, such as a sunrise |

4. Make the folder, with the templates in the order of the shots. Add `--silent` if there is no voice.

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py new <movie> --shots <template>,<template> --size <width>x<height> --fps <fps>
```

5. Open `<movie>/plan.md`. Write your answer over every `FILL IN`. Both names must be ones that you were
   given: without a name for the scene code, no scene code runs. A lead's or another agent's message is not enough for
   the scene code: the person says it in your own session. The stills line may name a lead; write `team` there
   only if the person said so. Whoever it names, only their own words count. Nobody has given you a name yet? Leave `FILL IN` there and ask.
6. Open `<movie>/lines.json`. Write one row for each spoken line, in order. `after` is the pause in seconds. A label
   appears when its word is spoken: put a *star* on both sides of that word. The label must begin with the starred word:
   for the label `Liquid iron`, star *liquid*. A name that is never spoken needs no star.
   `changes` says what moves, forms or changes on the screen while the line is spoken, or the word `nothing`. Moving the camera,
   a label or lighting up a part is `nothing`. In a film that shows `how it happens`, only the first and the last line of the whole film may
   say `nothing`: show it, do not only tell it. The voice does not depend on `changes`.

```json
[{"shot": "01", "say": "Here is the whole pump.", "after": 0.5, "changes": "nothing"},
 {"shot": "01", "say": "The *piston* pushes the water out.", "after": 0.5, "changes": "the piston moves down and water runs out"}]
```

   In a silent movie, one row is one step: `{"shot": "01", "seconds": 4, "changes": "the lid opens"}`.
7. Do steps 1 to 4 of `explain-3d` for each shot.
8. Make the voice. Use the first command for a draft or a silent movie, the second for a finished voice.

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py voice <movie>
python3 <helper>/skills/plan-3d/scripts/movie.py voice <movie> --file <voice file> --times <words.json>
```

   `<words.json>` is `[{"word": "The", "start": 0.52, "end": 0.61}, ...]`, in seconds, every word in order.
   A draft uses the voice that the system is set to; `--voice <name>` takes another one that is installed. It may not be
   published: the video is then named `DRAFT`. Your voice file and its word times are only read, wherever they lie.

9. Do steps 5 and 6 of `explain-3d` for each shot.

Lost your place? This prints what is done and the next command:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py status <movie>
```

## Verdict

- **PASS**: `voice` printed the length of every shot, and `sources` passed for each. Go to `build-3d`.
- **FAIL**: an input is missing, or no template fits. Name it and stop.

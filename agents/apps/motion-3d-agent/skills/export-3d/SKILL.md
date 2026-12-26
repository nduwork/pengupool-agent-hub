---
name: export-3d
description: Gets the stills approved, renders every shot and joins them into one video under 50 MB. Use after check-3d passes for every shot.
triggers:
  - render the animation
  - export the video
  - video under 50 MB
---

# Render and export

1. Ask for the next command:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py status <movie>
```

2. If it asks for approval, send the still sheets to the one it names. Wait for their answer. Only their own words count, not what somebody
   says about them. Write them down, after the whole name as it stands in `plan.md`:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py approve <movie> "<name>: <their words>"
```

3. Render each shot. `NOT FINISHED` means that it is still working: the same command waits for its result.

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py render <movie> <shot>
```

4. Answer the questions about the rendered pictures, as in steps 2 to 6 of `check-3d`.
5. Settle every warning that is still open, as in `check-3d`.
6. Export. The script joins the shots, lays the voice under them and keeps the file under 50 MB, or writes nothing.

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py export <movie>
```

7. Send three things: the path of the video, its size in bytes, and the `.md` report beside it. Say whether the name
   holds `DRAFT`, and that nobody has listened to the video yet.

A new voice, line or scene makes the older steps open again. `status` says which. Only the changed shots are done again.

## Never

- Encode, cut or copy a video in another way.
- Rename a `DRAFT` file.
- Write an approval that you did not get.

## Verdict

- **PASS**: `export` printed the path and the bytes. Send them.
- **FAIL**: a command says REFUSED. Do what its `NEXT:` line says. If it says to report, report.

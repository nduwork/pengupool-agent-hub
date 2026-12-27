---
name: build-3d
description: Fills the marked parts of a shot's scene.py and repairs it until every rule passes. Use after the voice is made, or when a check or a picture shows a fault.
triggers:
  - build the 3D scene
  - fix the animation
  - repair a fault
---

# Build the scene

Do this for one shot at a time.

1. Open `<movie>/shots/<shot>/scene.py`.
2. Find the marked parts. Each begins with `# CHANGE <NAME>:` and ends with `# END`. The text after the name says what
   to write.
3. Change only the lines between those two. Leave every other line as it is: the check refuses the file otherwise.
4. Write one step for each spoken line of this shot in `lines.json`, in the same order. Replace every example value: none
   of the example may stay.
5. Read [references/templates.md](references/templates.md): what each part takes. This prints every call with its values. Do
   not invent one, and do not add an import:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py calls
```

6. Check the shot:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py check <movie> <shot>
```

   A part that grows, wears away, melts, rusts, ripens or gets a coat: copy an example of [references/changes.md](references/changes.md).

7. Exit 5 or `NOT FINISHED`: it is still working. The same command waits for its result.
8. `FAIL` or `BAD INPUT`: read its `change:` line. Make that one change at the place in `where:`. Go to step 6.
9. `passed`: do what `NEXT:` says. It checks every shot first, then asks for a second look at the plan, then for the stills: `check-3d`. The warnings are settled there; correct one now if its `change:` line is easy.

Repair one fault at a time, the first one printed first. One change often removes several.

## Stop rule

After 3 failed repairs of the same fault, `check` refuses to go on. Then:

1. Report the shot, the whole fault as printed, and the three changes you tried.
2. Wait for the answer. Do not try a fourth change.
3. Give the command it printed, with the answer you got.

**Only a FAIL or BAD INPUT can end the work. A warning never does: correct it, or accept it with a reason.**

Also stop when the `change:` line of a FAIL or of BAD INPUT, or a `NEXT:` line, says `stop and report`. Do not work around it.

## Never

- Change `movie.json`, or a file of this helper.
- Raise a tolerance, or change a fact, to make a rule pass.
- Run `scene.py` or Blender yourself: `movie.py` runs them inside the sandbox.

## Verdict

- **PASS**: `check` printed `passed`. Do what `NEXT:` says; go to `check-3d` when every shot is checked.
- **FAIL**: the stop rule holds. Report and wait.

A scene written by hand, without a template: [references/library.md](references/library.md). What the look may be, and why: [references/look.md](references/look.md). A subject no template has:
[references/new-subject.md](references/new-subject.md). What `movie.py` runs: [references/stack.md](references/stack.md).

---
name: check-3d
description: Renders stills of a checked shot, asks yes-or-no questions about them, and settles every warning. Use after build-3d passes and before anyone sees the work.
triggers:
  - check the animation
  - physics check
  - review before showing
---

# Look at the pictures

Do this for one shot at a time. The rules that a script can decide have passed already:
[references/faults.md](references/faults.md) lists them. Only when a fault names a key of `checks.json` that you do not know:
[references/checks.md](references/checks.md) has the format, [references/contacts.md](references/contacts.md) the lists for contacts,
feet and joints, and [references/facts.md](references/facts.md) what `check` in a row of `facts.json` can prove.

1. Is every shot checked, and did `NEXT:` ask for the second look at the plan (below)? Then make the stills:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py stills <movie> <shot>
```

   Other work needs the machine too? Add `--workers 1` each time you start `check`, `stills` or `render`: one Blender process at a
   time. The printed `NEXT:` commands leave it out.

2. Get the next sheet and its questions:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py look <movie>
```

3. Open the picture it names. Read the four digits in the yellow bar.
4. Answer each question from the picture, one by one, with `yes` or `no`. Behind each question stands which answer
   means a fault: `yes` for "Is a part cut off?", `no` for "Can you read the label?". When you see a fault, add the
   frame number above that picture: `yes@120` or `no@120`. Not sure is a fault: answer as if you saw it.
5. Give your answers in the order of the questions, with commas and no spaces:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py look <movie> <sheet> <code> no,no,yes@120
```

   Some questions of the facts sheet also take `voice`: see below. A sheet whose picture is as before asks only what is new.
6. Repeat steps 2 to 5 until it says that every sheet is answered.
7. A fault you saw is printed with an id and a `change:` line. Go to `build-3d`, make the change, then begin here again.

## Warnings

**Only a FAIL or BAD INPUT can end the work. A warning never does: correct it, or accept it with a reason.** Do one of the two for each, before the video
can be exported:

- **Correct it**: make the change in its `change:` line and check again. It is gone from the next check.
- **Accept it**, when it is right as it is, or when you cannot change it and the picture is still clear. Say what you
  compared or why it is meant:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py answer <movie> <id> "<reason, one sentence>"
```

The owner reads every reason in the report.

One question is about the whole film: do the shots together show everything that the goal and the request ask for? Read
the request again. If something is missing, correct it now, before a shot is rendered. If not, answer with the shot that shows each thing.

The sheet `<shot>-facts-1` lists the facts that no number can decide. Open the page of each row, then answer `yes` only
when the page and the picture both say it, and `voice` when the page says it but the picture does not show it. These go into the report as one list.

## A second look by a stronger model

`NEXT:` asks for it twice: for the plan, before the first stills, and for the stills, before they are approved. `advise` writes a small package and
prints the one sentence to give away:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py advise <movie> plan
```

1. Ask a fresh helper on the strongest model you have. Give it that sentence only, never your conversation.
2. No stronger model, or no helpers: send the sentence to your team lead or the owner. Nobody can, or no answer came when you have nothing
   else left to do: write down `nobody` as printed, and go on.
3. Write down what they really said: `go`, or at most 3 things to fix.
4. Correct each thing. If you do not agree, keep it. Say which with `--did`, as printed: the report shows both.
5. You changed something: `NEXT:` asks once more, and never a third time.

It is advice. It stops no stage, and it is not the approval of the stills.

## Verdict

- **PASS**: `status` shows `look done` for every shot, and no warning is open. Go to `export-3d`.
- **FAIL**: you saw a fault. Go to `build-3d` with its id. After 3 failed repairs of the same one, report it.

---
name: explain-3d
description: Chooses the template for each shot and writes its fact sheet with sources and quotes. Use for encyclopedia, how-it-works and concept videos, right after plan-3d.
triggers:
  - explain how it works
  - encyclopedia video
  - cutaway
  - show the inside
---

# Explain an idea in 3D

What is explained must be right. A character beside it may be as cartoonish as you like.

## Pick a template

| The viewer should grasp | Template |
| --- | --- |
| What is inside, in layers | `layers` |
| The same, told by a character | `presenter` |
| Which parts there are and how they fit | `exploded` |
| How a mechanism works | `mechanism` |
| What happens in which order, or a cycle | `process` |
| How big things are beside each other | `sizes` |
| What spins or goes round something: day and night, moon phases, orbits, seasons, an eclipse of the Moon. Bodies in the light of a Sun; parts that drive each other, such as gears, are `mechanism` | `turning` |

For a realistic look, give the parts ready materials, in every template but `presenter` and `turning`: "Which material?" in [templates.md](../build-3d/references/templates.md).

A thing that changes while we watch, such as one that grows, melts, wears away, rusts or ripens: `process`, with an example of [changes.md](../build-3d/references/changes.md).

A template that `new` does not know is not ready: take another row that fits, or stop and report. More about each way of showing: [references/techniques.md](references/techniques.md).

## Write the fact sheet: `<movie>/shots/<shot>/facts.json`

`new` put an example about another subject into `facts.json` and into the marked parts of `scene.py`. Write over all of it.

1. List every claim of the shot: each number, order, direction and size, each label, and what the picture shows
   without words (how many parts, which one is on top, which way it turns).
2. Find a page for each claim. Open it. Copy one sentence from it that says the same. Never write from memory.
3. Give each part of the thing a short name of letters only, such as `OuterCore`. Use the same name in `facts.json`, in
   `STEPS` and in `PARTS`. Write one row for each claim:

```json
[{"claim": "The outer core reaches about 3,480 km from the middle and is liquid",
  "source": "https://...", "quote": "<the sentence, copied exactly>", "shown": "true",
  "part": "OuterCore", "measure": "radius", "number": 3480, "unit": "km", "words": "Outer core:\nliquid"}]
```

| Key | Write |
| --- | --- |
| `shown` | `true`; `simplified` when something is left out or changed; `not to scale` when a size is wrong on purpose |
| `note` | What differs from life. Needed unless `shown` is `true` |
| `quote` | At least three words, copied from the page |
| `words` | The exact text on the screen: a caption of `STEPS`, or the label of `part`. Every text on the screen needs a row |
| `part` | The part this row names. Its label shows `words`; without a row, it shows the part's own name |
| `measure`, `number`, `unit` | The size of `part`. The same `measure` and `unit` in the whole sheet |
| `drawn` | The size it is drawn at. Only with `not to scale` |
| `check` | `"plain"` for a title that claims nothing: it needs only `words`. `"note"` for a row that only says what differs from life, as below. For an order, a movement, a count or a cycle: the table in [templates.md](../build-3d/references/templates.md). Leave it out otherwise |

   `number` is what the template needs, not always what the page says. For `layers` it is the distance from the middle to
   the outside of that layer. A page that gives thicknesses: add them up from the middle, write the sum in `claim`, and
   accept the warning of `sources` with that sum.

   What you left out, coloured or drawn out of scale is no claim, so it needs no page. Never give it a quote about
   something else:

```json
{"shown": "not to scale", "note": "The Sun is far larger and farther away than drawn", "words": "Model, not to scale", "check": "note"}
```

4. No page says it? Delete the row and take the claim out of the scene and the spoken lines.
5. The script needs the voice before it opens the pages. If you have not made it yet: write the facts of the other shots
   first, then make the voice (step 8 of `plan-3d`), then go on here. Let the script open the pages of this shot:

```bash
python3 <helper>/skills/plan-3d/scripts/movie.py sources <movie> <shot>
```

6. Correct each FAIL and each WARN as printed, and give the command again. For a page that a script cannot read:
   1. First look for another page that says the same and that it can read. Use that one.
   2. Only if there is none, open the page yourself, find the quote, and accept the warning with `answer`, as in
      `check-3d`. Say where on the page it stands.

## Verdict

- **PASS**: `sources` printed `passed`. Do the next shot; after the last one, go to `build-3d`.
- **FAIL**: a claim has no page. Take it out. If the shot makes no sense without it, stop and report.

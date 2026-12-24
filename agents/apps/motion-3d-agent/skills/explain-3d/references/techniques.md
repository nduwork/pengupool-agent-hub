# Techniques

Calls are in `explain.py` (`X`), `shapes.py` (`S`) and `Stage` (`st`), in `build-3d`'s `scripts/`.

| The viewer should grasp | Use | Not |
| --- | --- | --- |
| What is inside, in layers | Cutaway | See-through: layers blur together |
| Where an organ or part sits in the whole | See-through shell | Cutaway: it removes the context |
| Which parts there are and how they fit | Exploded view, then reassembly | Cutaway: parts stay hidden behind others |
| How a mechanism works | Cutaway, with the mechanism moving | Exploded view: apart, it cannot work |
| What happens in which order | Steps, one caption each | One continuous take |
| Something that repeats | A cycle that ends as it began | A line of steps with an end |
| What moves from where to where | Flow beads; an arrow for the overall direction | Arrows alone, when the amount matters |
| Why something happens | Cause, a short hold, effect; repeat without the cause | Both at once |
| How big it is | Scale comparison beside a known thing | A number alone |
| Something far smaller or larger | Zoom, in steps of up to about 1000 times | One true-scale picture: the small part vanishes |
| Slow change over days or ages | Time-lapse with a running date | Slow motion without a clock |
| Which part is meant | Highlight and dim, or a label with a line | Naming it only in the voice |

## Cutaway

`X.layers([(name, f), ...], cutter, lo, hi)` for nested bodies; `S.cut` and `S.skin` for one body.
Cutters: `S.behind(point, way)` for half, `S.quarter(point, way, way)` for a corner.

- Show the whole first, then fade the front half away with `X.appear(st, front, f1=...)`.
- Give the cut faces stronger, plainer colours than the outside, one colour per layer.
- Turn the cut towards the camera and the key light, not edge on.
- Do not cut the parts that do the work (pins, shafts, a heart valve): leave them whole in the opening.

## See-through shell

A paint with `shell=0.12`: clear in the middle, solid at the rim. One shell around one thing; two
shells in a row cannot be read. Fade it back in at the end.

## Exploded view

`X.explode(st, groups, axis, gap, f0, f1, back=(f2, f3))`. Groups are in their order along the axis.

- One axis, the one the parts are really put together along. More only if the object demands it.
- A part leaves in a direction nothing blocks. Move a sub-assembly as one, then open it.
- Keep gaps just wide enough to see each part. Label them while they are still.
- Put it together again when you can: that is what shows how they fit.

## Steps and cycles

Give each step a caption with its number, a motion, and a hold. For a cycle, list the parts that must
return under a `returns` fact, and use a round path or arrows that meet.

## Flow

`X.flow` for beads at one speed along a path, `X.arrow` for direction. Beads are symbols: note that as
"simplified" unless they are drawn to size. More beads mean more flow; say what one bead stands for
when the amount matters. An arrow names what it leaves and reaches (`ends`), and goes before the thing
it announces arrives. Keep the colour of a substance the same all through the video.

## Cause and effect

Cause, half a second of nothing else moving, effect. A `sequence` fact proves the order. The case
without the cause convinces more than an arrow: the lock without its key does not turn.

## Scale and zoom

- `X.to_scale(true_sizes, biggest)` sizes everything by one factor, or refuses when the smallest would
  vanish. Stand things on one ground line at one distance from the camera, or perspective lies.
- `X.zoom` closes in by the same ratio on every frame. Keep the target in the middle and something of
  the last level in view. Past about 1000 times, cut to a new scene on a matching shape.
- Size and distance rarely fit one true-scale picture. Show one of them truly and mark the other.

## Time-lapse

Show the date or count as labels in turn, at even steps, and say the rate. If the rate changes, stop
and show that it does.

## Highlight and dim

`X.focus(st, parts, others, f0, f1)`. Dim the rest rather than only brightening the subject. A shape or
a label must carry the meaning too: some viewers cannot tell the colours apart.

## Labels

`X.label(st, name, text, (across, up), part, point, f0, f1)`, after the camera is set.

- One to three words for a part. A step is one short line, with `step=1` for its number; the voice says
  the rest. At most four labels at a time.
- Labels stand beside the subject and never over it. Lines do not cross.
- The same thing has the same word in every label and in the voice.
- Leave `focus` out of `st.camera` in a shot with labels: rule 10 of `build-3d`'s `references/look.md`.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| The count is wrong because a loop made one more | A `count` fact |
| The turn or orbit goes the wrong way seen from the camera | Give the sense about a world axis in a `turns` or `orbits` fact |
| A part looks huge because it was enlarged to be seen | "Not to scale" on screen, or a zoom instead |
| Everything moves at once | One motion at a time, with holds |
| The cut shows a hollow shell | Nested solids from `X.layers`, not surfaces |
| A pretty model of the wrong variant | Name the exact variant in the fact, such as "five-pin lock" |

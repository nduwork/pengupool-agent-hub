# `check`: what a script can prove about a row of `facts.json`

How to write the whole row stands in `explain-3d`. This page is only about its `check`:

```json
{"claim": "Each chamber holds a key pin and a driver pin", "source": "https://...", "quote": "<copied exactly>", "shown": "true",
 "check": {"kind": "count", "match": "Driver.*", "equals": 5, "step": 2}}
```

Names are part names of the scene. The one-word checks, such as `"order"` and `"returns"`, are in
[templates.md](../../build-3d/references/templates.md).

| `kind` | Keys | Holds when |
| --- | --- | --- |
| `count` | `match` (a pattern such as `Planet.*`), `equals` | That many matching parts are visible |
| `order` | `names`, and `along: [x,y,z]` or `from: name` or `size: "Z"` | Each comes after the one before: along a direction, by distance, or by size |
| `ratio` | `of: [a, b]`, `equals`, `size: "X"/"Y"/"Z"/"max"/"all"` or `from: name`; `tolerance` (0.05) | a is that many times b, in size or in distance from `name` |
| `inside` | `inner`, `outer`, `opening` | The inner mesh lies within the outer mesh, or in the hollow of a closed one, to twice the tolerance |
| `crosses` | `names`, `at`, `along`, `equals` (true or false) | Each part reaches across the middle of `at`, or none does |
| `moves` | `object`, `way: [x,y,z]` or `towards: name` | It goes that way, within 45 degrees |
| `turns` | `object`, `about: [x,y,z]`, `sense` 1 or -1 | It turns that way; 1 is counter-clockwise seen from the tip of `about` |
| `orbits` | as `turns`, with `around: name` | It goes round `name` that way |
| `reaches` | `object`, `around`, `from: name`, `equals` in degrees, `about` (up) | From the middle of that step until its end it is at that place, give or take `within` (10): so many degrees round `around`, counter-clockwise from the side of `from` |
| `rate` | `of: [a, b]`, `about`, `equals`, `around`; `tolerance` | a turns that many times as fast as b; negative means the other way |
| `sequence` | `names`, `on: name` when a larger thing carries them all | Each first moves, or first appears, after the one before |
| `returns` | `names` | Each ends exactly where it began |

Every kind but `sequence` and `returns` also takes `step`: the number of the step in which it holds. Without it, it must
hold through the whole shot. `moves`, `turns`, `orbits` and `rate` compare the start of that step with its end. Never write
frame numbers: they change with the voice.

- `inside`: when the outer thing is an open container (water in a cup, a heart in an opened chest), add
  `"opening": true`. Then only boxes are compared, so look at it too. Nested bodies from `X.layers` need
  nothing: each is solid to its middle.
- `ratio`: `"all"` checks width, depth and height one by one; use it for things of the same shape. Without
  `size` the longest sides decide, and a side that disagrees warns.
- `crosses` compares boxes: look at round parts.

The checker cannot know which facts you left out. Read the script and each still, and ask of every
part: how many, where, how big, which way, how fast, in what order?

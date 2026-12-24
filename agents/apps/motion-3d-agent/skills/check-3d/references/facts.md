# Facts: what the picture claims

`checks.json` gets a `facts` list. Every label on the screen belongs to a fact, by its `labels`, or is
listed in `plain_labels` (a title, a name).

```json
{"id": "pin pairs", "claim": "Each chamber holds a key pin and a driver pin",
 "source": {"title": "...", "url": "..."}, "shown": "true",
 "labels": ["L.driver"], "check": {"kind": "count", "match": "Driver.*", "equals": 5}}
```

- `source`: a page you opened, or the owner's own statement. It is required.
- `shown`: `true`; `simplified` with a `note` on what was changed; `not to scale` with a `note` and a
  label on the screen that says so, with the word "scale" in it.
- `check`: one of the kinds below, or `"eye"` when no number can decide it. "eye" warns, so that a
  reviewer compares the picture with the source.

| `kind` | Keys | Holds when |
| --- | --- | --- |
| `count` | `match` (a pattern such as `Planet.*`), `equals`, `frame` | That many matching parts are visible |
| `order` | `names`, and `along: [x,y,z]` or `from: name` or `size: "Z"`; `frame` | Each comes after the one before: along a direction, by distance, or by size |
| `ratio` | `of: [a, b]`, `equals`, `size: "X"/"Y"/"Z"/"max"/"all"` or `from: name`; `tolerance` (0.05), `frame` | a is that many times b, in size or in distance from `name` |
| `inside` | `inner`, `outer`, `opening`, `frame` | The inner mesh lies within the outer mesh, or in the hollow of a closed one, to twice the tolerance |
| `crosses` | `names`, `at`, `along`, `equals` (true or false), `frame` | Each part reaches across the middle of `at`, or none does |
| `moves` | `object`, `way: [x,y,z]` or `towards: name`, `frames` | It goes that way, within 45 degrees |
| `turns` | `object`, `about: [x,y,z]`, `sense` 1 or -1, `frames` | It turns that way; 1 is counter-clockwise seen from the tip of `about` |
| `orbits` | as `turns`, with `around: name` | It goes round `name` that way |
| `rate` | `of: [a, b]`, `about`, `equals`, `around`; `tolerance`, `frames` | a turns that many times as fast as b; negative means the other way |
| `sequence` | `names`, `on: name` when a larger thing carries them all | Each first moves, or first appears, after the one before |
| `returns` | `names` | Each ends exactly where it began |

A fact holds on every frame of its `frames: [first, last]`, or of the whole shot. When the picture
shows it only for a while, such as before parts move apart, say which frames, or one with `frame`.
`moves`, `turns`, `orbits` and `rate` compare the start of the frames with their end.

- `inside`: when the outer thing is an open container (water in a cup, a heart in an opened chest), add
  `"opening": true`. Then only boxes are compared, so look at it too. Nested bodies from `X.layers` need
  nothing: each is solid to its middle.
- `ratio`: `"all"` checks width, depth and height one by one; use it for things of the same shape. Without
  `size` the longest sides decide, and a side that disagrees warns.
- `crosses` compares boxes: look at round parts.

The checker cannot know which facts you left out. Read the script and each still, and ask of every
part: how many, where, how big, which way, how fast, in what order?

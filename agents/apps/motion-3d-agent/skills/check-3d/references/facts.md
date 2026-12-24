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
| `ratio` | `of: [a, b]`, `equals`, `size: "X"/"Y"/"Z"/"max"` or `from: name`; `tolerance` (0.05), `frame` | a is that many times b, in size or in distance from `name` |
| `inside` | `inner`, `outer`, `frame` | The inner box lies within the outer box |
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

Two limits to cover by eye: `inside` and `crosses` compare boxes, so a part in the corner of a round
body's box counts as inside; and `ratio` without `size` compares only the longest sides, so name the
axis, or give one fact per axis, when shape matters.
 Name parts in one pattern
(`Planet.1`, `Planet.2`) and `count` will find an extra or a missing one.

The checker cannot know which facts you left out. Read the script and each still, and ask of every
part: how many, where, how big, which way, how fast, in what order?

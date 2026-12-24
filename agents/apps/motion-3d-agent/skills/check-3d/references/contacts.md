# Contacts, feet and joints

More lists in `checks.json`, for any subject. Units and names are as in [checks.md](checks.md).
Each entry may have `frames: [first, last]`; without it, it holds for the whole shot.

```json
"support": [{"object": "Cup", "on": "Table"}, {"object": "Ball", "on": "thrown", "frames": [1, 19]},
            {"object": "Ball", "on": 0.0, "frames": [20, 48]}],
"feet":    [{"feet": ["Foot.L", "Foot.R"], "gait": "walk", "height": 0.0}],
"joints":  [{"joint": "Shin.L", "on": "Thigh.L", "axis": "Y", "degrees": [0, 140]}],
"soft":    [{"object": "Ball"}],
"attached":[{"part": "Cup", "carrier": "Hand.R", "frames": [40, 90]}],
"whole":   [{"object": "Hero", "frames": [1, 60]}],
"in_frame":[{"object": "Hero", "tall": 1.2, "margin": 0.02, "least": 0.15}],
"may_jump":["Star"]
```

- `support`: what holds the object up on every frame. `on` is a height, the name of what is under it, or
  a reason why nothing is: `flies`, `swims`, `floats`, `space`, `hangs`, `jumps`, `thrown`, or `feet` for
  a body whose feet rule 11 checks. A frame without an entry fails. `hangs` also needs a `why`: it is
  an exception, not a way round the rule. `thrown` must follow a falling curve;
  where and when it lands is `falling`, in checks.md. Everything that stands free gets an entry:
  preflight names what has none.
- `feet`: `gait` is `walk` (one foot always down), `run` (all may be up) or `stand` (all down). A foot
  at `height` counts as down, and a foot that is down may not slide.
- `joints`: bend in degrees about the joint's own axis, relative to `on`. Rest is 0. Set the range so
  that a knee or elbow cannot bend backwards. `"hinge": false` allows other turns, as in a shoulder.
- `soft`: squash and stretch keep the volume within 5%.
- `attached` with `frames`: something carried stays put in the hand from pick-up to release.
- `whole`: a subject whose parts must all touch, with nothing hanging loose. List every character and
  every object of several parts. For an exploded view, give the `frames` when it is together. For a
  mechanism whose parts slide with a gap, write why instead: `{"object": "Lock", "apart": "the key and pins slide"}`.
  When only some parts hang free, name them: `{"object": "Model", "free": ["Sun", "Cloud"]}`.
- `in_frame`: stays in the picture by `margin` (share of the frame) and fills at least `least` of it. List every main
  subject. `tall` is its planned height in metres, decided before you build; a subject with neither `tall`
  nor a size fact warns.
- `may_jump` (may be left out): parts that are meant to blink from place to place.

Vehicles, wheels, falling and liquid keep their own lists in checks.md.

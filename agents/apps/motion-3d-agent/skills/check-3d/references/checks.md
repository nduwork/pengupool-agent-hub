# checks.json and samples.json

`make_checks.py` writes one `checks.json` per shot; nobody edits it by hand. Metres, degrees, Z up. Every key below is required; write
`[]` when a rule has nothing to measure: that is a decision a reviewer can question. `frames` inside an entry is optional and defaults to the
whole shot. A 2-frame window is the least a motion rule can judge.

```json
{
  "frames": [1, 240],
  "tolerance": {"metres": 0.003, "degrees": 1.0},
  "support":  [{"object": "Crate", "on": 0.0}, {"object": "Hero", "on": "Crate"}],
  "vehicles": [{"object": "Car", "forward": "+X", "reversing": [[200, 240]]}],
  "wheels":   [{"wheel": "WheelFL", "vehicle": "Car", "axle": "Y", "radius": 0.35}],
  "falling":  [{"object": "Ball", "frames": [30, 52], "lands_at": 0.0}],
  "liquid":   [{"object": "Water", "direction": [0, 0, -1]}],
  "talking":  ["Hero#mouth_open", "Jaw"],
  "attached": [{"part": "Hat", "carrier": "HeroRig/head"}],
  "solids":   ["Car", "Crate", "Hero"],
  "may_touch": [["Car", "Hero"]],
  "feet": [], "joints": [], "soft": [],
  "whole":    [{"object": "Hero"}],
  "in_frame": [{"object": "Hero"}],
  "facts": [], "plain_labels": ["Title"]
}
```

- `support`, `feet`, `joints`, `soft`, `whole`, `in_frame`: [contacts.md](contacts.md). `facts` and
  `plain_labels`: [facts.md](facts.md).
- **tolerance**: these values suit a scene a few metres wide; scale them with it. Never raise one to make
  a rule pass.

- **vehicles**: `forward` is the object's own axis. The object's Z is its up.
- **wheels**: `axle` is the wheel's own axis. A coarse wheel mesh needs a tolerance that covers its
  flat faces.
- **falling**: from the first falling frame to the contact frame.
- **liquid**: the centre of the named mesh must move along `direction` on every frame.
- **talking**: every control the voice may move. `Object` is an object's transform, `Rig/bone` a
  bone, `Object#key` a shape key. Also list
  whatever a face control carries, such as teeth on a jaw. Everything else is compared.
- **solids**: an object stands for itself and everything parented under it. Every pair is
  measured unless `may_touch` names it. Name a character by its root, not by its parts.
- An outline shell (a grown copy that draws the ink line) is not solid. Make it a child that shares
  its parent's mesh and give it the custom property `outline`; the reader then skips it.

`samples.json` is what `scripts/physics.py` judges. `read_scene.py` writes it from Blender. For
another engine, write the same shape from the scene:

```json
{"frames": {"1": {
  "pose":  {"<object or rig/bone>": [16 numbers, row by row, world matrix]},
  "keys":  {"<object>#<key>": 0.4},
  "mesh":  {"<object>": {"low": <lowest z>, "centre": [x, y, z], "box": [[lowest x, y, z], [highest x, y, z]]}},
  "show":  {"<object>": <1 visible .. 0 hidden>},
  "pairs": [{"a": "Car", "b": "Crate", "crossings": 0, "inside": null}],
  "held":  [{"inner": "Core", "outer": "Sun", "out": 0, "of": 400, "closed": true}]
}}, "labels": {"<label object>": "<its text>"}}
```

`crossings` counts crossing faces. `inside` is `null`, `"closed"`, or `"open"` when the outer mesh
has holes. `meshes.enclosed` computes it. `held` has one
entry per `inside` fact, from `meshes.watcher`: how many of the inner points are `out`, `of` how many.

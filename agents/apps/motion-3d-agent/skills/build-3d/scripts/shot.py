"""Shot: a Stage that places things for you. It works out timing, size, support, camera and label spots,
and remembers what holds what, for make_checks.py. The templates in templates.py are built from it.

Every distance is in metres after sizing. A mistake raises one plain sentence that says what to change.
"""
import itertools
import json
import math
import os
import re
import sys
import textwrap

import numpy as np

import explain as X
import places
import shapes as S
import sheet
from matter import DEFAULT as MATTER
from audit import Mesh, behind, corners, crossed, first_hit, project, raster, ray
from motion import smooth, track
from stage import Stage

PLACES = ("outdoors", "indoors", "space", "underwater", "studio")
NOTE, WORDS = 0.045, 0.05  # font sizes as shares of the height of a wide picture

WIND = 0.018  # thickness of the arrows of X.wind as a share of the height of the picture: 13 pixels of 720
SHORTEST, LONGEST = 1.2, 25.0  # seconds a step may last
PUSH, DRIFT = (0.012, 0.15), (0.35, 12.0)  # look real, for each second of a picture: how much closer, and at most; degrees to the right, and the seconds that count at most
LEAD = 0.12  # seconds a label shows before its word: measured word times can be about 0.1 s late


def reading(text):
    return max(1.4, 0.9 + 0.3 * len(text.split()))


def marked(path):
    """{NAME: (first line, last line, text)} of the `# CHANGE NAME: ...` to `# END` blocks of scene.py."""
    out, name, start = {}, None, 0
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    for n, text in enumerate(lines, 1):
        m = re.match(r"\s*# CHANGE ([A-Z]+): ", text)
        if m:
            name, start = m.group(1), n
        elif name and re.match(r"\s*# END\s*$", text):
            out[name], name = (start, n, "\n".join(lines[start:n - 1])), None
    return out


class Shot(Stage):
    def __init__(self, file, steps, place="outdoors", mute=False, fps=24, size=(1280, 720), **colours):
        """file: __file__ of scene.py. steps: [(caption or "", part or parts to point at or None, seconds or nothing), ...].
        place: outdoors, indoors, space, underwater or studio (plain). With a voice.json beside scene.py,
        each step lasts as long as its spoken line, and labels wait for their word."""
        self.file = os.path.abspath(file)
        self.folder = os.path.dirname(self.file)
        self.blocks, self.origin = marked(self.file), {}
        self.reveal = "leave a side of that open, so that one can look in"  # what else helps when a part is hidden; some templates can turn
        self.sheet = sheet.load(self.folder)
        if place not in PLACES:
            raise ValueError(f"place is one of: {', '.join(PLACES)}; not {place!r}")
        self.steps = []
        for n, s in enumerate(steps, 1):
            if isinstance(s, str) or not 2 <= len(s) <= 3 or not isinstance(s[0], str):
                raise ValueError(f"step {n} must look like (\"caption\", \"Part\") or (\"caption\", \"Part\", 4.0), not {s!r}")
            parts = [] if s[1] is None else [s[1]] if isinstance(s[1], str) else list(s[1])
            self.steps.append((s[0], parts, float(s[2]) if len(s) == 3 else 0.0))
        self.sheet.captions = {s[0] for s in self.steps}
        self.voice, voice = None, os.path.join(self.folder, "voice.json")
        if os.path.exists(voice):
            with open(voice, encoding="utf-8") as f:
                self.voice = json.load(f)
            if len(self.voice["lines"]) != len(steps):
                raise ValueError(f"lines.json has {len(self.voice['lines'])} spoken lines, but scene.py has {len(steps)} steps: make it one line per step")
            starts = [1] + [a - 6 for a, _, _ in self.voice["lines"][1:]]
            self.spans = list(zip(starts, [a - 1 for a in starts[1:]] + [self.voice["frames"]]))
            fps, size = self.voice["fps"], tuple(self.voice.get("size", size))
            for n, ((a, b), (_, parts, _)) in enumerate(zip(self.spans, self.steps), 1):
                least = SHORTEST + 0.4 * len(parts)
                if not least <= (b - a + 1) / fps <= LONGEST:
                    raise ValueError(f"step {n} lasts {(b - a + 1) / fps:.1f} s with this voice; this template can show it in {least:.1f} to {LONGEST:.0f} s. "
                                     "Join a short line to its neighbour; split a long one into two steps")
        else:
            self.spans, at = [], 1
            for caption, parts, seconds in self.steps:
                n = round(fps * max(seconds, reading(caption) + 0.8, 2.0 + 0.6 * len(parts)))
                self.spans.append((at, at + n - 1))
                at += n
        if size[0] < size[1]:
            raise ValueError(f"the picture is {size[0]}x{size[1]}, but the templates need one at least as wide as it is high: make the movie again with a size such as 1280x720 or 1080x1080")
        super().__init__(1, self.spans[-1][1], fps, size)
        small = max(0.7, min(1.0, size[0] / size[1] * 9 / 16))  # a square picture has room for smaller words only
        self.words, self.note = WORDS * small, NOTE * small
        self.quiet, self.open, self.stands = mute or self.voice is None, None, {}
        self.place_name, self.done = place, False
        self.unsure = set()  # parts whose dot may move to another spot
        self.halves = {}  # {3.5: the frame in step 3 on which its second picture begins}
        self.cuts = {}  # {step: {"points": what the picture holds, or None for whole parts, "above", "side": degrees}}: the camera cuts there and does not move
        self.plan = {k: [] for k in ("support", "wheels", "vehicles", "talking", "attached", "solids", "may_touch", "feet", "joints", "whole", "in_frame")}
        self.offers, self.axes, self.wanted, self.subjects, self.above, self.events, self.rounds, self.lively, self.shows, self.joined, self.odd, self.loose, self.dots, self.outer, self.driven, self.turned, self.meshed = {}, {}, [], [], [], {}, [], False, [], [], [], [], {}, {}, set(), {}, set()
        self.each = False  # True: any part may take a ready material, and each part has the grain of its own size
        if place == "studio":
            self.paint("Studio", colours.get("floor", "#F2D9A6"), rough=0.95)
            self.paint("StudioWall", colours.get("wall", "#8CCDEA"))
            self.ground("Studio", "StudioWall")
        else:
            getattr(places, place)(self, **({"clouds": 0} if place == "outdoors" else {}), **colours)
        self.sky = "#16213F"  # dimmed parts sink into a dusk; a pale colour makes them look see-through

    # --- where a part is changed ---
    def add(self, name, *args, **more):
        if name == self.open:  # the author makes the thing itself: it takes the place of the empty pivot
            order, self.open = list(self.nodes), None
            del self.nodes[name]
            super().add(name, *args, **more)
            self.nodes = {n: self.nodes[n] for n in order}
        else:
            super().add(name, *args, **more)
        f = sys._getframe(1)
        while f and os.path.abspath(f.f_code.co_filename) != self.file:
            f = f.f_back
        line = f.f_lineno if f else 0
        here = [b for b, (a, z, _) in self.blocks.items() if a <= line <= z]
        named = [b for b, (_, _, text) in self.blocks.items() if f'"{name}"' in text and b != "STEPS"]
        parent = self.nodes[name].parent
        self.origin[name] = f"scene.py, {(here or named)[0]}" if here or named else self.origin.get(parent, "template") if parent else "template"
        return name

    # --- time ---
    def step(self, n):
        """(first frame, last frame) of step n, counted from 1. 3.5 is the second picture of step 3, after the pause in its line."""
        if n in self.halves:
            return self.halves[n], self.spans[int(n) - 1][1]
        if not 1 <= n <= len(self.spans):
            raise ValueError(f"there is no step {n}: this shot has {len(self.spans)}")
        return self.spans[n - 1]

    def pause(self, n):
        """Where a second picture of step n can begin: in the longest silence of a quarter second or more in the middle half of its line, or None."""
        (a, b), quiet, runs = self.step(n), 0, []
        for f in range(a, b + 1) if self.voice else ():
            if self.voice["mouth"][f - 1] < 0.02:
                quiet += 1
                continue
            if quiet >= self.fps / 4 and a + (b - a) / 4 <= f <= b - (b - a) / 4:
                runs.append((-quiet, abs(f - (a + b) / 2), f))
            quiet = 0
        return min(runs)[2] - min(6, -min(runs)[0]) if runs else None

    def there(self, n):
        """The frame of step n on which a camera that moves in this step has arrived."""
        f0, f1 = self.step(n)
        return f0 + round(min(0.6 * (f1 - f0), 1.5 * self.fps))

    def during(self, n, a=0.0, b=1.0):
        """0 before, 1 after, and a smooth move between the shares a and b of step n. For st.move(...)."""
        f0, f1 = self.step(n)
        return track(self.frames, (f0 + a * (f1 - f0), 0), (f0 + b * (f1 - f0), 1))

    def word(self, text, otherwise):
        """The frame on which the voice says this, or `otherwise` without a voice or when it never does."""
        cues = {k.lower(): v for k, v in (self.voice or {"cues": {}})["cues"].items()}
        text = " ".join(text.lower().split())
        hits = [f for k, f in cues.items() if text == k or text.startswith(k + ":") or text.startswith(k + " ")]
        return hits[0] if hits else otherwise

    # --- places ---
    def box(self, name, i=0):
        self._known(name)
        v = self.family_verts(name, i)
        return v.min(axis=0), v.max(axis=0)

    def _known(self, *names):
        for n in names:
            if n not in self.nodes:
                near = [k for k in self.nodes if n.lower() in k.lower() or k.lower() in n.lower()]
                raise ValueError(f"there is no part named {n!r}. " + (f"Did you mean {near[0]!r}?" if near else "Parts: " + ", ".join(k for k, v in self.nodes.items() if v.role == "")[:300]))

    def part(self, name, mesh, colour, parent=None, at=(0, 0, 0), turn=(0, 0, 0), **more):
        """Add a part with a colour such as "#E8483F"; the paint is made for you."""
        one = isinstance(colour, str) or isinstance(colour, (tuple, list)) and colour and str(colour[0]) in MATTER and (isinstance(colour, tuple) or mesh is not None and not max(mesh.m, default=0))
        colours = [colour] if one or not isinstance(colour, (tuple, list, type(None))) else list(colour or [])  # two for a mesh from S.painted
        if self.each and isinstance(colour, (tuple, list)) and len(colour) == 2 and isinstance(colour[1], (int, float)):
            raise ValueError(f"{name!r}: for something clear write its colour and shell=, such as st.part({name!r}, mesh, \"{colour[0]}\", ..., shell={colour[1]:g})")
        colours, matter = zip(*map(self._matter, colours)) if colours else ([], [])
        for c in colours if mesh is None else colours or [colour]:
            if not (isinstance(c, str) and re.fullmatch("#[0-9A-Fa-f]{6}", c)):
                raise ValueError(f"{name!r}: colour must look like \"#E8483F\", not {c!r}")
        if mesh is not None and max(mesh.m, default=0) >= len(colours):
            raise ValueError(f"{name!r}: this mesh has {max(mesh.m) + 1} colours: give [\"#base\", \"#pattern\"]")
        paint = {k: more.pop(k) for k in ("rough", "glow", "shell", "flat", "relief") if k in more}
        self._alone(all(matter) and matter, paint)
        return self.add(name, mesh, [self.colour(c, **{**paint, **m}) for c, m in zip(colours, matter)] or None, parent, at, turn, **more)

    def real(self):
        """The look `real`, with a dark studio."""
        self.look = "real"
        if self.place_name == "studio":
            self.paints["Studio"]["base"], self.paints["StudioWall"]["base"] = "#4C5364", "#363E50"

    def _alone(self, ready, paint):
        """A ready material brings its own shine: what stands beside it would do nothing."""
        mine = os.path.abspath(sys._getframe(2).f_code.co_filename) == self.file  # a ready thing such as X.wire sets its own shine: the author cannot take it out there
        lost = [k for k in ("rough", "glow", "shell", "flat") if k in paint] if self.each and ready and mine else []
        if lost:
            raise ValueError(f"material: {lost[0]}= does nothing beside a ready material: take it out" + ("; how much it glows is the third value, such as (\"molten\", \"#FF8A1E\", 0.5)" if "glow" in lost else ""))

    def _matter(self, c):
        """What an author wrote for a colour -> (colour, more for the paint): "#E8483F", "rock", ("rock", "#8C2F22"), ("metal", "#FFE3A6", 0.5) or "earth.png"."""
        name, *more = c if isinstance(c, (tuple, list)) and c else (c,)
        picture = isinstance(c, str) and re.search(r"\.(png|jpe?g|webp|tiff?|gif|bmp|exr|hdr)$", c, re.I)
        if self.each and picture:
            raise ValueError(f"material: {c!r}: only the outside of layers takes a picture; write a colour such as \"#E8483F\" or a material such as \"rock\"")
        if self.each and str(name) in MATTER:
            self.real()
        if name == "water" and not self.each:
            raise ValueError("material: \"water\" works only in the templates process, mechanism and sizes; here write a colour such as \"#7FC4EA\"")
        if (picture or str(name) in MATTER) and self.look != "real":
            raise ValueError(f"material: {c!r} works only in the templates layers, exploded, process, mechanism and sizes; in layers and exploded only when PARTS names a material. Write a colour such as \"#E8483F\"")
        if str(name) in MATTER:
            if len(more) > 2 or more[1:] and not (isinstance(more[1], (int, float)) and 0 <= more[1] <= 2):
                raise ValueError(f"material: write (\"{name}\", \"#8C2F22\", 0.5): the last number is how much it glows by itself, 0 to 2; not {c!r}")
            return (more or [MATTER[name]])[0], {"matter": name, "glow": (more[1:] or [0.0])[0]}
        if picture:
            if not c.lower().endswith((".png", ".jpg")):
                raise ValueError(f"material: {c!r}: a picture must be a .png or a .jpg file; save it as one of them")
            if os.path.isabs(c) or ".." in c.split("/"):
                raise ValueError(f"material: {c!r}: put the picture beside scene.py and write only its name")
            if not os.path.isfile(os.path.join(self.folder, c)):
                raise ValueError(f"material: there is no picture {c!r} beside scene.py")
            with open(os.path.join(self.folder, c), "rb") as f:
                if not f.read(8).startswith((b"\x89PNG", b"\xff\xd8")):
                    raise ValueError(f"material: {c!r} holds no PNG or JPEG picture: ask for the file again")
            return "#808080", {"matter": "picture", "file": os.path.join(self.folder, c)}
        if isinstance(c, str) and c.isidentifier():
            raise ValueError(f"material: there is no {c!r}. Ready are: {', '.join(MATTER)}; or write a colour such as \"#E8483F\"")
        return c, {}

    def make(self, name, build):
        """Run the author's build(st, name). A pivot called `name` is there already, or the thing itself takes its place;
        a part without a parent goes under it."""
        if name not in self.nodes:
            super().add(name)
            self.origin[name] = next((f"scene.py, {b}" for b, (_, _, text) in self.blocks.items() if f'"{name}"' in text and b != "STEPS"), "template")
        self.open, before = name, set(self.nodes)
        build(self, name)
        self.open = None
        for n in self.nodes:
            if n not in before and self.nodes[n].parent is None:
                self.nodes[n].parent = name

    def spin(self, name, turns, axis="Y"):
        """Turn a part about its own axis, through the point (0, 0, 0) of its mesh. turns: 1 is once round, such as 2 * st.during(3).
        Y points away from the camera: the part turns like the hand of a clock. Z: like a top. X: like a roller seen from the front."""
        self._known(name)
        if axis not in ("X", "Y", "Z"):
            raise ValueError(f"spin: axis must be X, Y or Z, not {axis!r}")
        before = {"X": ("ry",), "Y": (), "Z": ("rx", "ry")}[axis]  # a part turns about Y first, then X, then Z
        laid = any(abs(self.nodes[name].rest[c]) > 1e-6 or (name, c) in self.channels for c in before)
        _, size, ways = np.linalg.svd(self.nodes[name].mesh.v - self.nodes[name].mesh.v.mean(axis=0), full_matrices=False) if self.nodes[name].mesh else (0, (1, 0, 0), np.eye(3))
        flat = size[1] > 0.98 * size[0] and size[2] < 0.7 * size[0] and abs(ways[2]["XYZ".index(axis)]) < 0.9  # a wheel that lies another way
        if laid or flat:
            raise ValueError(f"spin: {name!r} does not lie along {axis}, so it would tumble. Give it no turn in st.part and make its mesh lie that way, such as S.lathe(profile, axis={axis!r})")
        self.move(name, **{"r" + axis.lower(): self.nodes[name].rest["r" + axis.lower()] + math.tau * np.asarray(turns, float)})

    def join(self, joints, within):
        """Points that two parts share, whatever moves: [(part, (x, y, z), other part, (x, y, z))], each point in its own part's mesh."""
        for j in joints:
            if len(j) != 4 or len(j[1]) != 3 or len(j[3]) != 3:
                raise ValueError(f"JOINTS: write (\"Rod\", (x, y, z), \"Pin\", (x, y, z)), not {j}")
            self._known(j[0], j[2])
            self.joined.append({"part": j[0], "at": [float(v) for v in j[1]], "to": j[2], "there": [float(v) for v in j[3]], "within": within, "from": "scene.py, BUILD (JOINTS)"})

    def colour(self, colour, **paint):
        """The name of a paint in this colour or ready material, for X.flow and other calls that want one."""
        if self.each and not str(colour).startswith("#"):
            colour, more = self._matter(colour)
            self._alone(more, paint)
            paint = {**paint, **more}
        key = colour + "".join(f" {k}{os.path.relpath(v, self.folder) if k == 'file' and v else v if isinstance(v, str) else format(v, 'g')}" for k, v in paint.items())  # :g, for Blender crashes on a name that ends in a dot and ten digits or more
        if key not in self.paints:
            self.paint(key, colour, **paint)
        return key

    def put(self, name, on="floor", tall=None, wide=None, x=0.0, y=0.0, why=None):
        """Size a finished thing and stand it on something. on: "floor", another thing's name, or, with nothing
        under it, "space", "floats", "flies", "swims" or "hangs" (then give its height with the thing's own z, and say why it hangs).
        tall, wide: metres; its own units do not matter. x, y: where its middle goes."""
        self._known(name)
        if self.nodes[name].parent:
            raise ValueError(f"{name!r} is a part of {self.nodes[name].parent!r}: put() places whole things only")
        lo, hi = self.box(name)
        if tall or wide:
            k = tall / (hi[2] - lo[2]) if tall else wide / (hi[0] - lo[0])
            self.move(name, sx=k, sy=k, sz=k)
            lo, hi = self.box(name)
        free = on in ("space", "floats", "flies", "swims", "hangs")
        if free or on == "floor":
            level = 0.0
        else:
            top = self.box(on)
            level = top[1][2]
            x, y = x + (top[0][0] + top[1][0]) / 2, y + (top[0][1] + top[1][1]) / 2
        now = self.path(name)
        shift = np.array([x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, 0 if free else level - lo[2]])
        self.move(name, **dict(zip("xyz", (now + shift).T)))
        self.plan["support"].append({"object": name, "on": 0.0 if on == "floor" else on, **({"why": why} if why else {})})
        if len([n for n in self.family(name) if self.nodes[n].mesh is not None and self.nodes[n].role == "" and not self.nodes[n].patch]) > 1:
            self.plan["whole"].append({"object": name})
        return name

    def subject(self, *names):
        """The things the camera must hold in the picture, whole."""
        self._known(*names)
        self.subjects += names

    def arrow(self, start, end, step, colour="#E8483F", over=True):
        """An arrow from one part to another during a step, in front of both, bowed upwards (over) or down."""
        self._known(start, end)
        f0, f1 = self.step(step)
        way = self.path(start)[f0 - self.first:f1 - self.first + 1]
        gone = np.linalg.norm(way - way[0], axis=1)
        if gone[-1] > 0.1:  # what it leaves moves along it in this step: the arrow goes first
            f1 = f0 + max(24, int(np.argmax(gone > 0.1)) + 6)
            f0 = f0 + min((f1 - f0) // 3, max(0, f1 - f0 - 30))
        i = min((f0 + f1) // 2, f1 - 6) - self.first
        a, b = (self.box(n, i) for n in (start, end))
        ca, cb = (a[0] + a[1]) / 2, (b[0] + b[1]) / 2
        front = min(a[0][1], b[0][1]) - 0.12
        way = (cb - ca) * (1, 0, 1)
        length = np.linalg.norm(way)
        if length < 0.3:
            raise ValueError(f"arrow from {start!r} to {end!r}: they are too close together for an arrow")
        way /= length

        def edge(box, d):  # how far the box reaches from its middle along d
            h = (box[1] - box[0]) / 2
            return min(h[k] / abs(d[k]) for k in (0, 2) if abs(d[k]) > 1e-6)
        p, q = ca + way * (edge(a, way) + 0.06), cb - way * (edge(b, way) + 0.06)
        if (q - p) @ way < 0.25:  # they nearly touch: go from middle to middle instead
            p, q = ca, cb
        p[1] = q[1] = front
        bow = np.array([0, 0, (0.18 if over else -0.18) * np.linalg.norm(q - p)])
        if "Arrow " + colour not in self.paints:
            self.paint("Arrow " + colour, colour, rough=0.4)
        near = float(max(np.linalg.norm(p - ca), np.linalg.norm(q - cb), 0.35))
        return X.arrow(self, f"Arrow.{step}.{start}", [p, (p + q) / 2 + bow, q], 0.03, "Arrow " + colour, (start, end), f0 + 4, f1 + 4 if step < len(self.spans) else f1 + 20, near=near)

    # --- words ---
    def label(self, part, words=None, step=1, until=None, above=False, not_before=0, aside=False):
        """Name a part from a step on (until the end, or the end of step `until`). finish() finds a free
        spot beside it, or right over it with above=True, and a point of the part that the camera sees.
        aside: with above, the words may also stand to the right of its top, when that lets the camera come closer."""
        self._known(part)
        words = words or self.sheet.words(part)
        if len(words) > 44 or max(map(len, words.split("\n"))) > 24:
            raise ValueError(f"the label {words!r} is too long: one to three words; the caption or the voice says the rest")
        f0, f1 = self.step(step)
        order = sum(1 for w in self.wanted if w["step"] == step)
        start = self.word(words, f0 + 8 + 10 * order) - round(LEAD * self.fps)
        long = np.array([np.ptp(self.family_verts(part, f - self.first), axis=0).max() for f in range(f0, f1 + 1)])
        if long[max(0, min(start + round(LEAD * self.fps) - f0, f1 - f0))] < 0.5 * long.max():  # it grows in this step: name it when there is something to see
            start = max(start, f0 + int(np.argmax(long >= 0.5 * long.max())))
        start = max(start, not_before)
        end = self.step(until)[1] if until and until < len(self.spans) else self.last + 20
        self.wanted.append(dict(part=part, words=words, f0=start, f1=end, step=step, above=above, may_aside=aside))

    def tag(self, words, part, radius, step=1, until=None, aside=0.0, under=True, hub=None, over=(), level=None):
        """Words right under (or over) a round thing, that go along with it: no line. aside: -1 .. 1 of its radius
        to the side. hub: what it goes round; the words then stay on the far side from that.
        over: other things the words may lie on. level: how high on the thing itself, -1 .. 1 of its radius."""
        f0, f1 = self.step(step)
        start = self.word(words, f0 + 8) - round(LEAD * self.fps)
        end = self.step(until)[1] if until and until < len(self.spans) else self.last + 20
        self.wanted.append(dict(part=part, words=words, f0=start, f1=end, step=step, above=True, over=[part, *over], ball=(part, radius, aside, level if level is not None else -1 if under else 1, hub)))

    def point_out(self, stay=True, glow=0.35, dim=0.45):
        """For every step: label the parts it names; while it lasts, light them up and dim the parts beside them.
        stay=False: a label leaves with its step, or with the last of the steps in a row that name its part."""
        named = {n: parts for n, (_, parts, _) in enumerate(self.steps, 1)}
        if self.look == "real":  # its close views and its light do that, and a colour that changes makes each picture slow
            glow = dim = 0
        for n in named:
            for p in named[n]:
                mine = [w for w in self.wanted if w["part"] == p]
                if stay and not mine:
                    self.label(p, step=n)
                elif not stay and not any(w["step"] <= n and w["f1"] >= self.step(n)[1] for w in mine):
                    self.label(p, step=n, until=next(k for k in range(n, len(named) + 1) if p not in named.get(k + 1, ())))
        for n in named:
            for p in named[n]:
                new = next((w for w in self.wanted if w["part"] == p and w["step"] == n), None)
                a = new["f0"] + round(LEAD * self.fps) if new else self.step(n)[0]
                b = self.step(n)[1]
                late = -1 if n + 1 in self.cuts else 4  # nothing of this step may linger after a cut
                on = track(self.frames, (a, 0), (a + 8, 1), (b + late - 8, 1), (b + late, 0))
                up = self.nodes[p].parent
                rest = [k for q in self.nodes.values() if up and q.parent == up and q.name not in named[n] for k in self.family(q.name)]
                for names, ch, much in ((self.family(p), "glow", glow), (rest, "dim", dim)):
                    for k in names if much or self.look != "real" else ():
                        if self.nodes[k].mesh is not None and self.nodes[k].role == "":
                            self.move(k, **{ch: np.maximum(self.channels.get((k, ch), 0), much * on)})

    def dot(self, part, point, sure=True):
        """Where the dot of this part's label sits: a point of its own mesh. Without it, a spot that the camera sees is found.
        sure=False: only where the camera sees it there."""
        self._known(part)
        (self.unsure.discard if sure else self.unsure.add)(part)
        self.dots[part] = tuple(float(v) for v in point)

    # --- camera and layout ---
    def _hull(self, names, frames):
        """The outermost points of these things on these frames. Asked for again and again while the camera finds its place, so kept."""
        key = tuple(names), tuple(frames)
        if key in self.outer:
            return self.outer[key]
        ways = np.random.default_rng(0).normal(size=(400, 3))  # only the outermost points matter
        pts = []
        for k in {k: 0 for n in names for k in self.family(n)}:
            if self.nodes[k].mesh is None or self.nodes[k].patch or self.nodes[k].role in ("label", "sign"):
                continue
            if k not in self.outer:
                v = np.asarray(self.nodes[k].mesh.v, float)
                self.outer[k] = v if len(v) < 300 else v[np.unique(np.concatenate([(v @ w.T).argmax(axis=0) for w in np.split(ways, 8)]))]
            for f in frames:
                if self.value(k, "fade", f - self.first) < 0.5:
                    m = self.world(k, f - self.first)
                    pts.append((self.local(k, f - self.first) if self.nodes[k].keys else self.outer[k]) @ m[:3, :3].T + m[:3, 3])
        pts = np.concatenate(pts)
        pts = pts[np.unique(np.concatenate([np.einsum("nj,kj->nk", pts, w).argmax(axis=0) for w in np.split(ways, 8)]))]
        self.outer[key] = pts
        return pts

    def _frame(self, names, room, above, frames, points=None, side=0.0):
        """(at, aim) that holds these things, or these points, inside room = (left, right, low, high), shares of the picture.
        It looks straight along +Y, so the horizon stays level; side turns it round the thing, for places without a wall."""
        pts = self._hull(names, frames) if points is None else points
        e, s = math.radians(above), math.radians(side)
        way, right = np.array([-math.sin(s) * math.cos(e), -math.cos(s) * math.cos(e), math.sin(e)]), np.array([math.cos(s), -math.sin(s), 0])
        up = np.cross(way, right)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        mid, k, tall = (lo + hi) / 2, self.lens / 36, self.size[0] / self.size[1]
        left, rt, low, high = room

        def view(d, sx, sz):
            q = pts - (mid + right * sx + up * sz + way * d)
            far = -q @ way
            return (q @ right) / far * k + 0.5, (q @ up) / far * k * tall + 0.5, far.min()
        near, far = 0.3, 300.0
        for _ in range(40):
            d = math.sqrt(near * far)
            sx = sz = 0.0
            for _ in range(8):  # slide until the subject sits in the middle of its room
                u, v, close = view(d, sx, sz)
                if close <= 0.05:
                    break
                sx += ((u.min() + u.max()) / 2 - (left + rt) / 2) * d / k
                sz += ((v.min() + v.max()) / 2 - (low + high) / 2) * d / k / tall
            fits = close > 0.05 and u.max() - u.min() <= rt - left and v.max() - v.min() <= high - low
            near, far = (near, d) if fits else (d, far)
        aim = mid + right * sx + up * sz
        return aim + way * far, aim

    def _solids(self, i):
        """What can hide something on frame i."""
        return [n for n, p in self.nodes.items() if p.mesh is not None and p.role in ("", "eye", "set", "sign") and n != "Floor" and self.value(n, "fade", i) < 0.5]

    def _sees(self, part, spot, i):
        """Does the camera see this spot on the part, on frame i?"""
        q, solids = project(self, self._tip(part, spot, i)[None], i)[0][0], self._solids(i)
        who = raster(self, i, solids, q - 0.003, q + 0.003, 3, 3)[1][1, 1]
        return who >= 0 and solids[who] in self.family(part)

    def _spots(self, part, frames, grid=18):
        """Spots on a part for the dot of its label, the best first: seen on all these frames, calm, and far from the edge of the part.
        Each is (True, a point in the axes of the part), or (False, a way from its middle) for one that stands still while the part turns under it."""
        i = frames[len(frames) // 2] - self.first
        if part in self.dots:
            q, far = project(self, self._tip(part, (True, np.array(self.dots[part])), i)[None], i)
            if self.cuts and (far[0] <= 0 or abs(q[0] - 0.5).max() > 0.49):
                raise ValueError(f"the label for {part!r} has nothing to point at: its place on the cut is out of the picture then. Show it in another step, or {self.reveal}")
            if part not in self.unsure or self._sees(part, (True, np.array(self.dots[part])), i):
                return [(True, np.array(self.dots[part]))]
        fam = {n for n in self.family(part) if self.nodes[n].mesh is not None}
        solids = self._solids(i)
        q, far = project(self, np.concatenate([self.verts(n, i) for n in fam]), i)
        lo, hi = np.maximum(q.min(axis=0), 0), np.minimum(q.max(axis=0), 1)
        if far.min() <= 0 or (hi <= lo).any():
            raise ValueError(f"the label for {part!r} has nothing to point at: the part is out of the picture then" + (f". Show it in another step, or {self.reveal}" if self.cuts else ""))
        eye = self.world("Camera", i)
        depth, who = raster(self, i, solids, lo, hi, grid, grid)
        own = np.isin(who, [k for k, n in enumerate(solids) if n in fam])
        spots = lo + (hi - lo) * ((np.stack(np.meshgrid(np.arange(grid), np.arange(grid), indexing="ij"), axis=-1) + 0.5) / grid)
        inner, level = own.copy(), own.astype(int)
        while inner.any():
            pad = np.pad(inner, 1)
            inner = pad[1:-1, 1:-1] & pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
            level += inner
        out = []
        for a, b in sorted(zip(*np.nonzero(own)), key=lambda c: (-level[c], abs(c[0] - grid * 0.62) + abs(c[1] - grid / 2))):
            spot = spots[a, b]
            out.append(eye[:3, 3] + depth[a, b] * eye[:3, :3] @ ray(self, spot))
        tri = [np.concatenate(t) for t in zip(*(corners(Mesh(self.verts(n, i), self.nodes[n].mesh.f, self.nodes[n].mesh.m)) for n in fam))]
        hits = [(p, first_hit(eye[:3, 3], p, tri)) for p in out]  # a cell can hold a sliver of the part and have its middle beside it
        out = [eye[:3, 3] + t * (p - eye[:3, 3]) for p, t in hits if t is not None] or out
        if not out:
            front = solids[np.bincount(who[who >= 0]).argmax()] if (who >= 0).any() else "something"
            raise ValueError(f"the camera never sees {part!r} when its label shows: {front!r} covers it. Show it in another step, move what hides it, or {self.reveal}")
        looks = [k - self.first for k in frames] if len(frames) < 6 else [frames[k] - self.first for k in np.linspace(0, len(frames) - 1, 5).astype(int)]
        if len(out) > 60:
            out = out[:20] + out[20::len(out) // 40 + 1]
        back, middle = np.linalg.inv(self.world(part, i)), self.world(part, i)[:3, 3]
        ways = [[(True, self._skin(part, back[:3, :3] @ p + back[:3, 3], i)), (False, p - middle)] for p in out]
        at = np.zeros((len(out), 2, len(looks), 2))
        seen = np.zeros((len(out), 2, len(looks)), bool)
        for m, k in enumerate(looks):
            for b in (0, 1):
                at[:, b, m] = project(self, np.array([self._tip(part, w[b], k) for w in ways]), k)[0]
            lo, hi = np.maximum(at[:, :, m].min(axis=(0, 1)) - 0.01, 0), np.minimum(at[:, :, m].max(axis=(0, 1)) + 0.01, 1)
            if (hi <= lo).any():
                continue
            shown = [n for n in solids if self.value(n, "fade", k) < 0.5]
            many = np.clip(np.ceil((hi - lo) * (128, 72)), 6, 40).astype(int)
            own = np.isin(raster(self, k, shown, lo, hi, *many)[1], [j for j, n in enumerate(shown) if n in fam])
            cell = np.floor((at[:, :, m] - lo) / (hi - lo) * many).astype(int)
            inside = ((cell >= 0) & (cell < many)).all(axis=-1)
            seen[:, :, m] = inside & own[tuple(np.clip(cell, 0, many - 1).transpose(2, 0, 1))]
        roam = np.ptp(at, axis=2).max(axis=-1)
        cost = 10 * (1 - seen.mean(axis=2)) + 2 * roam + (0.0, 0.02) + 0.5 * np.arange(len(out))[:, None] / len(out)
        best = sorted(range(len(out)), key=lambda k: cost[k].min())
        return [ways[k][int(cost[k].argmin())] for k in best]

    def _skin(self, part, point, a, b=None):
        """The same spot of a part that changes its shape: from frame a to frame b; None is the shape it was made in."""
        node = self.nodes[part]
        if not node.keys:
            return point
        key = part, a, tuple(point)
        if key not in self.outer:
            v = node.mesh.v if a is None else self.local(part, a)
            t = np.array([(q[0], q[k], q[k + 1]) for q in node.mesh.f for k in range(1, len(q) - 1)])
            o, x, y = v[t[:, 0]], v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]
            dot = lambda p, q: (p * q).sum(axis=1)  # noqa: E731
            p, xx, xy, yy = point - o, dot(x, x), dot(x, y), dot(y, y)
            flat = np.maximum(xx * yy - xy * xy, 1e-18)
            s, u = (yy * dot(p, x) - xy * dot(p, y)) / flat, (xx * dot(p, y) - xy * dot(p, x)) / flat
            w = np.maximum(np.stack([1 - s - u, s, u], axis=1), 0)
            w /= w.sum(axis=1)[:, None]
            near = int(np.linalg.norm(np.einsum("nk,nkj->nj", w, v[t]) - point, axis=1).argmin())
            self.outer[key] = t[near], w[near]
        corner, w = self.outer[key]
        return w @ (node.mesh.v if b is None else self.local(part, b))[corner]

    def _tip(self, part, spot, i):
        """Where such a spot is on frame i, in the world."""
        rides, v = spot
        m = self.world(part, i)
        if rides:
            v = self._skin(part, v, None, i)
        return m[:3, :3] @ v + m[:3, 3] if rides else m[:3, 3] + v

    def _seen(self, w, i, spot=None):
        """Where the dot of a label is in the picture on frame i."""
        return project(self, self._tip(w["part"], spot or w["spot_at"], i)[None], i)[0][0]

    def finish(self, views=(), above=8.0, sides=("left", "right"), fill=1.0, across=(0.06, 0.94), corner=False, start=None):
        """Place the camera and every label, on these sides of the picture. views: [(step, parts), ...]: from that step on, those parts
        fill this share of their room, and the rest may leave the picture. across: the part of the picture, from left to right, that holds the subject.
        corner: the subject may reach down beside the note, because it is round and leaves the corner free. start: the parts to begin with.
        The camera comes as close as the words allow: it starts with the whole picture and steps back only as far as something would be covered."""
        if self.done:
            raise ValueError("finish() was called twice")
        if not self.subjects:
            raise ValueError("nothing to film: call subject(\"Name\") first")
        self._wheels()
        fit = int((0.9 * self.size[0] / self.size[1] / self.words - 2.6) / 0.53)  # letters in one line of a caption
        captions = [textwrap.wrap(c, fit) for c, *_ in self.steps]
        for n, c in enumerate(captions, 1):
            if len(c) > 2:
                raise ValueError(f"the caption of step {n} is too long: {len(self.steps[n - 1][0])} letters; at most {2 * fit - 8} fit. The voice says the rest")
        deep = max(self.words * (1.2 * len(c) + 0.5) if c else 0 for c in captions)
        scale = [r for r in self.sheet.rows if r.get("shown") == "not to scale"]
        low, high = 0.06, 0.905 - deep if deep else 0.92
        beside, balls = [w for w in self.wanted if not w["above"]], [w for w in self.wanted if "ball" in w]
        self.above = [w for w in self.wanted if w["above"]]
        over = [w for w in self.above if "ball" not in w]
        em = self.words * self.size[1] / self.size[0]
        self.note_left = 0.94 - (0.53 * len(self._note(scale)) + 1.6) * self.note * self.size[1] / self.size[0] if scale else 1.0
        every = sorted({f for a, b in self.spans for f in (a, (a + b) // 2, b)} | set(np.linspace(self.first, self.last, 24 if balls else 12).astype(int).tolist()))

        def width(w):
            return (max(map(len, w["words"].split("\n"))) * 0.53 + 1.1) * em
        self.views = [(1, list(start or self.subjects), self.first, self.first)]  # (step, parts, first frame, the frame on which the camera is there)
        if views and views[0][0] == 1:
            self.views, views = [(1, views[0][1], self.first, self.first)], views[1:]
        for n, parts in views:
            self._known(*parts)
            until = min([m for m, _ in views if m > n], default=len(self.steps) + 1)
            named = [p for _, ps, _ in self.steps[int(n) - 1:math.ceil(until) - 1] for p in ps]  # what these steps point at must be in the picture too
            self.views.append((n, self.subjects if set(parts) >= set(self.subjects) else list(dict.fromkeys([*parts, *named])), self.step(n)[0], self.step(n)[0] if n in self.cuts else self.there(n)))
            for w in beside + over:
                if w["step"] == n:  # words over a thing go along with it: room for them is made only where the camera stops
                    w["f0"] = max(w["f0"], self.views[-1][3] - (0 if w["above"] else 8))
        ends = [v[2] for v in self.views[1:]] + [self.last + 1]
        looks = [[f for f in every if there <= f < end] + sorted(set(np.linspace(there, end - 1, 16 if len(ends) > 1 else 2).astype(int).tolist())) for (*_, there), end in zip(self.views, ends)]

        def film(rooms):
            """The path of the camera, with the parts of every view inside its room."""
            stops = []
            for k, ((n, names, _, _), room) in enumerate(zip(self.views, rooms)):
                m, h = np.array([room[0] + room[1], room[2] + room[3]]) / 2, np.array([room[1] - room[0], room[3] - room[2]]) / 2 * (fill if k else 1)
                stops.append(self._frame(names, (m[0] - h[0], m[0] + h[0], m[1] - h[1], m[1] + h[1]), **{"above": above, "frames": looks[k], **self.cuts.get(n, {})}))
            at, aim = (np.repeat(np.array(p, float)[None], len(self.frames), axis=0) for p in stops[0])
            for was, now, (_, _, f0, there) in zip(stops, stops[1:], self.views[1:]):
                on = self.frames >= f0
                new = X.between(was, now, smooth((self.frames - f0) / (there - f0)) if there > f0 else np.ones(len(self.frames)))
                at[on], aim[on] = new[0][on], new[1][on]
            self.camera(at, aim, self.lens)
            for names, lay, parent, ends_at in self.winds:  # as thick in the picture as a viewer needs, also the farthest one; settle() steps back by up to 11% more
                fade = self.value(names[0], "fade", slice(None)) * np.ones(len(self.frames))
                blows = np.flatnonzero(fade <= fade.min() + 0.01)
                size = np.array([np.linalg.norm(self.world(parent, i)[:3, 0]) if parent else 1.0 for i in blows])
                blows, need = blows[size > 0.99 * size.max()], 0.0  # what carries it stands full-grown
                for i in blows[::max(1, len(blows) // 8)]:
                    m = self.world(parent, i) if parent else np.eye(4)
                    far = 1.12 * project(self, ends_at @ m[:3, :3].T + m[:3, 3], i)[1].max()
                    need = max(need, WIND / 2 * far * 36 / self.lens * self.size[1] / self.size[0] / np.linalg.norm(m[:3, 0]))
                lay(need)
            return stops

        def make_room(rooms):
            """Film; then take from each room what the words over things and the note in the corner need, until nothing is covered."""
            for _ in range(16):
                stops, short = film(rooms), np.zeros((len(rooms), 4))  # what is missing on the left, the right, below, above
                if balls:
                    short[0] = np.max([self._missing(w, width(w), low, high, every) for w in balls], axis=0)
                for k, look in enumerate(looks):
                    if over:
                        some = look[::max(1, len(look) // 5)] + look[-1:]
                        for w, at in self._tops(over, some, width).items():
                            x, y, w2, h2 = at.T
                            short[k] = np.maximum(short[k], [0.055 - (x - w2 / 2).min(), (x + w2 / 2).max() - 0.945, 0, (y + h2 / 2).max() - high] if len(at) else 0)
                    if scale and rooms[k][2] < 0.17 and self.cuts.get(self.views[k][0], {}).get("points") is None and self._in_corner(self.views[k][1], look):
                        short[k][2] = 0.015
                if short.max() < 0.002:
                    break
                rooms = [tuple(np.array(room) + (miss + 0.004 * (miss > 0)) * (1, -1, 1, -1)) for room, miss in zip(rooms, short)]
            return rooms, stops

        def settle(stops):
            """Closer with every step that names a part, and never quite still."""
            wide = stops[0]
            if len(stops) == 1:  # closer with every step that names a part; the last one fills the room, the first stands back
                moves = [n for n, (_, parts, _) in enumerate(self.steps, 1) if parts and n > 1] or [None]
                back = np.zeros(len(self.frames))
                for n in moves:
                    f0, f1 = self.step(n) if n else (self.first, self.last)
                    back += (1 - smooth((self.frames - f0) / min(f1 - f0, 1.5 * self.fps if n else 1e9))) / len(moves)
                at, aim = (np.array(p) for p in wide)
                self.camera(aim + (at - aim) * (1 + 0.07 * back)[:, None], np.broadcast_to(aim, (len(self.frames), 3)), self.lens)
            starts = [0] + [k for k, v in enumerate(self.views) if k and v[0] in self.cuts]
            if self.look == "real" and len(starts) == len(self.views):  # each picture ends as it was laid out, and comes there from farther back and from the left
                at, aim = self.path("Camera"), np.empty((len(self.frames), 3))
                for k, end in zip(starts, [self.views[n][2] - self.first for n in starts[1:]] + [len(self.frames)]):
                    on = slice(self.views[k][2] - self.first, end)
                    left = np.linspace((end - on.start) / self.fps, 0, end - on.start)  # seconds still to go
                    a = np.radians(-left * min(1, DRIFT[1] / left[0]) * DRIFT[0])
                    d, aim[on] = at[on] - stops[k][1], stops[k][1]
                    turned = np.stack([d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a), d[:, 2]], axis=1)
                    at[on] = aim[on] + turned * (1 + left * min(PUSH[0], PUSH[1] / left[0]))[:, None]
                self.camera(at, aim, self.lens)
                return
            # it never stands quite still: a slow move forward over the whole shot, along its own line of sight
            far = self.path("Camera")
            way = np.stack([self.world("Camera", i)[:3, 2] for i in range(len(self.frames))])
            rest, new = np.zeros(len(self.frames)), [0] + [k for k, v in enumerate(self.views) if k and v[0] in self.cuts] + [None]
            for k, up in zip(new, new[1:]):  # after a cut it begins again
                on = slice(self.views[k][2] - self.first, self.views[up][2] - self.first if up else None)
                rest[on] = np.linspace(1, 0, len(rest[on])) * 0.04 * np.linalg.norm(far[on] - np.array(stops[k][1]), axis=1)
            self.move("Camera", **dict(zip("xyz", (far + way * rest[:, None]).T)))
        when = {id(w): [f for f in every if max(w["f0"] + 8, self.first) <= f <= w["f1"] - 8] if not views else
                np.linspace(max(w["f0"] + 8, self.first), max(w["f0"] + 9, min(w["f1"], self.last) - 8), 7).astype(int).tolist() for w in beside}
        when = {k: v or [min(self.last, next(w["f0"] for w in beside if id(w) == k) + 12)] for k, v in when.items()}
        # a first look from the front, to see where each label would point
        film([(0.12, 0.88, 0.08, high)] * len(self.views))
        middle = {id(w): when[id(w)][len(when[id(w)]) // 2] for w in beside}
        for w in beside:  # a place that the template proposed, but something hides it
            if "others" in w and not self._sees(w["part"], w["others"][0], middle[id(w)] - self.first):
                del w["others"]
        target = {id(w): self._seen(w, middle[id(w)] - self.first, w["others"][0] if "others" in w else self._spots(w["part"], [middle[id(w)]])[0]) for w in beside}
        # labels go on the right; on both sides when there are many or the subject is wide
        cols = []
        for (n, names, f0, _), end in zip(self.views, ends):
            group = [w for w in beside if w["f0"] < end and w["f1"] > f0]
            i = min(end - 1, self.last) - self.first if n > 1 else 0
            pts = np.concatenate([project(self, self.family_verts(p, i), i)[0] for p in names])
            broad = np.ptp(pts[:, 0]) * self.size[0] > 1.5 * np.ptp(pts[:, 1]) * self.size[1]
            middle = pts[:, 0].min() + 0.4 * np.ptp(pts[:, 0])
            two = len(sides) > 1 and (len(group) > 4 or (broad and len(group) > 1))
            ranked = sorted(group, key=lambda w: target[id(w)][0])
            for k, w in enumerate(ranked):
                w.setdefault("side", "left" if two and k < len(ranked) // 2 and target[id(w)][0] <= middle else "right")
            cols.append([max([width(w) + 0.02 for w in group if w["side"] == s], default=0) for s in ("left", "right")])
        for share in (0.0, 0.5, 1.0) if beside else (1.0,):  # how much of the room at the sides is kept free for labels: as little as will do
            rooms = [(max(across[0], 0.06 + share * a), min(across[1], 0.94 - share * b), 0.08, high) for a, b in cols]
            aside = [w for w in over if w["may_aside"]]
            tries = []
            for way in (False, True) if aside else (False,):
                for w in aside:
                    w["aside"] = way
                for clear in (1.0, self.note_left - 0.02) if scale and not corner else (1.0,):  # over the note, or beside it
                    got = make_room([(a, b if k else min(b, clear), *rest) for k, (a, b, *rest) in enumerate(rooms)])
                    tries.append((sum(math.dist(*stop) for stop in got[1]), way, got[0]))
            _, way, rooms = min(tries, key=lambda t: t[:2])
            for w in aside:
                w["aside"] = way
            rooms, stops = make_room(rooms)
            settle(stops)
            for w in beside:  # now that the camera has its path: the spots as they are really seen
                w.pop("spot", None)
                if "others" not in w:
                    spots = self._spots(w["part"], when[id(w)])
                    inner = spots[:max(1, len(spots) * 3 // 4)]
                    w["others"] = [spots[0], *inner[1::max(1, len(inner) // 20)]]
                w["spot_at"] = w["others"][0]
            while any("spot" not in w for w in beside):  # those that show at the same time share a column
                now = [next(w for w in beside if "spot" not in w)]
                for w in beside:
                    if "spot" not in w and w not in now and any(w["f0"] < o["f1"] and o["f0"] < w["f1"] for o in now):
                        now.append(w)
                for side in ("left", "right"):
                    self._column([w for w in now if w["side"] == side], side, 0.15 if scale and side == "right" else low + 0.01, high)
            if not self._beside_part(beside, width, low + 0.01, high):
                break
        self._clear([w for w in self.above if "ball" in w], width, low, high)
        apart = self._apart([w for w in self.above if "ball" in w], width, low, high)
        tops = self._tops(over, self.frames, width)
        for k, w in enumerate(self.wanted):
            name = f"L{k + 1}." + w["part"]
            if "ball" in w:  # it goes along with a round thing, right over or under it, and needs no line
                spots = apart[id(w)]
                X.label(self, name, w["words"], (spots[:, 0], spots[:, 1]), f0=w["f0"], f1=w["f1"], height=self.words, hide=self._behind(w))
                self.nodes[name].over = {k for up in w.get("over", [w["part"]]) for k in self.family(up)}  # it may lie on these
            elif w["above"]:
                X.label(self, name, w["words"], (tops[id(w)][:, 0], tops[id(w)][:, 1]), f0=w["f0"], f1=w["f1"], height=self.words)
            else:
                X.label(self, name, w["words"], w["spot"], w["part"], self._points(w), w["f0"], w["f1"], height=self.words)
        for w in self.wanted:
            self._context(f"L{self.wanted.index(w) + 1}." + w["part"], w["f0"])
        many = sum(1 for c, *_ in self.steps if c)
        for n, (caption, (a, b)) in enumerate(zip(captions, self.spans), 1):
            if caption:
                X.label(self, f"Step{n}", "\n".join(caption), (0.5, 0.9525 - self.words * (1.2 * len(caption) + 0.5) / 2), f0=a if n > 1 else -20, f1=b if n < len(self.spans) else self.last + 20, step=n if many > 1 else None, height=self.words)
                self._context(f"Step{n}", a)
        if scale:
            note, hide = self._note(scale), np.zeros(len(self.frames))
            told = {p for p in {q for n, ps, *_ in self.views if self.cuts.get(n, {}).get("points") is not None for q in ps} | {w["part"] for w in self.wanted} if re.search(rf"\b{re.escape(self.sheet.words(p).split(':')[0].strip())}\b", note, re.I)}
            for (n, parts, a, _), end in zip(self.views, ends):  # a note about one part leaves the close views of the others free
                if told and self.cuts.get(n, {}).get("points") is not None and not told & set(parts):
                    hide[a - self.first:end - self.first] = 1
            X.label(self, "Note", note, (0.94, 0.06), height=self.note, hide=hide)
            if any(v.get("points") is not None for v in self.cuts.values()):  # a close view fills the corner too
                self.nodes["Note"].over = {k for n in self.subjects for k in self.family(n)}
        self.done = True
        return self

    def _in_corner(self, names, frames):
        """Does any of these things reach into the corner where the note stands?"""
        lo, hi = (self.note_left - 0.01, 0.0), (0.95, 0.15)
        for f in frames[::max(1, len(frames) // 5)] + frames[-1:]:
            i = f - self.first
            solids = [k for n in names for k in self.family(n) if self.nodes[k].mesh is not None and self.nodes[k].role not in ("label", "sign") and self.value(k, "fade", i) < 0.5]
            if (raster(self, i, solids, lo, hi, 24, 10)[1] >= 0).any():
                return True
        return False

    def _tops(self, labels, frames, width):
        """{label: (across, up, wide, high) for each of these frames} for words over a thing, or to the right of its top with "aside".
        They go along with the thing while the camera moves, and make way for each other and for what stands beside it."""
        out, size, things = {}, {}, list(dict.fromkeys(w["part"] for w in labels))
        frames = np.asarray(frames, int)

        def spot(points):
            return np.array([project(self, points, f - self.first)[0] for f in frames])
        for w in labels:
            wide, tall = width(w), self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5)
            size[id(w)] = wide, tall
            span = np.linspace(max(w["f0"], self.first), min(w["f1"], self.last), 8).astype(int) - self.first
            v = []
            for n in self.family(w["part"]):
                if self.nodes[n].mesh is not None and self.nodes[n].role != "label" and self.value(n, "fade", span[-1]) < 0.5:
                    v.append(self.verts(n, span[-1]))
                    if w.get("aside"):  # points along the edges too: a pyramid has corners only at its foot
                        a, b, c = corners(Mesh(v[-1], self.nodes[n].mesh.f, self.nodes[n].mesh.m))
                        v += [p + (q - p) * t for p, q in ((a, b), (b, c), (c, a)) for t in np.linspace(0.05, 0.95, 12)]
            v = np.concatenate(v)
            q = project(self, v, span[-1])[0]
            at = spot(v[[q[:, 0].argmin(), q[:, 0].argmax(), q[:, 1].argmax()]])
            x, y = (at[:, 0, 0] + at[:, 1, 0]) / 2, at[:, 2, 1] + 0.035 + tall / 2
            if w.get("aside"):  # clear of all that reaches as high as these words, from wherever the camera looks
                edge = []
                for i in span:
                    q = project(self, v, i)[0]
                    band = np.nonzero(q[:, 1] > q[:, 1].max() - tall - 0.015)[0]
                    edge.append(v[band[q[band, 0].argmax()]])
                x, y = spot(np.array(edge))[:, :, 0].max(axis=1) + 0.02 + wide / 2, at[:, 2, 1] - tall / 2
            out[id(w)] = np.stack([x, y, np.full(len(x), wide), np.full(len(x), tall)], axis=1)
        box = {n: spot(np.array(list(itertools.product(*zip(*self.box(n, self.last - self.first)))))) for n in things}
        shown = {n: self.first + int(np.argmin([self.value(n, "fade", i) > 0.5 for i in range(len(self.frames))])) for n in things}
        for w in labels:
            at = out[id(w)]
            for n in things:  # a taller thing beside it: move away from that, but stay over the own thing
                both = (frames >= max(w["f0"], shown[n])) & (frames <= w["f1"])
                if n != w["part"] and both.any() and not w.get("aside"):
                    lo, hi = box[n][both].min(axis=1), box[n][both].max(axis=1)
                    hit = (hi[:, 1] > at[both, 1] - at[both, 3] / 2) & (np.abs((lo + hi)[:, 0] / 2 - at[both, 0]) < (hi - lo)[:, 0] / 2 + at[both, 2] / 2 + 0.01)
                    if hit.any():
                        way = np.sign(at[both, 0] - (lo + hi)[:, 0] / 2)
                        need = ((hi - lo)[:, 0] / 2 + at[both, 2] / 2 + 0.01 - np.abs(at[both, 0] - (lo + hi)[:, 0] / 2)) * hit
                        k = int(need.argmax())
                        at[:, 0] += way[k] * min(need[k], 0.45 * size[id(w)][0])
        for k, w in enumerate(labels):  # two of them side by side: this one goes above
            for o in labels[:k]:
                both = (frames >= max(w["f0"], o["f0"])) & (frames <= min(w["f1"], o["f1"]))
                a, b = out[id(w)], out[id(o)]
                clear = (a[0, 3] + b[0, 3]) / 2 + 0.015
                if (both & (np.abs(a[:, 0] - b[:, 0]) < (a[:, 2] + b[:, 2]) / 2 + 0.012) & (np.abs(a[:, 1] - b[:, 1]) < clear)).any():
                    a[:, 1] = np.maximum(a[:, 1], b[:, 1] + clear)
        if len(frames) < len(self.frames):  # only while they show
            for w in labels:
                out[id(w)] = out[id(w)][(frames >= w["f0"]) & (frames <= w["f1"])]
        return out

    def _wheels(self):
        """Wheels that P.chain or P.gears turns are left to it, and gears whose teeth meet turn each other."""
        for k, (call, was) in self.turned.items():
            for c, v in was.items():
                if not np.array_equal(self.channels.get((k, c)), v):
                    raise ValueError(f"{call} moves {k!r} by itself: take out your st.spin or st.move of its {c}")
        toothed = [(n, *p.rim) for n, p in self.nodes.items() if getattr(p, "rim", (0, 0))[1]]
        for j, (a, r1, n1) in enumerate(toothed):
            for b, r2, _ in toothed[j + 1:]:
                x, y, z = (np.linalg.inv(self.world(a, 0)) @ self.world(b, 0))[:3, 3]
                pitch = math.tau * r1 / n1
                if frozenset((a, b)) not in self.meshed and abs(y) < 0.36 * pitch and math.hypot(x, z) < r1 + r2 + 1.1 * pitch:
                    raise ValueError(f"P.gear: the teeth of {a!r} and {b!r} meet, so one turns the other: use P.gears(st, [\"{a}\", \"{b}\"], turns) and no st.spin")

    def _context(self, label, frame):
        """In a view of a few parts, words may lie over the rest of the subject."""
        frame = max(frame, self.first)
        for k, (_, names, f0, there) in enumerate(self.views):  # also while the camera is on its way out of such a view
            left = f0 <= frame and (k + 1 == len(self.views) or frame <= self.views[k + 1][3] - (self.views[k + 1][0] in self.cuts))
            if left and names != self.subjects:
                near = label.startswith("Step") and self.cuts.get(self.views[k][0], {}).get("points") is not None  # a close view fills the picture, also under its caption
                rest = {k for n in self.subjects for k in self.family(n)} - {k for n in names if not near for k in self.family(n)}
                self.nodes[label].over = set(getattr(self.nodes[label], "over", ())) | rest

    def _points(self, w):
        """The dot of a label in the axes of its part, one for each frame."""
        return np.array([np.linalg.solve(self.world(w["part"], i)[:3, :3], self._tip(w["part"], w["spot_at"], i) - self.world(w["part"], i)[:3, 3]) for i in range(len(self.frames))])

    def _floor(self, right, low):
        """How low words may go that end here on the right: not onto the note in the corner."""
        return np.where(right > self.note_left - 0.01, max(low, 0.15), low)

    def _note(self, scale):
        said = [w for r in scale for w in ([r["words"]] if isinstance(r.get("words"), str) else r.get("words", [])) if "to scale" in w]
        names = [self.sheet.words(r["part"]).split(":")[0].replace("\n", " ") for r in scale if r.get("part")]
        return said[0] if said else (" and ".join(dict.fromkeys(names)) or "Model") + " not to scale"

    def _beside_part(self, labels, width, low, high):
        """A label whose line would run across another part goes where its line is short and crosses least, on an empty place if there is one.
        So does one that would lie on a thing. Returns whether any label still covers something."""
        cols, rows, poor, seen = 96, 54, False, {}

        def half(w):
            return np.array([width(w), self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5)]) / 2

        def middle(w):  # labels at the side are moved in from the edge
            x = w["spot"][0]
            return np.array((0.05 + half(w)[0] if x < 0.1 else 0.95 - half(w)[0] if x > 0.9 else x, w["spot"][1]))

        for w in labels:
            f0, f1 = max(self.first, w["f0"]), min(self.last, w["f1"])
            i = (f0 + f1) // 2 - self.first
            view = [v for v in self.views if v[2] <= i + self.first][-1]
            main = {k for n in view[1] for k in self.family(n)}
            solids = [n for n, p in self.nodes.items() if p.mesh is not None and not p.patch and p.role not in ("label", "set", "backdrop") and n != "Floor"]
            taken, box = np.zeros((cols, rows)), {}
            for m in [i] + [int(m) for m in np.linspace(0, len(self.frames) - 1, 15) if f0 + 4 <= m + self.first <= f1 - 4]:
                shown = [n for n in solids if self.value(n, "fade", m) < 0.5]
                if m not in seen:
                    seen[m] = raster(self, m, shown)[1]
                here = seen[m]
                if m == i:
                    own, names = here, shown
                    for n in shown:
                        q = project(self, self.verts(n, m), m)[0]
                        box[n] = q.min(axis=0), q.max(axis=0)
                pad = np.pad(np.array([1.0 if n in main or not set(self.subjects) - set(view[1]) else 0.4 for n in shown] + [0.0])[here], 1)  # what the camera has left may lie behind words
                taken = np.max([taken, pad[1:-1, 1:-1], pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]], axis=0)
            others = [o for o in labels if o is not w and o["f0"] < w["f1"] and w["f0"] < o["f1"]]
            free = lambda c, h: not (taken[tuple(slice(*np.clip((math.floor(a), math.ceil(b)), 0, m)) for a, b, m in zip((c - h) * (cols, rows), (c + h) * (cols, rows), (cols, rows)))] > 0.5).any()  # noqa: E731
            lines = [middle(o) + (self._seen(o, i) - middle(o)) * np.linspace(0, 1, 60)[:, None] for o in others]
            total = np.pad(taken.cumsum(axis=0).cumsum(axis=1), ((1, 0), (1, 0)))
            h = half(w)
            x, y = np.meshgrid(np.arange(0.051 + h[0], 0.95 - h[0], 0.02), np.arange(low + h[1], high - h[1], 0.02), indexing="ij")
            at = np.stack([x.ravel(), y.ravel()], axis=1)
            (a, b), (c, d) = (np.floor((at - h) * (cols, rows)).astype(int).T, np.ceil((at + h) * (cols, rows)).astype(int).T)
            full = (total[c, d] - total[a, d] - total[c, b] + total[a, b]) / ((c - a) * (d - b))
            ground = 2 * full + 0.5 * (full > 0)
            ground = ground + 9 * ((at[:, 0] + h[0] > self.note_left - 0.01) & (at[:, 1] - h[1] < 0.15))  # the note
            for o in others:
                ground = ground + 9 * (np.abs(at - middle(o)) < h + half(o) + 0.015).all(axis=1)
            for line in lines:  # nor on the line of another label
                ground = ground + 3 * (np.abs(line - at[:, None]) < h + 0.01).all(axis=2).any(axis=1)
            best = (np.inf, None, None)
            family = set(self.family(w["part"]))

            def over(way, tip):
                """The share of these ways that runs over other parts; not over what lies round the dot, for every line crosses that."""
                free = np.array([n in family or bool(((box[n][0] <= tip) & (tip <= box[n][1])).all()) for n in names] + [True])  # the last: nothing there
                cell = np.clip(np.floor(way * (cols, rows)).astype(int), 0, (cols - 1, rows - 1))
                return (~free[own[cell[..., 0], cell[..., 1]]]).mean(axis=-1)
            tip = self._seen(w, i)
            start = np.clip(tip, middle(w) - h, middle(w) + h)
            way = start + (tip - start) * np.linspace(0, 1, 40)[:, None]
            if max(over(way, tip) * math.hypot(tip[0] - start[0], (tip[1] - start[1]) * self.size[1] / self.size[0]), crossed(self, start, tip, w["part"], i)[1]) <= 0.06 and free(middle(w), h):
                continue
            for k, spot in enumerate(w["others"]):
                tip = self._seen(w, i, spot)
                start = np.clip(tip, at - h, at + h)
                way = start[:, None] + (tip - start)[:, None] * np.linspace(0, 1, 40)[None, :, None]
                long = np.hypot(*((tip - start) * (1, self.size[1] / self.size[0])).T)
                cost = ground + long * (1 + 8 * over(way, tip)) + 0.005 * k + 3 * (long < 0.03)
                for o in others:  # nor over the words or the line of another label
                    cost = cost + 3 * (np.abs(way - middle(o)) < half(o) + 0.01).all(axis=2).any(axis=1)
                    p, q = middle(o), self._seen(o, i)
                    side = lambda u, v, r: (v[..., 0] - u[..., 0]) * (r[..., 1] - u[..., 1]) - (v[..., 1] - u[..., 1]) * (r[..., 0] - u[..., 0])  # noqa: E731
                    cost = cost + 3 * ((side(start, tip, p) * side(start, tip, q) < 0) & (side(p, q, start) * side(p, q, tip) < 0))
                j = int(cost.argmin())
                if cost[j] < best[0]:
                    best = cost[j], at[j], spot
            if best[1] is not None:
                w["spot"], w["spot_at"] = tuple(best[1]), best[2]
            tip = self._seen(w, i)
            start = np.clip(tip, middle(w) - h, middle(w) + h)
            poor |= best[0] > 3 or not free(middle(w), h) or crossed(self, start, tip, w["part"], i)[1] > 0.06
        return poor

    def _apart(self, tags, width, low, high):
        """Where these labels go: a label that would meet an earlier one makes way, up or down, slowly enough to look calm."""
        way = {}
        for w in tags:
            at, tall = self._beside(w, width(w), w["ball"]), self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5)
            for o in tags:
                if id(o) in way:
                    both = (self.frames >= max(w["f0"], o["f0"])) & (self.frames <= min(w["f1"], o["f1"])) & (np.abs(at[:, 0] - way[id(o)][:, 0]) < (width(w) + width(o)) / 2 + 0.02)
                    clear = (tall + self.words * (1.2 * (o["words"].count("\n") + 1) + 0.5)) / 2 + 0.03
                    ways = []
                    for sign in (1, -1):
                        need = np.where(both, np.maximum(0, clear - sign * (at[:, 1] - way[id(o)][:, 1])), 0)
                        wide = np.lib.stride_tricks.sliding_window_view(np.pad(need, 8, mode="edge"), 17).max(axis=1)
                        push = np.convolve(np.pad(wide, 8, mode="edge"), np.ones(17) / 17, mode="valid")
                        y = at[:, 1] + sign * push
                        ways.append((max(0, (y + tall / 2).max() - high) + max(0, low - (y - tall / 2).min()), push.max(), sign * push))
                    if ways[0][1] > 0 and ways[1][1] > 0:
                        at = at + np.stack([0 * at[:, 1], min(ways, key=lambda v: v[:2])[2]], axis=1)
            way[id(w)] = at
        return way

    def _behind(self, w):
        """0 .. 1 per frame: how far the label fades because its thing is behind the round thing that carries it."""
        part, radius, _, _, hub = w["ball"]
        if hub not in dict(self.rounds):
            return None
        gone = np.array([behind(self, part, hub, dict(self.rounds)[hub], i) for i in range(len(self.frames))], float)
        return np.convolve(np.pad(gone, 4, mode="edge"), np.ones(9) / 9, mode="valid")

    def _missing(self, w, wide, low, high, frames):
        """How far these words stand out of the picture on these frames: (left, right, below, above), for the better place over or under."""
        part, radius, aside, sign, hub = w["ball"]
        tall, index = self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5), [f - self.first for f in frames if w["f0"] <= f <= w["f1"]]
        found = [np.zeros(4)]
        if index:
            q = [self._beside(w, wide, (part, radius, aside, way, hub), index) for way in ((sign,) if hub or aside else (sign, -sign))]
            found = [np.maximum(0, [0.03 + wide / 2 - x.min(), x.max() + wide / 2 - 0.97, (self._floor(x + wide / 2, low) + tall / 2 - y).max(), y.max() + tall / 2 - high + 0.01]) for x, y in (p.T for p in q)]
        return min(found, key=np.sum)

    def _beside(self, w, wide, ball, index=None):
        """Where the middle of a label goes, frame by frame, that keeps beside a round thing."""
        part, radius, aside, sign, hub = ball
        tall, spots = self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5), []
        for i in range(len(self.frames)) if index is None else index:
            eye, middle = self.world("Camera", i)[:3, :3], self.world(part, i)[:3, 3]
            a, b = aside, sign
            if hub:  # over it in the upper half of its way, else under it: so its words cover neither the middle nor the light from the side
                out = middle - self.world(hub, i)[:3, 3]
                x, y = np.array([out @ eye[:, 0], out @ eye[:, 1]]) / max(1e-9, math.hypot(out @ eye[:, 0], out @ eye[:, 1]))
                b = math.tanh(8 * (y - 0.3))
                a = math.copysign(math.sqrt(1 - b * b), x)
            on = abs(sign) < 1  # on the thing itself
            spots.append(project(self, np.array([middle + radius * (a * eye[:, 0] + b * eye[:, 1])]), i)[0][0] + ((wide / 2 + 0.01) * a if hub else 0, 0 if on else b * (0.02 + tall / 2)))
        return np.array(spots)

    def _clear(self, tags, width, low, high):
        """Put each label that keeps beside a round thing over or under it: where fewer other things and words pass."""
        wide = self.size[0] / self.size[1]
        box = {id(w): (width(w), self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5)) for w in tags}
        way = {id(w): self._beside(w, box[id(w)][0], w["ball"]) for w in tags}
        discs = {}
        for part, radius in {w["ball"][:2] for w in tags} | set(self.rounds):
            q = [project(self, np.array([self.world(part, i)[:3, 3], self.world(part, i)[:3, 3] + radius * self.world("Camera", i)[:3, 0]]), i)[0] for i in range(len(self.frames))]
            discs[part] = np.array([[*a, b[0] - a[0]] for a, b in q])

        def trouble(w, at):
            on = (self.frames >= w["f0"]) & (self.frames <= w["f1"])
            (bw, bh), bad = box[id(w)], 0
            bad += 9 * (on & ((at[:, 1] + bh / 2 > high - 0.01) | (at[:, 1] - bh / 2 < self._floor(at[:, 0] + bw / 2, low)))).sum()  # the caption and the note
            for part, d in discs.items():
                if part != w["ball"][0]:
                    dx, dy = np.maximum(np.abs(at[:, 0] - d[:, 0]) - bw / 2, 0), np.maximum(np.abs(at[:, 1] - d[:, 1]) - bh / 2, 0) / wide
                    bad += (on & (np.hypot(dx, dy) < d[:, 2])).sum()
            for o in tags:
                if o is not w:
                    both = on & (self.frames >= o["f0"]) & (self.frames <= o["f1"])
                    gap = np.abs(at - way[id(o)]) - (np.array(box[id(o)]) + (bw, bh)) / 2
                    bad += 3 * (both & (gap[:, 0] < 0.012) & (gap[:, 1] < 0.018)).sum()
            return bad
        for w in tags:
            part, radius, aside, sign, hub = w["ball"]
            if hub or aside:
                continue
            other = (part, radius, aside, -sign, hub)
            there = self._beside(w, box[id(w)][0], other)
            if trouble(w, there) < trouble(w, way[id(w)]):
                w["ball"], way[id(w)] = other, there

    def _column(self, labels, side, low, high):
        """Spread labels down one side so that they keep clear of each other and no two lines cross."""
        if not labels:
            return
        tall = {id(w): self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5) for w in labels}
        gap = 0.03
        if sum(tall.values()) + gap * (len(labels) - 1) > high - low:
            raise ValueError(f"{len(labels)} labels do not fit on the {side}: show at most five, or let some leave with until=")

        def seen(w, spot):
            return self._seen(w, max(0, min(self.last, w["f0"] + 12) - self.first), spot)
        tip = {id(w): seen(w, w["spot_at"]) for w in labels}
        x = 0.05 if side == "left" else 0.95

        def lay(order):
            y, top = [], high
            for w in order:
                mid = min(top - tall[id(w)] / 2, tip[id(w)][1])
                y.append(mid)
                top = mid - tall[id(w)] / 2 - gap
            floor = low
            for k in reversed(range(len(order))):
                y[k] = max(y[k], floor + tall[id(order[k])] / 2)
                floor = y[k] + tall[id(order[k])] / 2 + gap
            return y

        def crossings(order, y):
            em = self.words * self.size[1] / self.size[0]
            mid = {id(w): x + (1 if side == "left" else -1) * (max(map(len, w["words"].split("\n"))) * 0.53 + 1.1) * em / 2 for w in order}
            seg = [(np.array([mid[id(w)], b]), tip[id(w)]) for w, b in zip(order, y)]  # a line starts in the middle of its plate

            def turn(p, q, r):
                return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            count = sum(turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0 for (a, b), (c, d) in itertools.combinations(seg, 2))
            for k, (a, b) in enumerate(seg):  # nor may a line slip under another label
                for w, level in ((w, y[m]) for m, w in enumerate(order) if m != k):
                    wide = (max(map(len, w["words"].split("\n"))) * 0.53 + 1.3) * em
                    q = np.abs(a + (b - a) * np.linspace(0, 1, 40)[:, None] - (x, level))
                    count += bool(((q[:, 0] < wide) & (q[:, 1] < tall[id(w)] / 2 + 0.008)).any())
            return count
        first = sorted(labels, key=lambda w: -tip[id(w)][1])
        options = list(itertools.permutations(first)) if len(labels) <= 5 else [first]

        def settle():
            """(how often lines are in each other's way, their length, the order from the top)."""
            return min(((crossings(o, lay(o)), sum(math.hypot(tip[id(w)][0] - x, (tip[id(w)][1] - b) * self.size[1] / self.size[0]) for w, b in zip(o, lay(o))), n) for n, o in enumerate(options)))
        best = settle()
        for w in labels:  # still in each other's way: point at another spot of the part, the one with the shortest lines
            for point in w["others"] if best[0] else ():
                old, tip[id(w)] = tip[id(w)], seen(w, point)
                now = settle()
                if now[:2] < best[:2]:
                    best, w["spot_at"] = now, point
                else:
                    tip[id(w)] = old
        order = options[best[2]]
        for w, y in zip(order, lay(order)):
            w["spot"] = (x, y)

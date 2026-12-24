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
from audit import Mesh, corners, first_hit, project, raster, ray
from motion import smooth, track
from stage import Stage

PLACES = ("outdoors", "indoors", "space", "underwater", "studio")
NOTE, WORDS = 0.045, 0.05  # font sizes as shares of the height of a wide picture

SHORTEST, LONGEST = 1.2, 25.0  # seconds a step may last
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
        self.sheet = sheet.load(self.folder)
        if place not in PLACES:
            raise ValueError(f"place is one of: {', '.join(PLACES)}; not {place!r}")
        self.steps = []
        for n, s in enumerate(steps, 1):
            if isinstance(s, str) or not 2 <= len(s) <= 3 or not isinstance(s[0], str):
                raise ValueError(f"step {n} must look like (\"caption\", \"Part\") or (\"caption\", \"Part\", 4.0), not {s!r}")
            parts = [] if s[1] is None else [s[1]] if isinstance(s[1], str) else list(s[1])
            self.steps.append((s[0], parts, float(s[2]) if len(s) == 3 else 0.0))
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
        self.quiet = mute or self.voice is None
        self.place_name, self.done = place, False
        self.plan = {k: [] for k in ("support", "wheels", "vehicles", "talking", "attached", "solids", "may_touch", "feet", "joints", "whole", "in_frame")}
        self.offers, self.axes, self.wanted, self.subjects, self.above = {}, {}, [], [], []
        if place == "studio":
            self.paint("Studio", colours.get("floor", "#F2D9A6"), rough=0.95)
            self.paint("StudioWall", colours.get("wall", "#8CCDEA"))
            self.ground("Studio", "StudioWall")
        else:
            getattr(places, place)(self, **({"clouds": 0} if place == "outdoors" else {}), **colours)
        self.sky = "#16213F"  # dimmed parts sink into a dusk; a pale colour makes them look see-through

    # --- where a part is changed ---
    def add(self, name, *args, **more):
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
        """(first frame, last frame) of step n, counted from 1."""
        if not 1 <= n <= len(self.spans):
            raise ValueError(f"there is no step {n}: this shot has {len(self.spans)}")
        return self.spans[n - 1]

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
        colours = [colour] if isinstance(colour, str) else list(colour or [])  # two for a mesh from S.painted
        for c in colours if mesh is None else colours or [colour]:
            if not (isinstance(c, str) and len(c) == 7 and c[0] == "#"):
                raise ValueError(f"{name!r}: colour must look like \"#E8483F\", not {c!r}")
        if mesh is not None and max(mesh.m, default=0) >= len(colours):
            raise ValueError(f"{name!r}: this mesh has {max(mesh.m) + 1} colours: give [\"#base\", \"#pattern\"]")
        paint = {k: more.pop(k) for k in ("rough", "glow", "shell", "flat") if k in more}
        return self.add(name, mesh, [self.colour(c, **paint) for c in colours] or None, parent, at, turn, **more)

    def colour(self, colour, **paint):
        """The name of a paint in this colour, for X.flow and other calls that want one."""
        key = colour + "".join(f" {k}{v:g}" for k, v in paint.items())  # :g, for Blender crashes on a name that ends in a dot and ten digits or more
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
    def label(self, part, words=None, step=1, until=None, above=False, not_before=0):
        """Name a part from a step on (until the end, or the end of step `until`). finish() finds a free
        spot beside it, or right over it with above=True, and a point of the part that the camera sees."""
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
        self.wanted.append(dict(part=part, words=words, f0=start, f1=end, step=step, above=above))

    def point_out(self, stay=True, glow=0.35, dim=0.45):
        """For every step: label the parts it names; while it lasts, light them up and dim the parts beside them."""
        for n, (_, parts, _) in enumerate(self.steps, 1):
            for p in parts:
                if not any(w["part"] == p for w in self.wanted):
                    self.label(p, step=n, until=None if stay else n)
        for n, (_, parts, _) in enumerate(self.steps, 1):
            for p in parts:
                a = next(w["f0"] for w in self.wanted if w["part"] == p) + round(LEAD * self.fps) if n == next(w["step"] for w in self.wanted if w["part"] == p) else self.step(n)[0]
                b = self.step(n)[1]
                on = track(self.frames, (a, 0), (a + 8, 1), (b - 4, 1), (b + 4, 0))
                up = self.nodes[p].parent
                rest = [k for q in self.nodes.values() if up and q.parent == up and q.name not in parts for k in self.family(q.name)]
                for names, ch, much in ((self.family(p), "glow", glow), (rest, "dim", dim)):
                    for k in names:
                        if self.nodes[k].mesh is not None and self.nodes[k].role == "":
                            self.move(k, **{ch: np.maximum(self.channels.get((k, ch), 0), much * on)})

    # --- camera and layout ---
    def _frame(self, names, room, above, frames):
        """(at, aim) that holds these things inside room = (left, right, low, high), shares of the picture.
        It looks straight along +Y, so the horizon stays level."""
        pts = np.concatenate([self.verts(k, f - self.first) for n in names for k in self.family(n) for f in frames
                              if self.nodes[k].mesh is not None and not self.nodes[k].patch and self.nodes[k].role != "label" and self.value(k, "fade", f - self.first) < 0.5])
        ways = np.random.default_rng(0).normal(size=(400, 3))  # only the outermost points matter
        pts = pts[np.unique(np.concatenate([np.einsum("nj,kj->nk", pts, w).argmax(axis=0) for w in np.split(ways, 8)]))]
        e = math.radians(above)
        way, right = np.array([0, -math.cos(e), math.sin(e)]), np.array([1.0, 0, 0])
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

    def _spots(self, part, frames, grid=18):
        """Points of a part that the camera sees on all these frames, the one farthest from its own edge first."""
        i = frames[len(frames) // 2] - self.first
        fam = {n for n in self.family(part) if self.nodes[n].mesh is not None}
        solids = [n for n, p in self.nodes.items() if p.mesh is not None and p.role in ("", "eye", "set", "sign") and n != "Floor" and self.value(n, "fade", i) < 0.5]
        q, far = project(self, np.concatenate([self.verts(n, i) for n in fam]), i)
        lo, hi = np.maximum(q.min(axis=0), 0), np.minimum(q.max(axis=0), 1)
        if far.min() <= 0 or (hi <= lo).any():
            raise ValueError(f"the label for {part!r} has nothing to point at: the part is out of the picture then")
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
            raise ValueError(f"the camera never sees {part!r} when its label shows: something covers it. Show it in another step, or move what hides it")
        return i, out

    def finish(self, close=None, step=None, above=8.0, sides=("left", "right"), fill=1.0):
        """Place the camera and every label, on these sides of the picture. close=[parts], step=n: move in on those parts during step n,
        until they fill this share of their room."""
        if self.done:
            raise ValueError("finish() was called twice")
        if not self.subjects:
            raise ValueError("nothing to film: call subject(\"Name\") first")
        fit = int((0.9 * self.size[0] / self.size[1] / self.words - 2.6) / 0.53)  # letters in one line of a caption
        captions = [textwrap.wrap(c, fit) for c, *_ in self.steps]
        for n, c in enumerate(captions, 1):
            if len(c) > 2:
                raise ValueError(f"the caption of step {n} is too long: {len(self.steps[n - 1][0])} letters; at most {2 * fit - 8} fit. The voice says the rest")
        deep = max(self.words * (1.2 * len(c) + 0.5) if c else 0 for c in captions)
        scale = [r for r in self.sheet.rows if r.get("shown") == "not to scale"]
        low, high = 0.15 if scale else 0.07, 0.905 - deep if deep else 0.92
        every = sorted({f for a, b in self.spans for f in (a, (a + b) // 2, b)})
        beside = [w for w in self.wanted if not w["above"]]
        em = self.words * self.size[1] / self.size[0]

        def width(w):
            return (max(map(len, w["words"].split("\n"))) * 0.53 + 1.1) * em
        self.above = [w for w in self.wanted if w["above"]]
        head = max([self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5) + 0.05 for w in self.above], default=0.0)
        # a first look from the front, to see where each label would point
        room = (0.12, 0.88, low + 0.02, high - head)
        self.camera(*self._frame(self.subjects, room, above, every), lens=self.lens)
        target = {}
        for w in beside:
            shown = [f for f in every if w["f0"] + 8 <= f <= w["f1"] - 8] or [min(self.last, w["f0"] + 12)]
            i, spots = self._spots(w["part"], shown)
            inner = spots[:max(1, len(spots) * 3 // 4)]
            w["others"] = [(np.linalg.inv(self.world(w["part"], i)) @ np.array([*q, 1.0]))[:3] for q in [spots[0], *inner[::max(1, len(inner) // 20)]]]
            w["point"] = w["others"][0]
            target[id(w)] = project(self, spots[0][None], i)[0][0]
        # labels go on the right; on both sides when there are many or the subject is wide
        pts = np.concatenate([project(self, self.family_verts(n, 0), 0)[0] for n in self.subjects])
        broad = np.ptp(pts[:, 0]) * self.size[0] > 1.5 * np.ptp(pts[:, 1]) * self.size[1]
        middle = pts[:, 0].min() + 0.4 * np.ptp(pts[:, 0])
        two = len(sides) > 1 and (len(beside) > 4 or (broad and len(beside) > 1))
        ranked = sorted(beside, key=lambda w: target[id(w)][0])
        for k, w in enumerate(ranked):
            w["side"] = "left" if two and k < len(ranked) // 2 and target[id(w)][0] <= middle else "right"
        cols = {s: max([width(w) for w in beside if w["side"] == s], default=0) for s in ("left", "right")}
        room = (max(0.06, 0.05 + cols["left"] + 0.03 if cols["left"] else 0.06), min(0.94, 0.95 - cols["right"] - 0.03 if cols["right"] else 0.94), low + 0.02, high - head)
        wide = self._frame(self.subjects, room, above, every)
        if close:
            self._known(*close)
            f0, f1 = self.step(step)
            (a, b), (c, d) = ((m - fill * h, m + fill * h) for m, h in (((room[0] + room[1]) / 2, (room[1] - room[0]) / 2), ((room[2] + room[3]) / 2, (room[3] - room[2]) / 2)))
            X.zoom(self, wide, self._frame(close, (a, b, c, d), above, [f1]), f0, f0 + 0.6 * (f1 - f0), self.lens)
        else:  # closer with every step that names a part; the last one fills the room, the first stands back
            moves = [n for n, (_, parts, _) in enumerate(self.steps, 1) if parts and n > 1] or [None]
            back = np.zeros(len(self.frames))
            for n in moves:
                f0, f1 = self.step(n) if n else (self.first, self.last)
                back += (1 - smooth((self.frames - f0) / min(f1 - f0, 1.5 * self.fps if n else 1e9))) / len(moves)
            at, aim = (np.array(p) for p in wide)
            self.camera(aim + (at - aim) * (1 + 0.14 * back)[:, None], np.broadcast_to(aim, (len(self.frames), 3)), self.lens)
        # it never stands quite still: a slow move forward over the whole shot, along its own line of sight
        far = self.path("Camera")
        way = np.stack([self.world("Camera", i)[:3, 2] for i in range(len(self.frames))])
        rest = np.linspace(1, 0, len(self.frames)) * 0.05 * np.linalg.norm(far - np.array(wide[1]), axis=1)
        self.move("Camera", **dict(zip("xyz", (far + way * rest[:, None]).T)))
        for side in ("left", "right"):
            self._column([w for w in beside if w["side"] == side], side, low, high)
        over = []
        for k, w in enumerate(self.wanted):
            name = f"L{k + 1}." + w["part"]
            if w["above"]:
                q = np.concatenate([project(self, self.family_verts(w["part"], f - self.first), f - self.first)[0] for f in (min(self.last, w["f0"] + 12), min(self.last, w["f1"]))])
                high_, wide_ = self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5), width(w)
                x, y = (q[:, 0].min() + q[:, 0].max()) / 2, q[:, 1].max() + 0.035 + high_ / 2
                for x0, y0, w0, h0 in over:  # two of them side by side: this one goes above
                    if abs(x - x0) < (wide_ + w0) / 2 + 0.01 and abs(y - y0) < (high_ + h0) / 2 + 0.015:
                        y = y0 + (high_ + h0) / 2 + 0.015
                over.append((x, y, wide_, high_))
                X.label(self, name, w["words"], (x, y), None, f0=w["f0"], f1=w["f1"], height=self.words)
            else:
                X.label(self, name, w["words"], w["spot"], w["part"], tuple(w["point"]), w["f0"], w["f1"], height=self.words)
        many = sum(1 for c, *_ in self.steps if c)
        for n, (caption, (a, b)) in enumerate(zip(captions, self.spans), 1):
            if caption:
                X.label(self, f"Step{n}", "\n".join(caption), (0.5, 0.9525 - self.words * (1.2 * len(caption) + 0.5) / 2), f0=a if n > 1 else -20, f1=b if n < len(self.spans) else self.last + 20, step=n if many > 1 else None, height=self.words)
        if scale:
            said = [w for r in scale for w in ([r["words"]] if isinstance(r.get("words"), str) else r.get("words", [])) if "to scale" in w]
            names = [self.sheet.words(r["part"]).split(":")[0].replace("\n", " ") for r in scale if r.get("part")]
            X.label(self, "Note", said[0] if said else (" and ".join(dict.fromkeys(names)) or "Model") + " not to scale", (0.94, 0.06), height=self.note)
        self.done = True
        return self

    def _column(self, labels, side, low, high):
        """Spread labels down one side so that they keep clear of each other and no two lines cross."""
        if not labels:
            return
        tall = {id(w): self.words * (1.2 * (w["words"].count("\n") + 1) + 0.5) for w in labels}
        gap = 0.03
        if sum(tall.values()) + gap * (len(labels) - 1) > high - low:
            raise ValueError(f"{len(labels)} labels do not fit on the {side}: show at most five, or let some leave with until=")

        def seen(w, point):
            i = max(0, min(self.last, w["f0"] + 12) - self.first)
            return project(self, (self.world(w["part"], i) @ np.array([*point, 1.0]))[None, :3], i)[0][0]
        tip = {id(w): seen(w, w["point"]) for w in labels}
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
                    best, w["point"] = now, point
                else:
                    tip[id(w)] = old
        order = options[best[2]]
        for w, y in zip(order, lay(order)):
            w["spot"] = (x, y)

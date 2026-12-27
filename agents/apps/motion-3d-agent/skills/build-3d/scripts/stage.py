"""A whole scene as plain data: parts, motion per frame, paint, lights, camera. No 3D engine.

The same Stage is checked by preflight.py and turned into a Blender file by to_blender.py, so most
faults show before anything is built.
"""
import math

import numpy as np

from shapes import TAU, Mesh

CHANNELS = ("x", "y", "z", "rx", "ry", "rz", "sx", "sy", "sz")
SHOWN = ("fade", "dim", "glow")  # 0..1 each: see-through, pushed into the background, picked out


def rotation(rx, ry, rz):
    """Turn order for every part: pitch about Y first, then roll about X, then yaw about Z."""
    (a, b, c), (d, e, f) = (math.cos(t) for t in (rx, ry, rz)), (math.sin(t) for t in (rx, ry, rz))
    x = np.array([[1, 0, 0], [0, a, -d], [0, d, a]])
    y = np.array([[b, 0, e], [0, 1, 0], [-e, 0, b]])
    z = np.array([[c, -f, 0], [f, c, 0], [0, 0, 1]])
    return z @ x @ y


def angles(m):
    """The (rx, ry, rz) that give a rotation matrix."""
    return (math.asin(max(-1, min(1, m[2, 1]))), math.atan2(-m[2, 0], m[2, 2]), math.atan2(-m[0, 1], m[1, 1]))


class Node:
    def __init__(self, name, parent, mesh, paint, at, turn, line, shadow, keys, patch, role, text):
        self.name, self.parent, self.mesh, self.line, self.shadow = name, parent, mesh, line, shadow
        self.paint = [paint] if isinstance(paint, str) else list(paint or [])
        self.keys, self.patch, self.role, self.text = keys or {}, patch, role, text
        self.rest = dict(zip(CHANNELS, [*at, *turn, 1, 1, 1]))
        self.turns, self.sticks = [], False  # see X.turn_into; sticks: its pattern stays on its skin, see X.reshape


class Stage:
    def __init__(self, first=1, last=120, fps=24, size=(1280, 720), look="round", sky="#8CCDEA"):
        if look not in ("ink", "round", "real"):
            raise ValueError("look is 'ink', 'round' or 'real'")
        self.first, self.last, self.fps, self.size, self.look, self.sky = first, last, fps, size, look, sky
        self.frames = np.arange(first, last + 1)
        self.nodes, self.channels, self.paints, self.voiced, self.arrows = {}, {}, {}, set(), {}
        self.changes = []  # what X.reshape and X.turn_into said they do, for the checks
        self.lamps = []  # look real: (part, a point in its axes, watts, colour), the light of something that glows
        self.winds = []  # see X.wind: (names, lay(radius), parent, where they end)
        self.lens, self.key_from, self.focus, self.floor, self._cache = 50, (-4, -5, 6), None, None, {}

    # --- building ---
    def paint(self, name, base, rough=0.45, glow=0.0, flat=False, shell=None, shade=None, light=None, lamp=None, halo=None, matter=None, file=None, relief=0.0):
        """A paint. matter: a ready material of matter.py, for the look real; "picture" takes its colours from a file. relief: 0 .. 1, how torn rock is. flat: the exact colour, unlit. glow: gives light of its own. shell 0..1: see-through,
        that opaque in the middle and solid at the rim, so what is inside shows. shade, light: ink look steps.
        lamp: (lamp part, body part, [(other body, its radius)]), set by sunlight(). halo: a soft glow, this strong; (strength, "X", 1) dies away towards that end."""
        self.paints[name] = dict(base=base, rough=rough, glow=glow, flat=flat, shell=shell, shade=shade, light=light, lamp=lamp, halo=halo, matter=matter, file=file, relief=relief)
        return name

    def add(self, name, mesh=None, paint=None, parent=None, at=(0, 0, 0), turn=(0, 0, 0), line=None,
            shadow=None, keys=None, patch=False, role="", text=""):
        """A part, or an empty pivot when mesh is None. line: outline width; None is 1.2 cm, 0 is none.
        shadow: None decides: a lamp, a sun, a sign, a flat symbol, far scenery and labels cast none.
        role: "" solid, "set" fixed scenery, "backdrop" far scenery that nothing touches, "label" on-screen, "sign" an arrow or bead, "eye" see eye()."""
        if name in self.nodes:
            raise ValueError(f"two parts are named {name!r}")
        if parent is not None and parent not in self.nodes:
            raise ValueError(f"{name!r}: no parent {parent!r}")
        line = (0 if mesh is None or patch or role in ("backdrop", "label") else 0.012) if line is None else line
        node = Node(name, parent, mesh, paint, at, turn, line, shadow, keys, patch, role, text)
        for p in node.paint if mesh is not None else ():
            if p not in self.paints:
                raise ValueError(f"{name!r}: no paint {p!r}")
        if mesh is not None and max(mesh.m) >= len(node.paint):
            raise ValueError(f"{name!r}: a face uses a paint slot that is not given")
        if shadow is None:
            node.shadow = not (patch or role in ("backdrop", "label", "sign") or self.shines(node))
        self.nodes[name] = node
        return name

    def shines(self, node):
        """Is every paint of this part a light of its own, or unlit?"""
        return bool(node.paint) and all(self.paints[p]["flat"] or self.paints[p]["glow"] >= 0.5 for p in node.paint)

    def move(self, name, **values):
        """Set channels (x y z rx ry rz sx sy sz, or fade dim glow) to one number or one value per frame."""
        for ch, v in values.items():
            if ch not in CHANNELS + SHOWN:
                raise ValueError(f"no channel {ch!r}")
            v = np.broadcast_to(np.asarray(v, float), (len(self.frames),)).copy()
            if not np.isfinite(v).all():
                raise ValueError(f"{name}.{ch}: not a number")
            self.channels[name, ch] = v
        self.nodes[name]
        self._cache.clear()

    def sunlight(self, lamp, body, blockers=()):
        """Light `body`, and all it carries, from the part `lamp`, wherever the two move: a day side, a night side and a
        soft edge between them. blockers: [(part, radius)] that can throw their shadow on it. Do not turn or scale
        `lamp` and `body` themselves: turn a pivot below the body."""
        for n in self.family(body):
            node = self.nodes[n]
            if node.mesh is None or node.role != "":
                continue
            new = []
            for p in node.paint:
                key = f"{p} in {body}"
                if key not in self.paints:
                    self.paints[key] = {**self.paints[p], "lamp": (lamp, body, list(blockers))}
                new.append(key)
            node.paint = new

    def key(self, name, key, values):
        """Move a part towards one of its keyed shapes, 0..1: one number or one value per frame."""
        if key not in self.nodes[name].keys:
            raise ValueError(f"{name!r} has no shape key {key!r}")
        self.channels[name, "#" + key] = np.broadcast_to(np.asarray(values, float), (len(self.frames),)).copy()
        self._cache.clear()

    def talk(self, controls, curve):
        """Drive face keys [(part, key)] from the mouth curve. The only door from the voice to the scene."""
        for name, key in controls:
            if not self.nodes[name].patch:
                raise ValueError(f"{name!r}: the voice may only move a face patch")
            self.key(name, key, curve)
            self.voiced.add(f"{name}#{key}")

    def ground(self, paint, wall=None, height=0.0):
        """The floor, curving up into a wall far behind. The wall may have its own paint."""
        h = 26.0
        self.floor = {"paint": paint, "wall": wall, "height": height}
        return self.add("Floor", Mesh(np.array([(-h, -14, height), (h, -14, height), (h, 4, height), (-h, 4, height)]),
                                      [(0, 1, 2, 3)], [0]), paint, line=0, shadow=False, role="set")

    def eye(self, name, parent, at, size, lid, gaze=(0, 0), blink=0, turn=0.0, tilt=0.0):
        """An eye from eyes.py. It faces -Y before its parent turns it. gaze (across, up) and blink:
        numbers or one value per frame. turn and tilt: the slope
        of the head there, in radians. The plain ball here only stands in for it in the checks."""
        a = np.arange(24) * TAU / 24
        b = np.linspace(-TAU / 4, TAU / 4, 13)[1:-1]
        v = [(0, 0, -1)] + [(np.cos(q) * np.cos(t), np.cos(q) * np.sin(t), np.sin(q)) for q in b for t in a] + [(0, 0, 1)]
        f = [(0, 1 + (i + 1) % 24, 1 + i) for i in range(24)]
        f += [(1 + k * 24 + i, 1 + k * 24 + (i + 1) % 24, 25 + k * 24 + (i + 1) % 24, 25 + k * 24 + i) for k in range(10) for i in range(24)]
        f += [(len(v) - 1, 241 + i, 241 + (i + 1) % 24) for i in range(24)]
        self.add(name, Mesh(np.array(v) * size, f, [0] * len(f)), lid, parent, at, (0, 0, turn), line=0, role="eye")
        n = len(self.frames)
        self.nodes[name].eye = dict(size=size, tilt=tilt, gaze=[np.broadcast_to(np.asarray(g, float), (n,)) for g in gaze],
                                    blink=np.broadcast_to(np.asarray(blink, float), (n,)))
        return name

    def camera(self, at, aim, lens=50, focus=None):
        """at and aim: one point, or one point per frame. focus: a part to keep sharp while the distance
        softens; leave it out when the shot has labels, which would blur too."""
        n = len(self.frames)
        at, aim = (np.broadcast_to(np.asarray(p, float), (n, 3)) for p in (at, aim))
        turn = []
        for p, q in zip(at, aim):
            back = (p - q) / np.linalg.norm(p - q)
            right = np.cross((0, 0, 1), back)
            right /= np.linalg.norm(right)
            turn.append(angles(np.stack([right, np.cross(back, right), back], axis=1)))
        if "Camera" not in self.nodes:
            self.add("Camera")
        turn = np.unwrap(np.array(turn), axis=0)
        self.move("Camera", **dict(zip(CHANNELS[:6], [*at.T, *turn.T])))
        self.lens, self.focus = lens, focus

    def fit(self, names, side=-90, above=8, lens=50, margin=0.08, frames=None, pan=(0, 0)):
        """(at, aim) for a camera that holds these subjects over the given frames, inside the margin.
        side: degrees around the subject from its +X; above: degrees up; pan shifts the subject in the frame."""
        pick = range(0, len(self.frames), max(1, len(self.frames) // 12)) if frames is None else [f - self.first for f in frames]
        # face patches lie on the body and follow the voice: left out, or a talking mouth would move the camera
        parts = [k for n in names for k in self.family(n) if self.nodes[k].mesh is not None and not self.nodes[k].patch]
        pts = np.concatenate([self.verts(k, i) for k in parts for i in pick])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        aim, a, e = (lo + hi) / 2, math.radians(side), math.radians(above)
        way = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        right = np.array([-math.sin(a), math.cos(a), 0])
        up = np.cross(way, right)
        tw = 18 / lens * (1 - 2 * margin)
        th = tw * self.size[1] / self.size[0]
        rel = pts - aim
        near, across, high = (np.einsum("nj,j->n", rel, k) for k in (way, right, up))
        d = (near + np.maximum(np.abs(across) / tw, np.abs(high) / th)).max()
        shift = -right * pan[0] * d * 36 / lens - up * pan[1] * d * 36 / lens * self.size[1] / self.size[0]
        return aim + shift + way * d, aim + shift

    # --- reading ---
    def value(self, name, ch, i):
        v = self.channels.get((name, ch))
        return v[i] if v is not None else self.nodes[name].rest.get(ch, 0.0)

    def world(self, name, i):
        """The world matrix (4, 4) of a part at frame index i."""
        if (name, i) not in self._cache:
            x, y, z, rx, ry, rz, *s = (self.value(name, c, i) for c in CHANNELS)
            m = np.eye(4)
            m[:3, :3] = rotation(rx, ry, rz) * s
            m[:3, 3] = x, y, z
            up = self.nodes[name].parent
            self._cache[name, i] = self.world(up, i) @ m if up else m
        return self._cache[name, i]

    def local(self, name, i):
        """A part's own vertices with its shape keys mixed in."""
        n = self.nodes[name]
        v = n.mesh.v
        for k, shape in n.keys.items():
            v = v + self.value(name, "#" + k, i) * (shape - n.mesh.v)
        return v

    def verts(self, name, i):
        m = self.world(name, i)
        return np.einsum("ij,nj->ni", m[:3, :3], self.local(name, i)) + m[:3, 3]

    def family(self, name):
        """A part and everything carried by it."""
        out = [name]
        for n in self.nodes.values():
            if n.parent in out:
                out.append(n.name)
        return out

    def family_verts(self, name, i):
        return np.concatenate([self.verts(n, i) for n in self.family(name) if self.nodes[n].mesh is not None])

    def family_tris(self, name):
        """Triangles that index family_verts."""
        out, base = [], 0
        for n in self.family(name):
            if self.nodes[n].mesh is not None:
                out += [(a + base, b + base, c + base) for a, b, c in tris(self.nodes[n].mesh)]
                base += len(self.nodes[n].mesh.v)
        return out

    def path(self, name):
        """World position of a part on every frame, (frames, 3)."""
        return np.array([self.world(name, i)[:3, 3] for i in range(len(self.frames))])

    def place(self, name, at=None, turn=None):
        """Give a part a world position (frames, 3) and world rotation matrices, whatever carries it."""
        up, loc, rot = self.nodes[name].parent, [], []
        for i in range(len(self.frames)):
            m = np.eye(4)
            m[:3, 3] = self.world(name, i)[:3, 3] if at is None else at[i]
            m[:3, :3] = rotation(0, 0, 0) if turn is None else turn[i]
            if up:
                m = np.linalg.inv(self.world(up, i)) @ m
            loc.append(m[:3, 3])
            rot.append(angles(m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)))
        self.move(name, **dict(zip(CHANNELS[:3], np.array(loc).T)))
        if turn is not None:
            self.move(name, **dict(zip(CHANNELS[3:6], np.unwrap(np.array(rot), axis=0).T)))

    def carry(self, thing, hand, f0, f1):
        """From f0 to f1 a loose thing stays exactly where it is in the hand; after f1 it stays put.
        Call it after the hand's motion is final, with the hand already at the thing on frame f0."""
        if self.nodes[thing].parent:
            raise ValueError(f"{thing!r} must be loose (no parent) to be carried")
        a, b = f0 - self.first, f1 - self.first
        hold = np.linalg.inv(self.world(hand, a)) @ self.world(thing, a)
        world = [self.world(thing, i) if i < a else self.world(hand, min(i, b)) @ hold for i in range(len(self.frames))]
        self.place(thing, [m[:3, 3] for m in world], [m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0) for m in world])


def tris(m: Mesh):
    """Faces as triangles, fanned from each face's first corner."""
    return [(q[0], q[i], q[i + 1]) for q in m.f for i in range(1, len(q) - 1)]

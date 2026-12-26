"""Ways to show an idea in 3D, on a Stage: cut open, take apart, flow, point at, compare, zoom.

Which one suits which idea: ../../explain-3d/references/techniques.md
"""
import numpy as np

import shapes
from motion import TAU, along, smooth, track

DEPTH = 0.3  # labels hang this many metres in front of the camera, so nothing in the scene can cover them


def show(st, names, **values):
    """Set fade, dim or glow (0..1, one number or one per frame) on parts and all they carry."""
    for name in [names] if isinstance(names, str) else names:
        for n in st.family(name):
            st.move(n, **values)


def focus(st, names, others, f0, f1, dim=0.7, glow=0.35, ease=8):
    """Between f0 and f1 pick out `names` and push `others` back."""
    on = track(st.frames, (f0, 0), (f0 + ease, 1), (f1 - ease, 1), (f1, 0))
    show(st, names, glow=glow * on)
    show(st, others, dim=dim * on)


def layers(bodies, cutter, lo, hi, cell=0.03, proud=0.004):
    """Nested solids cut open: [(name, distance function)] from the outside in -> {name: mesh}.

    Every inner layer's cut face stands `proud` metres in front of the one around it, so no two cut
    faces share a plane and flicker."""
    out = {}
    for i, (name, f) in enumerate(bodies):
        out[name] = shapes.skin(shapes.cut(f, lambda p, i=i: cutter(p) + i * proud, k=0), lo, hi, cell)
    return out


def explode(st, groups, axis, gap, f0, f1, back=None, stay=0):
    """Pull parts apart along one axis, then (back=(f2, f3)) put them together again, exactly.

    groups: parts, or lists of parts that move as one, in their order along the axis. Neighbours end
    `gap` metres apart. group number `stay` does not move. The farthest leaves first and returns last.
    Returns the distance each group moves."""
    way = np.array(axis, float) / np.linalg.norm(axis)
    groups = [[g] if isinstance(g, str) else list(g) for g in groups]
    span = []
    for g in groups:
        s = (np.concatenate([st.family_verts(n, 0) for n in g]) * way).sum(axis=1)
        span.append((s.min(), s.max()))
    move = [0.0] * len(groups)
    for i in range(stay + 1, len(groups)):
        move[i] = max(0, span[i - 1][1] + move[i - 1] + gap - span[i][0])
    for i in range(stay - 1, -1, -1):
        move[i] = min(0, span[i + 1][0] + move[i + 1] - gap - span[i][1])
    order = sorted((i for i in range(len(groups)) if move[i]), key=lambda i: -abs(move[i]))
    for turn, i in enumerate(order):
        late = turn / max(1, len(order)) * 0.5  # overlapping starts, each move the same length
        go = [(f0 + late * (f1 - f0), 0), (f0 + (late + 0.5) * (f1 - f0), 1)]
        if back:
            soon = (len(order) - 1 - turn) / max(1, len(order)) * 0.5
            go += [(back[0] + soon * (back[1] - back[0]), 1), (back[0] + (soon + 0.5) * (back[1] - back[0]), 0)]
        out = track(st.frames, *go)
        for n in groups[i]:
            st.place(n, at=st.path(n) + out[:, None] * move[i] * way)
    return move


def flow(st, name, points, count, seconds, size, paint, f0=None, f1=None, parent=None):
    """Beads that travel along a path at one speed, evenly spaced: the direction of a flow. For a wire with its beads: wire().
    seconds: time for one bead to run the whole path. They come at f0 and stay to the end of the shot, or leave at f1."""
    p = np.array(points, float)
    length = path_length(p)
    f0 = st.first if f0 is None else f0
    on = smooth((st.frames - f0) / 6)
    if f1 is not None and f1 < st.last:  # what still flows at the end of the shot does not run dry in its last second
        on = np.minimum(on, smooth((f1 - st.frames) / 6))
    names = []
    for i in range(count):
        t = ((st.frames - st.first) / st.fps / seconds + i / count) % 1
        at = along(p, t * length)[0]
        n = st.add(f"{name}.{i + 1}", shapes.ball(size, seg=16), paint, parent, line=0, shadow=False, role="sign")
        grow = np.maximum(1e-3, np.minimum(1, np.minimum(t, 1 - t) * 5) * on)
        st.move(n, x=at[:, 0], y=at[:, 1], z=at[:, 2], sx=grow, sy=grow, sz=grow, fade=on <= 0)
        names.append(n)
    return names


def wire(st, name, parent, points, radius, seconds=2.0, f0=None, colour="#2B2B33", beads="#FFD21F", bend=6.0, f1=None):
    """A wire or a pipe with round bends and, from f0 on, beads that run along it: electricity, water, blood. Both follow one path.
    points: its corners. seconds: time for one bead to run all of it. bend: the radius of its corners, in radii of the wire. beads=None: the wire alone."""
    if len({tuple(map(float, p)) for p in points}) < 2:
        raise ValueError(f"X.wire: {name!r} needs at least two points")
    p = shapes.bend(points, bend * radius)
    st.part(name, shapes.tube(p, radius, 12), colour, parent)
    if beads:
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        long = float(run[-1])
        p = np.stack([np.interp(np.linspace(0, long, 120), run, p[:, k]) for k in range(3)], axis=1)  # evenly close, so that the beads stay on it
        count = max(2, min(40, round(long / (9 * radius))))
        flow(st, name + ".bead", p, count, seconds, 2.1 * radius, st.colour(beads, glow=1.2), f0, f1, parent)
    return name


def wind(st, name, parent, middle, way, wide, tall, long, seconds=2.4, colour="#174EA6", f0=None, f1=None):
    """Wind, or anything that blows or pushes over a whole width: rows of large arrows that glide along, one after the other.
    middle: the point they blow towards; they end there. way: their direction, such as (0, 1, 0). wide, tall: what they cover, such as a whole rotor.
    long: how far each one goes. The camera of a template makes them thick enough to see in the picture."""
    way = np.array(way, float) / np.linalg.norm(way)
    side = np.cross(way, (0, 0, 1) if abs(way[2]) < 0.9 else (0, 1, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, way)
    on = smooth((st.frames - f0) / 8) if f0 is not None else np.ones(len(st.frames))
    if f1 is not None and f1 < st.last:
        on = np.minimum(on, smooth((f1 - st.frames) / 8))
    paint, spots = st.colour(colour, flat=True), ((-0.42, 0.25), (0.42, 0.25), (0.0, 0.46), (-0.34, -0.36), (0.34, -0.36))
    names = [f"{name}.{i + 1}" for i in range(len(spots))]

    def lay(thick):
        """Give the arrows this radius, but never so much that no shaft is left. Only their mesh and place: when they show is set once, below."""
        thick = min(thick, 0.08 * long)
        size = max(0.55 * long, 11 * thick)
        mesh = shapes.tube([(0, 0, 0), tuple(way * size)], thick, 12, head=5.5 * thick)
        for i, (n, (a, b)) in enumerate(zip(names, spots)):
            t = ((st.frames - st.first) / st.fps / seconds + i * 0.382) % 1
            at = np.array(middle, float) + side * a * wide + up * b * tall + way * ((t - 1) * (long - size) - size)[:, None]
            if n not in st.nodes:
                grow = np.clip(np.minimum(t, 1 - t) * 5, 1e-2, 1)
                st.add(n, mesh, paint, parent, line=0, shadow=False, role="sign")
                st.move(n, sx=grow, sy=grow, sz=grow, fade=1 - on)
            st.nodes[n].mesh = mesh
            st.move(n, x=at[:, 0], y=at[:, 1], z=at[:, 2])
    lay(0.012 * max(wide, tall))
    st.winds.append((names, lay, parent, np.array([np.array(middle, float) + side * a * wide + up * b * tall for a, b in spots])))
    return names


def rays(st, name, start, end, r0, r1, seconds=2.4, rows=3, colour="#FFE27A", parent=None, into=0.0):
    """Light or heat that goes from one place to another: a soft beam, r0 wide at the start and r1 at the end, with arrows gliding along it.
    into: how much farther the beam alone goes on, so that it ends inside the thing it lights."""
    a, b = np.array(start, float), np.array(end, float)
    long = np.linalg.norm(b - a)
    way = (b - a) / long
    side = np.cross(way, (0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    turn = np.stack([side, np.cross(way, side), way], axis=1)
    if name + " beam" not in st.paints:
        st.paint(name + " beam", colour, halo=(0.14, "XYZ"[int(np.abs(way).argmax())], float(np.sign(way[np.abs(way).argmax()]))))
        st.paint(name + " arrow", colour, flat=True)
    deep = long + into
    cone = shapes.lathe([(0, 0), (r0, 0), *[(r0 + (r1 - r0) * k / 8, deep * k / 8) for k in range(1, 8)], (r1, deep), (0, deep)], 48)
    st.add(name + ".beam", shapes.mesh(cone.v @ turn.T, cone.f), name + " beam", parent, tuple(a), line=0, shadow=False, role="sign")
    size = min(0.4 * long, 0.6)
    arrow_ = shapes.tube([(0, 0, 0), tuple(way * size)], 0.055 * size, 12, head=0.36 * size)
    names = [name + ".beam"]
    for i in range(rows):
        for k in range(2):
            t = ((st.frames - st.first) / st.fps / seconds + k / 2 + i * 0.17) % 1
            off = (i - (rows - 1) / 2) / max(1, rows - 1) * 1.3
            at = a + side * off * (r0 + (r1 - r0) * t)[:, None] + way * (t * (long - size))[:, None]
            grow = np.maximum(1e-2, np.minimum(1, np.minimum(t, 1 - t) * 7))
            n = st.add(f"{name}.{i}{k}", arrow_, name + " arrow", parent, line=0, shadow=False, role="sign")
            st.move(n, x=at[:, 0], y=at[:, 1], z=at[:, 2], sx=grow, sy=grow, sz=grow)
            names.append(n)
    return names


def path_length(points):
    """Length of the smooth curve that motion.along follows."""
    lo, hi = 0.0, 1.0
    while True:
        try:
            along(points, np.array([hi]))
            lo, hi = hi, hi * 2
        except ValueError:
            break
    for _ in range(40):
        mid = (lo + hi) / 2
        try:
            along(points, np.array([mid]))
            lo = mid
        except ValueError:
            hi = mid
    return lo


def arrow(st, name, points, radius, paint, ends=None, f0=None, f1=None, near=0.35):
    """An arrow along a smooth path. ends=(from, to): the parts it leaves and reaches; preflight checks
    that it does, within `near` metres, and that it is not drawn across them. f0, f1: when it shows."""
    p = np.array(points, float)
    curve = along(p, np.linspace(0, path_length(p), 40))[0]
    st.add(name, shapes.tube(curve, radius, head=radius * 7), paint, line=0, shadow=False, role="sign")
    st.arrows[name] = (ends, curve, near)
    appear(st, name, f0, f1)
    return name


def appear(st, names, f0=None, f1=None, ease=8):
    """Fade parts in from f0 and out by f1."""
    f = st.frames
    on = smooth((f - f0) / ease) if f0 is not None else np.ones(len(f))
    off = smooth((f1 - f) / ease) if f1 is not None else np.ones(len(f))
    show(st, names, fade=1 - np.minimum(on, off))


def to_scale(true_sizes, biggest, smallest=0.01):
    """{name: true size} -> {name: scene size}, all by one factor, so relative size stays true."""
    k = biggest / max(true_sizes.values())
    if min(true_sizes.values()) * k < smallest * biggest:
        raise ValueError("to_scale: the smallest is under 1% of the largest and would vanish. "
                         "Zoom between them in steps, or declare the picture not to scale")
    return {n: s * k for n, s in true_sizes.items()}


def zoom(st, start, end, f0, f1, lens=50):
    """Move the camera between two (at, aim) pairs, closing by the same ratio on every frame.
    A straight move would crawl at first and rush at the end."""
    st.camera(*between(start, end, smooth((st.frames - f0) / (f1 - f0))), lens)


def between(start, end, s):
    """(at, aim) on every frame, for a camera that is the share s (0 .. 1, one per frame) of the way between two pairs."""
    (a0, b0), (a1, b1) = [[np.array(x, float) for x in pair] for pair in (start, end)]
    d0, d1 = np.linalg.norm(a0 - b0), np.linalg.norm(a1 - b1)
    d = d0 * (d1 / d0) ** s
    w = s if abs(d1 / d0 - 1) < 1e-3 else (d - d0) / (d1 - d0)
    way = (a0 - b0) / d0 * (1 - s)[:, None] + (a1 - b1) / d1 * s[:, None]
    way /= np.linalg.norm(way, axis=1)[:, None]
    aim = b0 + (b1 - b0) * w[:, None]
    return aim + way * d[:, None], aim


def pill(w, h, radius, half):
    """A flat plate with round ends or corners, facing the camera."""
    a = np.arange(9) * TAU / 32
    pts = [(cx + radius * np.cos(t + q), cy + radius * np.sin(t + q)) for cx, cy, q in (
        (w / 2 - radius, h / 2 - radius, 0), (radius - w / 2, h / 2 - radius, TAU / 4),
        (radius - w / 2, radius - h / 2, TAU / 2), (w / 2 - radius, radius - h / 2, 3 * TAU / 4)) for t in a]
    return shapes.prism(pts, half, axis="Z")


def _thing_behind(st, i, x, y, size):
    """Does a part, not only the place, lie behind these words on frame i?"""
    # ponytail: looks at the corners of the meshes only; a large bare block could slip through. Sample its faces if that shows
    x, y = (float(np.ravel(p)[i if np.ndim(p) else 0]) for p in (x, y))
    see = np.linalg.inv(st.world("Camera", i))
    for n in st.nodes.values():
        if n.mesh is None or n.role != "" or st.value(n.name, "fade", i) > 0.5:
            continue
        q = np.c_[n.mesh.v, np.ones(len(n.mesh.v))] @ (see @ st.world(n.name, i)).T
        q = q[q[:, 2] < -1e-3]
        if (np.abs(q[:, :2] * DEPTH / -q[:, 2:3] - (x, y)) < np.array(size) / 2).all(axis=1).any():
            return True
    return False


def label(st, name, text, place, part=None, point=(0, 0, 0), f0=None, f1=None, height=0.05, step=None,
          plate="#FFFFFF", ink="#26304A", accent="#E8483F", hide=None):
    """Words on a small round-ended plate, fixed on the screen, with a line that follows a point of a
    part. Set the camera first. One short line; step puts a number in a coloured disc before it.

    place: (across, up) of the middle of the plate, 0..1 of the frame, each one number or one per frame, moved in from the edge if needed.
    point: in the part's own axes, one for all or one per frame. height: font size as a share of the frame height.
    hide: 0 shown .. 1 hidden, one per frame, for a label whose thing goes out of sight.
    With real materials the plate stays unseen: open letters with an edge, and no disc; white in a dark place, dark in a bright one."""
    bare = st.look == "real"
    if bare:
        behind = st.paints[next(k for k in ("Night", "SkyWall", "RoomWall", st.floor and (st.floor["wall"] or st.floor["paint"])) if k in st.paints)]["base"]
        if "Studio" in st.paints:  # its edges are darker than its paint
            behind = "#" + "".join(f"{int(behind[i:i + 2], 16) // 2:02X}" for i in (1, 3, 5))
        bright = sum(w * int(behind[i:i + 2], 16) for w, i in ((0.3, 1), (0.59, 3), (0.11, 5))) > 120
        plate, ink = ("#FFFFFF", "#10172B") if bright else ("#0A0814", "#FFFFFF")
        behind = "#FFFFFF" if bright else behind
        accent, step = ink, None
    w = DEPTH * 36 / st.lens
    h = w * st.size[1] / st.size[0]
    em, lines = height * h, text.split("\n")
    disc = 1.35 * em if step is not None else 0
    size = (max(map(len, lines)) * em * 0.53 + em * 1.1 + disc, em * (1.2 * len(lines) + 0.5))
    for p, colour in ((plate, "plate"), (ink, "ink"), (accent, "accent")):
        if "Label." + colour not in st.paints:
            st.paint("Label." + colour, p, flat=True, glow=0.35 if (p == "#FFFFFF" if bare else colour == "plate") else 0.0)
    if size[0] > 0.9 * w:
        raise ValueError(f"label {name!r} is wider than the picture: break the line or shorten it")
    # kept inside the safe area, 5% from each edge
    places_ = [np.clip((np.asarray(p, float) - 0.5) * full, -0.449 * full + own / 2, 0.449 * full - own / 2) for p, full, own in zip(place, (w, h), size)]
    x, y = (float(np.ravel(p)[0]) for p in places_)
    on = np.ones(len(st.frames))
    cuts = [st.step(n)[0] for n in getattr(st, "cuts", ())]  # there the words change with the picture, not before or after it
    if f0 is not None:
        on = np.minimum(on, st.frames >= f0 if f0 in cuts else smooth((st.frames - f0) / 8))
    if f1 is not None:
        on = np.minimum(on, st.frames <= f1 if f1 + 1 in cuts else smooth((f1 - st.frames) / 8))

    if hide is not None:
        on = np.minimum(on, 1 - hide)

    moving = any(np.ndim(p) for p in places_)
    grow = 0.8 + 0.2 * on  # never see-through: half a fade is grey grain over a dark place, and nobody can read it

    def put(suffix, mesh, paint, z, dx=0.0, dy=0.0, solid=1.0, **more):
        n = st.add(name + suffix, mesh, "Label." + paint, "Camera", ((x + dx) * z, (y + dy) * z, -DEPTH * z), role="label", **more)
        st.move(n, fade=1 - (on > 0) * solid, sx=grow, sy=grow)
        if moving or dx or dy:
            st.move(n, x=(places_[0] + dx * grow) * z, y=(places_[1] + dy * grow) * z)
        return n
    curve = min(size[1] / 2, em * 0.85) * 0.999
    put("", pill(*size, curve, em * 0.01), "plate", 1.0)
    st.nodes[name].unseen = bare  # the checks still measure it
    if bare:
        put(".edge", None, "plate", 1.0, text=text)
        st.nodes[name + ".edge"].fit, st.nodes[name + ".edge"].bold = (em, size[0] - em * 0.8), 0.09
        shown = np.flatnonzero(on > 0)
        if len(shown) and any(_thing_behind(st, i, places_[0], places_[1], size) for i in shown[[0, len(shown) // 2, -1]]):  # on calm ground it would be a smear
            if "Label.shade" not in st.paints:
                st.paint("Label.shade", behind, flat=True, halo="dark")  # in a dark place its own colour, so that it does not show there
            put(".shade", shapes.block((size[0] * 1.35, size[1] * 1.7, em * 0.004), em * 0.001, 1), "shade", 1.04)  # soft all round: it is no box, and what lies behind the words sinks
    else:
        put(".soft", pill(size[0] + em * 0.12, size[1] + em * 0.12, curve + em * 0.06, em * 0.002), "ink", 1.03, 0, -em * 0.1, solid=0.16)
    put(".text", None, "ink", 0.985, disc / 2, text=text)
    st.nodes[name + ".text"].fit = (em, size[0] - em * 0.9 - disc)
    if bare:
        st.nodes[name + ".text"].bold = 0.025
    if step is not None:
        side = -size[0] / 2 + size[1] / 2 if len(lines) == 1 else -size[0] / 2 + em * 1.05
        put(".disc", shapes.lathe([(0, -em * 0.004), (em * 0.62, -em * 0.004), (em * 0.62, em * 0.004), (0, em * 0.004)], 32), "accent", 0.985, side)
        put(".step", None, "plate", 0.975, side, text=str(step))
        st.nodes[name + ".step"].fit = (em * 0.85, em)
    if part:
        tip, points = [], np.broadcast_to(np.asarray(point, float), (len(st.frames), 3))
        for i in range(len(st.frames)):
            q = np.linalg.inv(st.world("Camera", i)) @ st.world(part, i) @ np.array([*points[i], 1.0])
            if q[2] >= -1e-6:
                if on[i] <= 0:  # nobody sees it now, and the camera may be anywhere
                    tip.append(tip[-1] if tip else (x, y))
                    continue
                raise ValueError(f"label {name!r}: its point on {part!r} is behind the camera at frame {st.frames[i]}")
            tip.append(q[:2] * DEPTH / -q[2])
        tip = np.array(tip)
        gap = tip - (x, y)
        if bare:  # the line ends beside the words, not under them
            gap = gap * (1 - np.minimum(1, (np.array(size) / 2 / np.maximum(np.abs(gap), 1e-9)).min(axis=1)))[:, None]
        run = np.linalg.norm(gap, axis=1)
        for suffix, paint, thick, z in ((".halo", "plate", 0.24 if bare else 0.15, 1.02), (".line", "ink", 0.06, 1.01)):
            n = put(suffix, shapes.block((1, em * thick, em * 0.004), em * 0.001, 1), paint, z)
            st.move(n, x=(tip[:, 0] - gap[:, 0] / 2) * z, y=(tip[:, 1] - gap[:, 1] / 2) * z, rz=np.arctan2(gap[:, 1], gap[:, 0]), sx=np.maximum(run * z, 1e-5), sy=1)
        for suffix, paint, r, z in ((".ring", "plate", 0.25 if bare else 0.21, 1.0), (".dot", "accent", 0.13, 0.995)):
            n = put(suffix, shapes.lathe([(0, -em * 0.004), (em * r, -em * 0.004), (em * r, em * 0.004), (0, em * 0.004)], 24), paint, z)
            st.move(n, x=tip[:, 0] * z, y=tip[:, 1] * z)
        st.nodes[name].points_at = (part, points)
    return name


def spin(frames, fps, seconds, turns_from=0.0):
    """Steady turning, for an orbit, a gear or a globe. Positive is counter-clockwise seen from the axis tip."""
    return TAU * (turns_from + (frames - frames[0]) / fps / seconds)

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
    """Beads that travel along a path at one speed, evenly spaced: the direction of a flow.
    seconds: time for one bead to run the whole path. They grow in at the start and shrink at the end."""
    p = np.array(points, float)
    length = path_length(p)
    f0, f1 = st.first if f0 is None else f0, st.last if f1 is None else f1
    on = np.minimum(smooth((st.frames - f0) / 6), smooth((f1 - st.frames) / 6))
    names = []
    for i in range(count):
        t = ((st.frames - st.first) / st.fps / seconds + i / count) % 1
        at = along(p, t * length)[0]
        n = st.add(f"{name}.{i + 1}", shapes.ball(size, seg=16), paint, parent, line=0, shadow=False, role="sign")
        grow = np.maximum(1e-3, np.minimum(1, np.minimum(t, 1 - t) * 8) * on)
        st.move(n, x=at[:, 0], y=at[:, 1], z=at[:, 2], sx=grow, sy=grow, sz=grow, fade=on <= 0)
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
    if not hasattr(st, "arrows"):
        st.arrows = {}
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
    (a0, b0), (a1, b1) = [[np.array(x, float) for x in pair] for pair in (start, end)]
    d0, d1 = np.linalg.norm(a0 - b0), np.linalg.norm(a1 - b1)
    s = smooth((st.frames - f0) / (f1 - f0))
    d = d0 * (d1 / d0) ** s
    w = s if abs(d1 / d0 - 1) < 1e-3 else (d - d0) / (d1 - d0)
    way = (a0 - b0) / d0 * (1 - s)[:, None] + (a1 - b1) / d1 * s[:, None]
    way /= np.linalg.norm(way, axis=1)[:, None]
    aim = b0 + (b1 - b0) * w[:, None]
    st.camera(aim + way * d[:, None], aim, lens)


def pill(w, h, radius, half):
    """A flat plate with round ends or corners, facing the camera."""
    a = np.arange(9) * TAU / 32
    pts = [(cx + radius * np.cos(t + q), cy + radius * np.sin(t + q)) for cx, cy, q in (
        (w / 2 - radius, h / 2 - radius, 0), (radius - w / 2, h / 2 - radius, TAU / 4),
        (radius - w / 2, radius - h / 2, TAU / 2), (w / 2 - radius, radius - h / 2, 3 * TAU / 4)) for t in a]
    return shapes.prism(pts, half, axis="Z")


def label(st, name, text, place, part=None, point=(0, 0, 0), f0=None, f1=None, height=0.05, step=None,
          plate="#FFFFFF", ink="#26304A", accent="#E8483F"):
    """Words on a small round-ended plate, fixed on the screen, with a line that follows a point of a
    part. Set the camera first. One short line; step puts a number in a coloured disc before it.

    place: (across, up) of the middle of the plate, 0..1 of the frame, moved in from the edge if needed.
    point: in the part's own axes. height: font size as a share of the frame height."""
    w = DEPTH * 36 / st.lens
    h = w * st.size[1] / st.size[0]
    em, lines = height * h, text.split("\n")
    disc = 1.35 * em if step is not None else 0
    size = (max(map(len, lines)) * em * 0.53 + em * 1.1 + disc, em * (1.2 * len(lines) + 0.5))
    for p, colour in ((plate, "plate"), (ink, "ink"), (accent, "accent")):
        if "Label." + colour not in st.paints:
            st.paint("Label." + colour, p, flat=True, glow=0.35 if colour == "plate" else 0.0)
    if size[0] > 0.9 * w:
        raise ValueError(f"label {name!r} is wider than the picture: break the line or shorten it")
    # kept inside the safe area, 5% from each edge
    x, y = (np.clip((p - 0.5) * full, -0.449 * full + own / 2, 0.449 * full - own / 2) for p, full, own in zip(place, (w, h), size))
    on = np.ones(len(st.frames))
    if f0 is not None:
        on = np.minimum(on, smooth((st.frames - f0) / 8))
    if f1 is not None:
        on = np.minimum(on, smooth((f1 - st.frames) / 8))

    def put(suffix, mesh, paint, z, dx=0.0, dy=0.0, solid=1.0, **more):
        n = st.add(name + suffix, mesh, "Label." + paint, "Camera", ((x + dx) * z, (y + dy) * z, -DEPTH * z), role="label", **more)
        st.move(n, fade=1 - on * solid)
        return n
    curve = min(size[1] / 2, em * 0.85) * 0.999
    put("", pill(*size, curve, em * 0.01), "plate", 1.0)
    put(".soft", pill(size[0] + em * 0.12, size[1] + em * 0.12, curve + em * 0.06, em * 0.002), "ink", 1.03, 0, -em * 0.1, solid=0.16)
    put(".text", None, "ink", 0.985, disc / 2, text=text)
    st.nodes[name + ".text"].fit = (em, size[0] - em * 0.9 - disc)
    if step is not None:
        side = -size[0] / 2 + size[1] / 2 if len(lines) == 1 else -size[0] / 2 + em * 1.05
        put(".disc", shapes.lathe([(0, -em * 0.004), (em * 0.62, -em * 0.004), (em * 0.62, em * 0.004), (0, em * 0.004)], 32), "accent", 0.985, side)
        put(".step", None, "plate", 0.975, side, text=str(step))
        st.nodes[name + ".step"].fit = (em * 0.85, em)
    if part:
        tip = []
        for i in range(len(st.frames)):
            q = np.linalg.inv(st.world("Camera", i)) @ st.world(part, i) @ np.array([*point, 1.0])
            if q[2] >= -1e-6:
                raise ValueError(f"label {name!r}: its point on {part!r} is behind the camera at frame {st.frames[i]}")
            tip.append(q[:2] * DEPTH / -q[2])
        tip = np.array(tip)
        gap = tip - (x, y)
        run = np.linalg.norm(gap, axis=1)
        for suffix, paint, thick, z in ((".halo", "plate", 0.15, 1.02), (".line", "ink", 0.06, 1.01)):
            n = put(suffix, shapes.block((1, em * thick, em * 0.004), em * 0.001, 1), paint, z)
            st.move(n, x=(x + gap[:, 0] / 2) * z, y=(y + gap[:, 1] / 2) * z, rz=np.arctan2(gap[:, 1], gap[:, 0]), sx=np.maximum(run * z, 1e-5))
        for suffix, paint, r, z in ((".ring", "plate", 0.21, 1.0), (".dot", "accent", 0.13, 0.995)):
            n = put(suffix, shapes.lathe([(0, -em * 0.004), (em * r, -em * 0.004), (em * r, em * 0.004), (0, em * 0.004)], 24), paint, z)
            st.move(n, x=tip[:, 0] * z, y=tip[:, 1] * z)
        st.nodes[name].points_at = (part, tuple(point))
    return name


def spin(frames, fps, seconds, turns_from=0.0):
    """Steady turning, for an orbit, a gear or a globe. Positive is counter-clockwise seen from the axis tip."""
    return TAU * (turns_from + (frames - frames[0]) / fps / seconds)

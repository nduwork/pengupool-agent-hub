"""Six finished shots. Give each one its subject; placing, sizes, camera, labels and timing are computed.

    layers     what is inside              mechanism  how it works
    exploded   what it is made of          process    what happens next, or a cycle
    sizes      how big it is               presenter  someone explains a thing

Each is one shot of any length its steps or its voice give it. Worked copies to change lie in
explain-3d's templates/. Every call returns the finished Shot; `build` in scene.py returns that.
"""
import numpy as np

import characters as C
import explain as X
import motion as M
import places
import shapes as S
from shot import Shot

TURNED = np.radians(28)


def layered(st, name, parts, measure="radius", shape=None, half=(1, 1, 1), surface=None, tilt=0.0):
    """Nested bodies, cut open towards the camera. parts: [(part, colour)] from the outside in; their
    sizes come from the fact sheet. shape(share) -> the body at that share of the full size (a ball when
    left out); half: how far the full body reaches along x, y, z. surface(st, body, opening): adds details to the outside."""
    if len(parts) < 2:
        raise ValueError("layers: give at least two parts, from the outside in")
    size = [st.sheet.size(p, measure) for p, _ in parts]
    for (a, _), (b, _), x, y in zip(parts, parts[1:], size, size[1:]):
        if y >= x:
            raise ValueError(f"layers: {b!r} ({y:g}) is not smaller than {a!r} ({x:g}): list them from the outside in, with the {measure} from the middle, not the thickness")
        if (x - y) / size[0] < 0.02:
            raise ValueError(f"layers: {a!r} would be only {100 * (x - y) / size[0]:.1f}% of the whole and could not be seen. Give {b!r} a smaller \"drawn\" number, "
                             "with \"shown\": \"not to scale\" and a note; the picture then says so by itself")
    if size[-1] / size[0] < 0.05:
        raise ValueError(f"layers: {parts[-1][0]!r} is under 5% of the whole and would vanish: draw it larger, not to scale, or zoom in on it in another shot")
    half = np.array(half, float)
    ball = shape is None
    shape = shape or (lambda share: S.ellipsoid((0, 0, 0), half * share))
    opening = lambda p: np.maximum(S.quarter((0, 0, 0), (1, -1, 0), (-1, -1, 0))(p), S.behind((0, 0, 0), (0, 0, 1))(p))  # noqa: E731
    if name not in st.nodes:
        st.add(name)
    st.add(name + ".body", parent=name, turn=(0, tilt, 0))
    body = name + ".body"
    share = [x / size[0] for x in size]
    cell, lo, hi = float(half.max()) / 42, -half * 1.13, half * 1.11  # uneven, so that no cut runs exactly along the grid
    for k, (mesh, (part, colour)) in enumerate(zip(X.layers([(p, shape(s)) for (p, _), s in zip(parts[:-1], share)], opening, lo, hi, cell).values(), parts)):
        st.part(part, mesh, colour, body, rough=0.55, glow=0.05 * k, line=0)
    core = S.ball(*(half * share[-1])) if ball else S.skin(shape(share[-1]), lo, hi, cell)
    st.part(parts[-1][0], core, parts[-1][1], body, rough=0.5, glow=0.2, line=0)
    if surface:
        surface(st, body, opening)
    st.offers["order"] = {"kind": "order", "names": [p for p, _ in reversed(parts)], "size": "X"}
    return name


def layers(file, name, parts, steps, measure="radius", shape=None, half=(1, 1, 1), surface=None, tilt=0.0, stand=True, place="outdoors", mute=False):
    """What is inside: a body with a quarter cut away. Each step names one layer, which lights up."""
    st = Shot(file, steps, place, mute)
    layered(st, name, parts, measure, shape, half, surface, tilt)
    on = "space" if place == "space" else "floor"
    if on == "floor" and stand:
        _stand(st, name)
    st.put(name, on, tall=1.65)
    if on == "space":
        st.move(name, z=1.0)
    size = {p: st.sheet.size(p, measure) for p, _ in parts}
    small = [p for p in size if size[p] < 0.3 * max(size.values())]
    named = [(n, p) for n, (_, ps, _) in enumerate(st.steps, 1) for p in ps]
    n = next((n for n, p in named if p in small), 1)
    if n == 1 or len({p for _, p in named if p in small}) < 2 or any(p not in small for m, p in named if m >= n):
        return _done(st, name, 1.65)
    # several small parts at the end: move in on them, or their labels would point at one spot
    for m, p in named:
        if m < n and not any(w["part"] == p for w in st.wanted):
            st.label(p, step=m, until=n - 1)
    near = next(p for p in size if p in small)
    _done(st, name, 1.65, close=(n, [near]), fill=0.6)
    st.plan["in_frame"][-1]["frames"] = [st.first, st.step(n)[0]]
    st.plan["in_frame"].append({"object": near, "margin": 0.02, "tall": round(float(np.ptp(st.family_verts(near, 0)[:, 2])), 3), "frames": [st.step(n)[0], st.last]})
    return st


def _stand(st, name):
    """A pedestal under a thing with a small foot, made part of it; the thing sits a little way into its top."""
    lo, hi = st.box(name)
    k = hi[2] - lo[2]
    v = st.family_verts(name, 0)
    if np.ptp(v[v[:, 2] < lo[2] + 0.05 * k][:, 0]) > 0.5 * k:  # it has a broad foot and stands by itself
        return
    places.stand(st, name + ".stand", ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] - 0.12 * k), 0.16 * k, 0.29 * k)
    st.nodes[name + ".stand"].parent = name


def mechanism(file, name, build, steps, front=(), tall=1.7, turn=24, close=None, place="studio", mute=False):
    """How it works: the whole thing, then its front fades away and the parts move. build(st, name) adds
    the parts under `name` and moves them with st.during(step, a, b). front: parts that fade in step 1."""
    st = Shot(file, steps, place, mute)
    if len(steps) < 2:
        raise ValueError("mechanism: give at least two steps: the whole thing first, then how it moves")
    st.add(name)
    build(st, name)
    f0, f1 = st.step(1)
    if front:
        st._known(*front)
        X.appear(st, list(front), f1=f0 + 0.7 * (f1 - f0), ease=18)
    moving = [n for n in st.family(name) if any((n, c) in st.channels for c in ("x", "y", "z", "rx", "ry", "rz"))]
    if not moving:
        raise ValueError("mechanism: nothing moves. In build(), give a part a motion, such as st.move(\"Crank\", ry=6.28 * st.during(2))")
    st.put(name, tall=tall)
    st.plan["whole"] = [{"object": name, "apart": "its parts slide and turn with small gaps"}]
    st.move(name, rz=np.radians(turn) * (1 - st.during(1, 0.3, 1.0)))
    return _done(st, name, tall, close=close, dim=0)


def exploded(file, name, parts, steps, turn=25, open_step=2, close_step=None, place="studio", mute=False):
    """What it is made of: a stack that opens along its own axis and closes again. parts, from the bottom up:
    [(part, mesh, colour, sink)]; sink: how far it goes down into the part below, in the meshes' own units.
    colour: "#RRGGBB", or ("#RRGGBB", 0.25) for something clear."""
    st = Shot(file, steps, place, mute)
    if not 2 <= len(parts) <= 7:
        raise ValueError(f"exploded: 2 to 7 parts, not {len(parts)}. Join small ones with S.join")
    close_step = close_step or len(steps)
    if not 1 < open_step < close_step:
        raise ValueError("exploded: it needs at least three steps: together, apart, together again")
    st.add(name)
    top = 0.0
    for n, p in enumerate(parts, 1):
        if len(p) != 4:
            raise ValueError(f"exploded: part {n} must be (\"Name\", mesh, \"#colour\", sink), not {len(p)} things")
        part, mesh, colour, sink = p
        lo, hi = mesh.v[:, 2].min(), mesh.v[:, 2].max()
        sink = max(sink, 0.04 * (hi - lo)) if n > 1 else 0  # parts that only touch would flicker
        clear = {} if isinstance(colour, str) else {"shell": colour[1], "rough": 0.1}
        st.part(part, mesh, colour if isinstance(colour, str) else colour[0], name, (0, 0, top - sink - lo), **clear)
        top = top - sink + hi - lo
    st.move(name, rz=np.radians(turn))
    lo, hi = st.box(name)
    high, wide = hi[2] - lo[2], hi[0] - lo[0]
    gap = 0.12 * (high + wide)
    k = min(2.1 / (high + gap * (len(parts) - 1)), 2.6 / wide)  # sized by how far it opens
    st.put(name, tall=high * k)
    names = [p[0] for p in parts]
    (a0, a1), (b0, b1) = st.step(open_step), st.step(close_step)
    X.explode(st, names, (0, 0, 1), gap * k, a0, a0 + max(20, 0.6 * (a1 - a0)), back=(b0, b0 + max(20, 0.6 * (b1 - b0))))
    for n in range(open_step, close_step):  # named while they stand apart
        for p in st.steps[n - 1][1]:
            if p in names and not any(w["part"] == p for w in st.wanted):
                st.label(p, step=n, until=close_step - 1, not_before=int(a0 + max(20, 0.6 * (a1 - a0))) - 6)
    whole = st.plan["whole"].pop()
    st.plan["whole"].append({**whole, "frames": [st.first, a0]})
    st.offers["order"] = {"kind": "order", "names": names, "along": [0, 0, 1], "frame": int((a1 + b0) // 2)}
    st.offers["together"] = {"kind": "returns", "names": names}
    _done(st, name, None, dim=0.3, above=8.0 if high > 0.5 * wide else 20.0)  # look down on a flat thing
    size = st.plan["in_frame"].pop()
    open_, shut = int(a0 + max(20, 0.6 * (a1 - a0))) + 1, int(b0 + max(20, 0.6 * (b1 - b0))) + 1
    st.plan["in_frame"] += [{**size, "frames": [st.first, a0]}, {**size, "frames": [min(shut, st.last - 1), st.last]}, {**size, "frames": [open_, b0], "tall": round(float(np.ptp(st.family_verts(name, b0 - st.first)[:, 2])), 3)}]
    return st


def process(file, name, scenery, actions, steps, tall=1.9, cycle=True, arrows=(), free=(), place="studio", mute=False):
    """What happens next: one setting, one action per step. scenery(st, name) adds the parts under `name`;
    actions: one function per step, do(st, n), that moves or shows parts during step n.
    arrows: [(step, from part, to part)]. free: parts that hang in the air; every other part must touch the setting. cycle: the last step ends as the first began."""
    st = Shot(file, steps, place, mute)
    if len(actions) != len(steps):
        raise ValueError(f"process: {len(steps)} steps, but {len(actions)} actions: give one function per step")
    st.add(name)
    scenery(st, name)
    st._known(*free)
    st.put(name, tall=tall)
    for n, do in enumerate(actions, 1):
        if do:
            do(st, n)
    for n, a, b in arrows:
        st.arrow(a, b, n)
    if cycle:
        for part in st.family(name):
            for c in ("x", "y", "z", "rx", "ry", "rz", "sx", "fade"):
                v = st.channels.get((part, c))
                if v is not None and st.nodes[part].role != "sign" and abs(v[-1] - v[0]) > 1e-6 and not (c[0] == "r" and abs(np.sin((v[-1] - v[0]) / 2)) < 1e-6):
                    raise ValueError(f"process: a cycle must end as it began, but {part!r} does not come back ({c}: {v[0]:.3g} at the start, {v[-1]:.3g} at the end). Bring it back in the last step, or write CYCLE = False")
        back = [p for p in st.family(name) if st.nodes[p].role != "sign" and any((p, c) in st.channels for c in ("x", "y", "z", "rx", "ry", "rz")) and p != name]
        st.offers["returns"] = {"kind": "returns", "names": back or [name]}
    st.plan["whole"] = [{"object": name, "free": list(free)}]
    return _done(st, name, None, dim=0)


def sizes(file, things, steps, measure="height", place="outdoors", mute=False, smallest=0.03):
    """How big: things side by side, all by one factor. things: [(part, mesh, colour)], or (part, make) with
    make(st, part) for one of several parts. Drawn in any units: the fact sheet's numbers set the sizes."""
    st = Shot(file, steps, place, mute)
    if not 2 <= len(things) <= 5:
        raise ValueError(f"sizes: 2 to 5 things, not {len(things)}")
    axis = {"height": 2, "length": 0, "width": 0, "radius": 0, "diameter": 0}.get(measure)
    if axis is None:
        raise ValueError(f"sizes: measure is height, length, width, radius or diameter, not {measure!r}")
    true = {t[0]: st.sheet.size(t[0], measure) for t in things}
    big = max(true.values())
    for part, v in true.items():
        if v / big < smallest:
            raise ValueError(f"sizes: {part!r} is only {100 * v / big:.2g}% of the largest and could not be seen. Compare it with something nearer its size, in steps: a second shot from there to {max(true, key=true.get)!r}")
    order = sorted(things, key=lambda t: true[t[0]])
    for t in order:
        if len(t) == 3:
            st.part(t[0], t[1], t[2])
        else:
            t[1](st, t[0])
            st._known(t[0])
        if axis == 2:  # seen half from the front, so that the far legs, arms and wheels show too; a length must stay side-on
            st.move(t[0], rz=-TURNED)
    # one factor for all, so that the row fills the picture and stays under 1.9 m tall
    box = {p: (lambda b: b[1] - b[0])(st.box(p)) for p in true}
    unit = {p: v / box[p][axis] for p, v in true.items()}  # true units for one unit of its mesh
    row = sum(box[p][0] * unit[p] for p in true)
    k = min(1.9 / max(box[p][2] * unit[p] for p in true), 4.2 / row)
    gap = max(0.25, 0.5 * (4.6 - row * k) / len(true))
    x = -(row * k + gap * (len(true) - 1)) / 2
    for t in order:
        p = t[0]
        w = box[p][0] * unit[p] * k
        st.put(p, "space" if place == "space" else "floor", tall=box[p][2] * unit[p] * k, x=x + w / 2)
        x += w + gap
        if place == "space":
            st.move(p, z=0.95)
        r = st.sheet.sized(measure)[p]
        words = st.sheet.words(p)
        st.label(p, words, step=next((n for n, s in enumerate(st.steps, 1) if p in s[1]), 1), above=True)
    st.offers["order"] = {"kind": "order", "names": [t[0] for t in order], "size": "XYZ"[axis]}
    st.axes[measure] = "XYZ"[axis]
    st.plan["solids"] = [t[0] for t in order]
    st.subject(*[t[0] for t in order])
    for t in order:
        st.plan["in_frame"].append({"object": t[0], "margin": 0.02, "least": 0.0})
    st.point_out()
    return st.finish()


def presenter(file, name, make, steps, tall=1.65, who="Pip", dress=None, stand=True, points=True, place="outdoors", mute=False):
    """Someone explains a thing: a round character on the left talks and points at the thing on the right.
    make(st, name) builds the thing under `name`, for example with T.layered. dress(st, who): a hat or
    another mark on `<who>.body`. Only the mouth follows voice.json. points: one planned gesture, the wing raised
    towards the thing while its parts are named; it keeps time with the steps, never with the voice."""
    st = Shot(file, steps, place, mute)
    if place == "space":
        raise ValueError("presenter: the character needs a floor: place is outdoors, indoors, underwater or studio")
    st.add(name)
    make(st, name)
    if stand:
        _stand(st, name)
    st.put(name, tall=tall, x=0.75)
    left = st.box(name)[0][0]
    f = st.frames
    talk = [n for n, (_, parts, _) in enumerate(st.steps, 1) if parts]
    a, b = (st.step(talk[0])[0], st.step(talk[-1])[1]) if talk else st.step(1)
    ends = [(b - 12, 1), (b, 0)] if b < st.last else [(b, 1)]
    look = M.track(f, *([(a, 0), (a + 12, 1)] if a > 1 else [(1, 1)]), *ends)
    voice = np.zeros(len(f)) if st.quiet else np.array(st.voice["mouth"])
    C.blob(st, who, (left - 0.95, 0), 0.22, voice=voice, gaze=(0.1 + 0.6 * look, 0.05 * look))
    if dress:
        dress(st, who)
    C.wave(st, who, "L", 0.25 + 1.5 * look * bool(points))
    st.plan["support"].append({"object": who, "on": "feet"})
    st.plan["feet"].append({"feet": [who + ".foot.L", who + ".foot.R"], "gait": "stand"})
    st.plan["talking"] = [who + ".mouth#open"]
    st.plan["attached"] = [{"part": n, "carrier": who + ".body"} for n in st.family(who + ".body") if n != who + ".body" and ".arm." not in n and st.nodes[n].mesh is not None]
    st.plan["whole"].append({"object": who})
    st.plan["solids"] = [who, name]
    st.subject(who)
    st.plan["in_frame"].append({"object": who, "tall": round(float(np.ptp(st.family_verts(who, 0)[:, 2])), 2), "margin": 0.02})
    _done(st, name, tall, sides=("right",))  # a line may not run across the character
    if points:  # aim the whole wing at each named part in turn, only as the steps go
        keys, shoulder = [(1, 0.25)], st.path(who + ".arm.L")[0]
        for n in talk:
            w = next(w for w in st.wanted if w["part"] in st.steps[n - 1][1])
            f0, f1 = st.step(n)
            spot = (st.world(w["part"], (f0 + f1) // 2 - st.first) @ np.array([*w["point"], 1.0]))[:3] - shoulder
            angle = float(np.clip(np.arctan2(spot[0], -spot[2]), 0.9, 2.1))
            if n - 1 not in talk:
                keys.append((f0, 0.25))
            keys += [(f0 + 14, angle), (f1, angle)]
            if n + 1 not in talk and f1 < st.last:
                keys.append((f1 + 14, 0.25))
        C.wave(st, who, "L", M.track(f, *{k: v for k, v in keys}.items()))
    return st


def _done(st, name, tall, close=None, dim=0.45, **layout):
    st.subject(name)
    st.plan["in_frame"].append({"object": name, "margin": 0.02, "tall": round(tall or float(np.ptp(st.family_verts(name, 0)[:, 2])), 3)})
    st.point_out(dim=dim)
    if close:
        return st.finish(close=list(close[1]), step=close[0], **layout)
    return st.finish(**layout)

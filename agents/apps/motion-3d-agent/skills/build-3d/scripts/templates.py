"""Seven finished shots. Give each one its subject; placing, sizes, camera, labels and timing are computed.

    layers     what is inside              mechanism  how it works
    exploded   what it is made of          process    what happens next, or a cycle
    sizes      how big it is               presenter  someone explains a thing
    turning    what spins or goes round, in the light of the Sun

Each is one shot of any length its steps or its voice give it. Worked copies to change lie in
explain-3d's templates/. Every call returns the finished Shot; `build` in scene.py returns that.
"""
import math
import re

import numpy as np

import characters as C
import explain as X
import motion as M
import parts as P
import places
import shapes as S
from audit import project
from matter import LIFT
from shot import Shot
from stage import angles

LONG = 7.0  # seconds that one picture of a layer may stand; a longer line gets a second one
TURNED = np.radians(28)


def layered(st, name, parts, measure="radius", shape=None, half=(1, 1, 1), surface=None, tilt=0.0):
    """Nested bodies, cut open towards the camera. parts: [(part, colour)] from the outside in, or (part, colour on the cut, colour outside); their
    sizes come from the fact sheet. shape(share) -> the body at that share of the full size (a ball when
    left out); half: how far the full body reaches along x, y, z. surface(st, body, opening): adds details to the outside."""
    if len(parts) < 2:
        raise ValueError("layers: give at least two parts, from the outside in")
    skin = [*parts[0], None][2]
    parts = [p[:2] for p in parts]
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
    for p, c in [*parts, *([(parts[0][0], skin)] if skin else [])]:
        if not (c and isinstance(c, (str, tuple, list))):
            raise ValueError(f"material: {p!r}: write a colour such as \"#E8483F\" or a material such as \"rock\", not {c!r}")
    colours = [(c, None) if isinstance(c, str) else c for _, c in parts]
    for k, (mesh, (part, colour)) in enumerate(zip(X.layers([(p, shape(s)) for (p, _), s in zip(parts[:-1], share)], opening, lo, hi, cell).values(), parts)):
        if skin and not k:
            mesh, colour = S.recolour(mesh, lambda p: opening(p) - 0.15 * cell), [skin, colour]
        shows = share[k] - share[k + 1]
        under = share[k + 1] - (share[k + 2] if k + 2 < len(share) else 0)  # what lies under it must stay in sight
        relief = {"relief": min(1.0, 3 * shows, 3 * under)} if colours[k][0] in LIFT and shows > 0.1 else {}
        st.part(part, mesh, colour, body, rough=0.55, glow=0.05 * k, line=0, **relief)
        if relief:  # torn where it shows: none on the outside, at its edges and under the next layer, or it would come through its neighbours
            st.nodes[part].torn = np.clip(np.minimum(-shape(share[k])(mesh.v), shape(share[k + 1])(mesh.v)) / 0.07, 0, 1)
        if colours[k][0] == "molten":  # it lights the walls round it
            st.lamps.append((body, (0, -0.45 * share[k], 0.4 * share[k]), 4.0 * share[k] ** 2, "#FF8A3C"))
    core = S.ball(*(half * share[-1])) if ball else S.skin(shape(share[-1]), lo, hi, cell)
    st.part(parts[-1][0], core, parts[-1][1], body, rough=0.5, glow=0.2, line=0)
    out, far = np.array([half[:2].mean() * 0.5 ** 0.5, -half[:2].mean() * 0.5 ** 0.5, half[2]]), np.linspace(0, 1.6, 801)

    def reach(k, way):
        """How far layer k goes from the middle along this way, or None: it lies elsewhere."""
        on = np.flatnonzero(shape(share[k])(far[:, None] * way) < 0)
        return far[on[-1]] if len(on) else None

    def band(k, up, side=1):
        """The middle of what shows of layer k on one of the two upright cut faces, this high up, and half its width; or None."""
        way = out * (side * np.cos(up), np.cos(up), np.sin(up))
        rim, inner = reach(k, way), reach(k + 1, way) or 0.0
        return None if rim is None or rim <= inner else ((rim + inner) / 2 * way, (rim - inner) / 2 * np.linalg.norm(way))
    st.band = band
    for k, up in enumerate(np.radians(np.linspace(58, 22, len(parts) - 1))):  # the dot of each cut layer: in the middle of its band on the right wall, the outermost highest, so that no two lines cross
        if band(k, up):
            st.dot(parts[k][0], band(k, up)[0], sure=False)
    front = np.array([0.35, -1.0, 0.1]) * half  # the innermost one is whole: on its front, below the others
    if reach(-1, front):
        at = reach(-1, front) * front
        tall = core.v[:, 2].max()
        if tall > 2.5 * np.abs(core.v[:, :2]).max():  # a pin: half way up what shows of it, not at its foot
            q = core.v[np.abs(core.v[:, 2] - tall / 2) < 0.2 * tall]
            at = q[(q @ (0.35, -1.0, 0.0)).argmax()] if len(q) else at
        st.dot(parts[-1][0], at, sure=False)
    if surface:
        surface(st, body, opening)
    st.offers["order"] = {"kind": "order", "names": [p for p, _ in reversed(parts)], "size": "X"}
    return name


def _shot(file, steps, place, mute, colours):
    """A Shot in the look `real` if one of these colours is or holds a ready material or a picture; a plain colour begins with "#"."""
    real = any(isinstance(x, str) and not x.startswith("#") for c in colours for x in (c if isinstance(c, (tuple, list)) else [c]))
    st = Shot(file, steps, place, mute)
    if real:
        st.real()
    return st


def layers(file, name, parts, steps, measure="radius", shape=None, half=(1, 1, 1), surface=None, tilt=0.0, stand=True, place="outdoors", views=None, mute=False):
    """What is inside: a body with a quarter cut away. Each step names one layer, which lights up. views: see _layer_views; None makes the list."""
    st = _shot(file, steps, place, mute, [c for p in parts for c in p[1:]])
    layered(st, name, parts, measure, shape, half, surface, tilt)
    on = "space" if place == "space" else "floor"
    if on == "floor" and stand:
        _stand(st, name)
    st.put(name, on, tall=1.65)
    if on == "space":
        st.move(name, z=1.0)
    return _done(st, name, 1.65, close=_layer_views(st, name, {p[0]: st.sheet.size(p[0], measure) for p in parts}, views))


def _reading(st, words):
    """Frames that a label needs, as the check counts them."""
    return math.ceil(st.fps * max(1.0, 0.5 + 0.3 * len(words.split()))) + 1


def _layer_views(st, name, size, views):
    """Cuts between pictures of one cut-open body: [(step, "wide"), (step, "close", part), (step, "inside", part)], each until the next.
    close: the place on a cut face where this layer shows. inside: from above, into the opening, as far as this layer reaches.
    None: a wide view first and wherever a step names no layer, else the layer it names. Labels belong to one view; a wide one names again all that was named."""
    layer, last = list(size), len(st.steps)
    st.reveal = "give that step its own row in VIEWS; if it has one, let that row name this layer, or write \"wide\""
    own = views is not None
    if views is None:
        views = []
        for n, (_, named, _) in enumerate(st.steps, 1):
            on = [p for p in layer if p in named]  # from the outside in
            v = ("wide",) if not on or len(on) > 1 and size[on[0]] > 0.6 * size[layer[0]] else ("inside" if len(on) > 1 or on[0] == layer[-1] else "close", on[0])
            if views and views[-1][1:] == v and v != ("wide",):  # two lines about one layer: another picture of it
                v = ("close" if v[0] == "inside" else "inside", v[1])
            if n == 1 and all(set(named) & set(layer) for _, named, _ in st.steps):
                v = ("wide",)
            if not views or views[-1][1:] != v:
                views.append((n, *v))
    views = views if isinstance(views, list) else [views]
    before = 0
    for v in views:
        if not (isinstance(v, tuple) and len(v) in (2, 3) and isinstance(v[0], int) and (v[1:] == ("wide",) or len(v) == 3 and v[1] in ("close", "inside") and v[2] in layer)):
            raise ValueError(f"VIEWS: write a list such as [(1, \"wide\"), (2, \"close\", \"{layer[0]}\"), (3, \"inside\", \"{layer[-1]}\")] with the names of PARTS, or None; not {v!r}")
        if not before < v[0] <= last or not before and v[0] != 1:
            raise ValueError(f"VIEWS: each step once, in rising order, from 1 up to {last} at most: step {v[0]} does not fit")
        before = v[0]
    for a, b in zip(views, views[1:]):
        if a[1:] == b[1:]:
            raise ValueError(f"VIEWS: the rows of step {a[0]} and step {b[0]} show the same picture, and a cut between them looks like a slip: leave the second out")
    if not any(v[1] == "wide" for v in views):
        raise ValueError("VIEWS: show the whole thing at least once: (1, \"wide\")")
    if st.look == "real" and not own:  # a long line about one layer: in its pause, the other picture of it; the innermost one is seen whole already
        for n, (_, named, _) in enumerate(st.steps, 1):
            on, now, after = [p for p in layer if p in named], [v for v in views if v[0] <= n][-1], [v[1:] for v in views if v[0] == n + 1]
            other = ("close" if now[1] == "inside" else "inside", now[-1])
            f0, f1 = st.step(n)
            if on == [now[-1]] != layer[-1:] and (f1 - f0 + 1) / st.fps > LONG and other not in after and st.pause(n):
                st.halves[n + 0.5] = st.pause(n)
                views = sorted([*views, (n + 0.5, *other)])
    m, free, out, seen, side = st.world(name + ".body", 0), st.place_name == "space", [], [], 1
    big = np.linalg.norm(m[:3, 0]) * np.abs(st.nodes[layer[0]].mesh.v).max()
    for v, end in zip(views, [v[0] for v in views[1:]] + [last + 1]):
        n, kind, part = (*v, name)[:3]
        look, spot = {"points": None}, None
        if kind != "wide":
            q = st.nodes[part].mesh.v
            k = 0.03 * np.abs(st.nodes[layer[0]].mesh.v).max()
            spot = st.band(layer.index(part), 0.6, side) if part != layer[-1] and kind == "close" else None
            if spot:
                mid, w = spot[0], max(1.6 * spot[1] * np.linalg.norm(m[:3, 0]), 0.2 * big)
                look.update(above=12, side=25 * side * free)
                right = np.array([math.cos(math.radians(look["side"])), -math.sin(math.radians(look["side"])), 0])
                look["points"] = m[:3, :3] @ mid + m[:3, 3] + w * np.array([(0, 0, 1), (0, 0, -1), right, -right])
                turn, side = side, -side
                shade = 0.6 if st.look == "real" and turn < 0 else 0.0  # the strong light comes from the left: the left wall is lit near its rim only
            else:
                inner = part == layer[-1]
                on = q if inner else q[(q[:, 2] > -k) & (q[:, 1] < k - np.abs(q[:, 0]))]
                on = on if len(on) else q  # it lies beside the opening
                look.update(points=on @ m[:3, :3].T + m[:3, 3], above=38 if kind == "inside" else 12)
                if inner:  # some of what lies round it
                    c = look["points"].mean(axis=0)
                    look["points"] = c + max(1.35, 0.11 * big / np.abs(look["points"] - c).max()) * (look["points"] - c)  # not so near that a tiny core comes before its words, which hang at DEPTH
        st.cuts[n] = look
        out.append((n, [part]))
        for s in range(int(n), math.ceil(end)):
            for p in st.steps[s - 1][1]:
                if not any(w["part"] == p and w["f1"] >= st.step(n)[0] for w in st.wanted):
                    st.label(p, step=s, until=math.ceil(end) - 1, not_before=max(st.step(s)[0], st.step(n)[0]) + 4)
                    if end in st.halves:  # it leaves with its picture; its word may be spoken so late that nobody could read it before the cut: then it comes with the next one
                        st.wanted[-1]["f1"] = st.halves[end] - 1
                        if st.halves[end] - st.wanted[-1]["f0"] < _reading(st, st.wanted[-1]["words"]):
                            del st.wanted[-1]
                            continue
                    if spot and p == part:
                        st.wanted[-1].update(side="right" if turn > 0 else "left",  # away from the middle, so that its line crosses no other layer
                                             others=[(True, mid * (1 + shade * spot[1] / np.linalg.norm(mid)) + (0.004 * layer.index(part) + 0.002) * np.array([-turn, -1, 0]) / math.sqrt(2))])  # its dot lies on the cut, not on the outside
                    elif kind != "wide" and p == part == layer[-1]:  # it is whole: its dot lies where it faces the camera
                        e = math.radians(look["above"])
                        top = q[:, 2].max() / 2  # half way up what the opening shows of it: a pin is pointed at in its middle, not at its tip
                        mid = q[np.abs(q[:, 2] - top) < 0.35 * abs(top)] if top > 0 else q
                        mid = mid if len(mid) else q
                        st.wanted[-1]["others"] = [(True, mid[(mid @ m[:3, :3].T @ (0.15, -math.cos(e), math.sin(e))).argmax()])]
                seen += [p] if p not in seen else []
        if kind == "wide" and n > 1:
            back = [p for p in seen if not any(w["part"] == p and w["step"] >= n for w in st.wanted)]
            for k, p in enumerate(back):
                st.label(p, step=n, until=end - 1, not_before=st.step(n)[0] + 6 + 8 * k)
            a, b, back = st.step(n)[0], st.step(end - 1)[1], st.wanted[len(st.wanted) - len(back):]
            read = [_reading(st, w["words"]) for w in back]
            if any(w["f0"] + r > b for w, r in zip(back, read)):  # a short step: closer together, or all at once
                room = b - max(read) - a
                if room < 2:
                    raise ValueError(f"{f'step {n} shows' if n == end - 1 else f'steps {n} to {end - 1} show'} the whole again with {len(back)} labels for {(b - a + 1) / st.fps:.1f} s: give them {(max(read) + 3) / st.fps + 0.05:.1f} s or more, or no wide view there")
                for w, f0 in zip(back, np.linspace(a + min(6, room), a + room, len(back)).astype(int)):
                    w["f0"] = int(f0)
    return out


def _stand(st, name):
    """A pedestal under a thing with a small foot, made part of it; the thing sits a little way into its top."""
    lo, hi = st.box(name)
    k = hi[2] - lo[2]
    v = st.family_verts(name, 0)
    if np.ptp(v[v[:, 2] < lo[2] + 0.05 * k][:, 0]) > 0.5 * k:  # it has a broad foot and stands by itself
        return
    places.stand(st, name + ".stand", ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] - 0.12 * k), 0.16 * k, 0.29 * k, st.paint("Stand", "#23262D", rough=0.35) if st.look == "real" else None)
    st.nodes[name + ".stand"].parent = name


def mechanism(file, name, build, steps, front=(), tall=1.7, turn=24, close=None, joints=(), place="studio", mute=False):
    """How it works: the whole thing, then its front fades away and the parts move. build(st, name) adds
    the parts under `name` and moves them with st.during(step, a, b). front: parts that fade in step 1.
    joints: points where two parts stay together, see Shot.join. turn: degrees it is turned at the start; it turns to face us in step 1,
    or to the second angle of (24, -50) and stays there."""
    st = Shot(file, steps, place, mute)
    st.lively = st.each = True
    st.reveal = "turn the whole thing: TURN = (24, -50) ends at -50 degrees and stays there"
    if len(steps) < 2:
        raise ValueError("mechanism: give at least two steps: the whole thing first, then how it moves")
    st.make(name, build)
    f0, f1 = st.step(1)
    if front:
        st._known(*front)
        X.appear(st, list(front), f1=f0 + 0.7 * (f1 - f0), ease=18)
    moving = [n for n in st.family(name) if any((n, c) in st.channels for c in ("x", "y", "z", "rx", "ry", "rz"))]
    if not moving:
        raise ValueError("mechanism: nothing moves. In build(), give a part a motion, such as st.move(\"Crank\", ry=6.28 * st.during(2))")
    st.join(joints, round(0.01 * tall, 4))
    held = {p for j in joints for p in (j[0], j[2])} | st.driven
    for n in moving:  # parts that move and are in no joint: the last stills sheet asks about them
        seen = next((k for k in st.family(n) if st.nodes[k].mesh is not None), None)
        if seen and not held & set(st.family(n)) and not any(n in st.family(k) for k in st.driven):
            st.loose.append(re.sub(r"\.\d+$", "", seen))
    st.loose = list(dict.fromkeys(st.loose))
    st.put(name, tall=tall)
    st.plan["whole"] = [{"object": name, "apart": "its parts slide and turn with small gaps"}]
    was, then = turn if isinstance(turn, (tuple, list)) else (turn, 0)
    st.move(name, rz=np.radians(was + (then - was) * st.during(1, 0.3, 1.0)))
    return _done(st, name, tall, close=close, dim=0, stay=False)


def exploded(file, name, parts, steps, turn=25, open_step=2, close_step=None, place="studio", mute=False):
    """What it is made of: a stack that opens along its own axis and closes again. parts, from the bottom up:
    [(part, mesh, colour, sink)]; sink: how far it goes down into the part below, in the meshes' own units.
    colour: "#RRGGBB", ("#RRGGBB", 0.25) for something clear, or a ready material as in layers."""
    st = _shot(file, steps, place, mute, [p[2] for p in parts if len(p) == 4])
    st.reveal = "turn the whole thing further with TURN, such as TURN = 50"
    if not 2 <= len(parts) <= 7:
        raise ValueError(f"exploded: 2 to 7 parts, not {len(parts)}. Join small ones with S.join")
    close_step = close_step or len(steps)
    if not 1 < open_step < close_step:
        raise ValueError("exploded: it needs at least three steps: together, apart, together again")
    st.add(name)
    if st.look == "real" and all(len(p) == 4 for p in parts):  # the grain of a material counts in the units of the mesh: make them as large as a body of layers
        big = max(np.abs(p[1].v[:, :2]).max() for p in parts)
        parts = [(p, S.mesh(m.v / big, m.f, m.m), c, sink / big) for p, m, c, sink in parts]
    top = 0.0
    for n, p in enumerate(parts, 1):
        if len(p) != 4:
            raise ValueError(f"exploded: part {n} must be (\"Name\", mesh, \"#colour\", sink), not {len(p)} things")
        part, mesh, colour, sink = p
        lo, hi = mesh.v[:, 2].min(), mesh.v[:, 2].max()
        sink = max(sink, 0.04 * (hi - lo)) if n > 1 else 0  # parts that only touch would flicker
        if isinstance(colour, str) and colour.lower().endswith((".png", ".jpg")):
            raise ValueError(f"material: {part!r}: exploded takes no picture, only the outside of layers does; write a colour such as \"#E8483F\" or a material")
        see = isinstance(colour, (tuple, list)) and len(colour) == 2 and not isinstance(colour[1], str) and str(colour[0]).startswith("#")
        clear = {"shell": colour[1], "rough": 0.1} if see else {}
        st.part(part, mesh, colour[0] if see else colour, name, (0, 0, top - sink - lo), **clear)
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
    st.lively = st.each = True
    if len(actions) != len(steps):
        raise ValueError(f"process: {len(steps)} steps, but {len(actions)} actions: give one function per step")
    st.make(name, scenery)
    lost = [n for n in free if n not in st.nodes]
    if lost:
        raise ValueError(f"FREE names {', '.join(map(repr, lost))}, which this scene does not have. Name only parts of SCENERY that hang in the air, or write FREE = []")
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
            node = st.nodes[part]
            if any(abs(turn["share"][-1] - turn["share"][0]) > 1e-6 for turn in node.turns) or node.keys and np.abs(st.local(part, len(st.frames) - 1) - st.local(part, 0)).max() > 1e-6:
                raise ValueError(f"process: a cycle must end as it began, but {part!r} keeps its new shape or look. Bring it back in the last step, or write CYCLE = False")
        back = [p for p in st.family(name) if st.nodes[p].role != "sign" and any((p, c) in st.channels for c in ("x", "y", "z", "rx", "ry", "rz")) and p != name]
        st.offers["returns"] = {"kind": "returns", "names": back or [name]}
    st.plan["whole"] = [{"object": name, "free": list(free)}]
    return _done(st, name, None, dim=0)


def sizes(file, things, steps, measure="height", place="outdoors", mute=False, smallest=0.03):
    """How big: things side by side, all by one factor. things: [(part, mesh, colour)], or (part, make) with
    make(st, part) for one of several parts. Drawn in any units: the fact sheet's numbers set the sizes."""
    st = Shot(file, steps, place, mute)
    st.each = True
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
            st.make(t[0], t[1])
        if axis == 2:  # seen half from the front, so that the far legs, arms and wheels show too; a length must stay side-on
            st.move(t[0], rz=-TURNED)
    # one factor for all, so that the row fills the picture and stays under 1.9 m tall
    box = {p: (lambda b: b[1] - b[0])(st.box(p)) for p in true}
    unit = {p: v / box[p][axis] for p, v in true.items()}  # true units for one unit of its mesh
    row = sum(box[p][0] * unit[p] for p in true)
    k = min(1.9 / max(box[p][2] * unit[p] for p in true), 4.2 / row)
    gap = max(0.25, 0.5 * (4.6 - row * k) / len(true))
    x = -(row * k + gap * (len(true) - 1)) / 2
    comes = {p: next((n for n, s in enumerate(st.steps, 1) if p in s[1]), 1) for p in true}  # each thing comes with its own line
    if 1 not in comes.values():
        comes = {p: 1 if n == min(comes.values()) else n for p, n in comes.items()}
    for t in order:
        p = t[0]
        w = box[p][0] * unit[p] * k
        st.put(p, "space" if place == "space" else "floor", tall=box[p][2] * unit[p] * k, x=x + w / 2)
        x += w + gap
        if place == "space":
            st.move(p, z=0.95)
        _grow(st, p, comes[p], [q[0] for q in things if comes[q[0]] == comes[p]].index(p), sum(n == comes[p] for n in comes.values()), 0.5 if place == "space" else 0.0)
        st.label(p, step=comes[p], above=True, aside=t is order[-1])
    st.offers["order"] = {"kind": "order", "names": [t[0] for t in order], "size": "XYZ"[axis]}
    st.axes[measure] = "XYZ"[axis]
    st.plan["solids"] = [t[0] for t in order]
    st.subject(*[t[0] for t in order])
    st.point_out()
    here = {n: [t[0] for t in order if comes[t[0]] <= n] for n in sorted(set(comes.values()))}  # the camera holds what stands there so far
    st.finish(views=[(n, here[n]) for n in list(here)[1:]], start=here[1])
    for t in order:
        p, f = t[0], st.stands[t[0]]
        st.plan["in_frame"].append({"object": p, "margin": 0.02, "least": 0.0, "frames": [f if comes[p] == 1 else st.there(comes[p]), st.last]})
        i = st.step(comes[p])[1] - st.first
        q = project(st, st.family_verts(p, i), i)[0]
        high = max(np.ptp(q, axis=0) * st.size)
        need = st.size[1] / 15
        if high < need:
            first = "Name it in STEPS before the larger things: it then comes first, with the camera close to it. Or compare" if len(here[comes[p]]) > 1 else "Compare"
            raise ValueError(f"sizes: {p!r} would be only {high:.0f} pixels large in the picture, and nobody could tell what it is; it takes {need:.0f}. "
                             f"{first} it with things of at most {big * high / need:.2g} {st.sheet.sized(measure)[p]['unit']}, not {big:g}")
    return st


def _grow(st, name, step, turn, of, middle):
    """A thing comes up out of the ground in its step, or out of its own middle (0.5). turn: which one it is of those that come in this step."""
    f0, there = st.step(step)[0], st.there(step)
    a = f0 + 0.5 * (there - f0) * turn / of
    b = a + 0.5 * (there - f0)
    on, (lo, hi) = st.frames >= a, st.box(name, 0)
    seed = float(np.clip(0.045 / (hi[2] - lo[2]), 0.02, 0.5))  # so small to begin with, but never too small to be checked
    size = np.where(on, seed + (1 - seed) * M.smooth((st.frames - a) / (b - a)), 1.0)  # full size while it is hidden: every check sees the whole thing
    foot = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + middle * (hi[2] - lo[2])])
    st.move(name, **dict(zip("xyz", (foot + size[:, None] * (st.path(name) - foot)).T)), **{c: size * st.value(name, c, slice(None)) for c in ("sx", "sy", "sz")})
    if f0 > st.first or turn:
        for n in st.family(name):
            st.move(n, fade=np.maximum(st.channels.get((n, "fade"), 0), ~on))
    st.stands[name] = int(np.ceil(b)) + 1


def presenter(file, name, make, steps, tall=1.65, who="Pip", dress=None, stand=True, points=True, place="outdoors", mute=False):
    """Someone explains a thing: a round character on the left talks and points at the thing on the right.
    make(st, name) builds the thing under `name`, for example with T.layered. dress(st, who): a hat or
    another mark on `<who>.body`. Only the mouth follows voice.json. points: one planned gesture, the wing raised
    towards the thing while its parts are named; it keeps time with the steps, never with the voice."""
    st = Shot(file, steps, place, mute)
    if place == "space":
        raise ValueError("presenter: the character needs a floor: place is outdoors, indoors, underwater or studio")
    st.make(name, make)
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
            spot = st._tip(w["part"], w["spot_at"], (f0 + f1) // 2 - st.first) - shoulder
            angle = float(np.clip(np.arctan2(spot[0], -spot[2]), 0.9, 2.1))
            if n - 1 not in talk:
                keys.append((f0, 0.25))
            keys += [(f0 + 14, angle), (f1, angle)]
            if n + 1 not in talk and f1 < st.last:
                keys.append((f1 + 14, 0.25))
        C.wave(st, who, "L", M.track(f, *{k: v for k, v in keys}.items()))
    return st


AT = {"sunrise": 270, "morning": 315, "noon": 0, "afternoon": 45, "sunset": 90, "midnight": 180, "night": 225, "new": 0, "first quarter": 90, "full": 180,
      "last quarter": 270, "summer": 0, "autumn": 90, "winter": 180, "spring": 270}
BY_DAY, EARLY, LATE = ("morning", "noon", "afternoon"), ("sunrise", "morning"), ("afternoon", "sunset")
LOOKS = ("sun", "earth", "moon")
SAID = {"moon": {k: rf"\b{k} moon\b|\bmoon is (?:now )?{k}\b" for k in ("new", "full")} | {"first quarter": r"\bfirst quarter\b", "last quarter": r"\b(?:last|third) quarter\b"},
        "place": {k: rf"\b{k}\b" for k in ("sunrise", "morning", "noon", "afternoon", "sunset", "midnight", "night")},
        "season": {k: rf"\b{k}\b" for k in ("spring", "summer", "autumn", "winter")}}


def _other_event(text, kind, what):
    """The event that these words name when it is not `what`, or None. `new` or `full` alone name nothing; nor does `day and night`."""
    text = re.sub(r"\bday and night\b|\bnight and day\b", " ", " ".join(text.lower().replace("*", "").split()))
    named = [k for k, words in SAID[kind].items() if re.search(words, text)]
    fine = {what, {"midnight": "night", "sunrise": "morning"}.get(what)}
    return named[0] if named and not fine & set(named) else None


def turning(file, bodies, steps, events, places=(), lean=None, halves=None, seen=None, eclipse=False, name="Model", mute=False):
    """Things that spin or go round each other, lit by the Sun: day and night, moon phases, orbits, seasons, an eclipse of the Moon.

    bodies: [(part, look, radius, goes round or None, how far from it)], any units; look: "sun", "earth", "moon" or "#colour".
    events: {step: (who, what)}: what that step must show. It gets there early in the step and stays, but for a slow creep, until the step ends.
      A place on a globe: sunrise, morning, noon, midnight, night; or, with the Sun on the left, noon, afternoon, sunset, midnight, night. A thing that goes round something beside the Sun: new, first quarter,
      full, last quarter. The Earth on its way round the Sun, with a lean: spring, summer, autumn, winter (in the north).
      Anything: "turn", once round during the step, or the degrees from the Sun's side.
    places: [(part, body, latitude, longitude, "house" or "pin")]. lean: {body: degrees}. halves: (body, "Day", "Night").
    seen: (moon, planet): a second picture of the moon, as people on the planet see it. eclipse: things throw shadows on each other; the spot of a solar eclipse falls on the edge of the globe, out of sight."""
    st, lean = Shot(file, steps, "space", mute), dict(lean or {})
    st.lively = True
    rows = {b[0]: (*b, None, 0)[:5] if len(b) == 3 else tuple(b) for b in bodies}
    suns = [b for b, r in rows.items() if r[1] == "sun"]
    if len(suns) != 1 or not 2 <= len(rows) <= 6:
        raise ValueError(f"turning: give 2 to 6 bodies, one of them with the look \"sun\"; here are {len(rows)}, and {len(suns)} suns")
    sun = suns[0]
    for b, look, radius, hub, far in rows.values():
        if look not in LOOKS and not str(look).startswith("#"):
            raise ValueError(f"turning: the look of {b!r} is one of {', '.join(LOOKS)} or a colour such as \"#D2603A\", not {look!r}")
        if hub is not None and (hub not in rows or hub == b):
            raise ValueError(f"turning: {b!r} goes round {hub!r}, which is not one of the bodies")
        if hub is not None and far < 1.15 * (radius + rows[hub][2]):
            raise ValueError(f"turning: {b!r} would hit {hub!r}: make its distance more than {1.15 * (radius + rows[hub][2]):.3g}")
    spots = {p[0]: p for p in places}
    for p in places:
        if p[1] not in rows or rows[p[1]][1] == "sun":
            raise ValueError(f"turning: the place {p[0]!r} lies on {p[1]!r}, which is not a planet or moon of BODIES")
    central = any(r[3] == sun for r in rows.values())
    if seen and eclipse:
        raise ValueError("turning: SEEN together with ECLIPSE would show a bright Moon in the second picture: set SEEN = None")
    still = [b for b, r in rows.items() if r[3] is None and b != sun]
    if len(still) > (0 if central else 1):
        raise ValueError(f"turning: {still[-1]!r} neither goes round another body nor stands in the middle: say what it goes round")

    def reach(b):  # how far b and all that goes round it extend from the middle of b
        return max([rows[b][2], *(r[4] + reach(k) for k, r in rows.items() if r[3] == b)])
    middle = sun if central else still[0]
    inset = 1.6 * rows[seen[0]][2] if seen else 0
    alone = reach(middle) == rows[middle][2]  # nothing goes round it
    gap = 1.1 * rows[middle][2] + 0.9 * rows[sun][2] if alone else 0.25 * rows[middle][2] + 1.5 * rows[sun][2]
    aside = 1.15 * reach(middle) + 1.1 * inset  # where the second picture stands, with room for words between
    span = 2 * reach(middle) + (0 if central else gap + 2 * rows[sun][2]) + (aside + inset - reach(middle) if seen else 0)
    k = 4.6 / span
    size = {b: r[2] * k for b, r in rows.items()}
    asked = {n: what for n, (who, what) in events.items() if who in spots}
    left = any(w in LATE for w in asked.values())  # we see the side of the globe that turns into the light, or, with the Sun on the left, out of it
    if left and any(w in EARLY for w in asked.values()):
        raise ValueError("turning: EVENTS: morning and afternoon are on different sides of the globe. Use sunrise or morning and night; or afternoon or sunset and night; or two shots")
    hand = -1.0 if left else 1.0
    side = 0.0 if central else hand * (reach(middle) + gap + rows[sun][2]) * k

    # --- when each thing is where ---
    leans = {b: (0.0 if central else 90.0) for b in lean}  # the north pole leans to the right; or, with the Sun at the side, away from the viewer
    knots, st_events = {}, {}
    for n in sorted(events):
        who, what = events[n]
        f0, f1 = st.step(n)
        body = spots[who][1] if who in spots else who
        if body not in rows or body == sun or (who not in spots and rows[body][3] is None and what != "turn"):
            raise ValueError(f"turning: EVENTS, step {n}: {who!r} is neither a place nor something that goes round")
        path = knots.setdefault((body, who in spots or rows[body][3] is None), [])
        if what == "turn":
            if not path or path[-1][0] < f0 - 1:
                path.append((f0, path[-1][1] + 4 if path else 0.0))
            path.append((f1, path[-1][1] + 360))
            continue
        if isinstance(what, str) and what not in AT:
            raise ValueError(f"turning: EVENTS, step {n}: there is no event {what!r}. Use one of: {', '.join(AT)}, turn, or degrees")
        degrees = 135.0 if what == "night" and left else AT[what] if isinstance(what, str) else float(what)
        if who in spots:
            goal = degrees + (180 if left else 0) - spots[who][3] + 90  # longitude 0 looks to -Y at rest
        elif rows[body][3] == sun and isinstance(what, str):
            if body not in lean:
                raise ValueError(f"turning: EVENTS, step {n}: a season needs a lean: LEAN = {{{body!r}: 23.4}}")
            goal = leans[body] + 180 + degrees
        else:
            goal = degrees + (180 if left else 0)
        if central and who in spots:
            raise ValueError(f"turning: EVENTS, step {n}: day and night of a place need the Sun at the side: leave the way round the Sun out of this shot")
        near = {"noon": -6, "midnight": 6}.get(what, 0) * (-1 if left else 1) if who in spots else 0  # these two lie on the edge: a little to our side
        last = path[-1][1] + 14 if path else -360
        goal += 360 * np.ceil((last - goal) / 360)
        path += [(f0 + (0.42 if path and goal - last > 180 else 0.35) * (f1 - f0), goal + near - 3), (f1, goal + near + 3)]
        if who in spots:
            tip = np.radians(lean.get(body, 0))
            st_events[n] = {"kind": "reaches", "object": who, "around": body, "from": sun, "equals": degrees, "about": [0, round(float(np.sin(tip)), 5), round(float(np.cos(tip)), 5)]}
        elif rows[body][3] == sun and isinstance(what, str) and rows[body][1] == "earth":
            st_events[n] = {"kind": "reaches", "object": body + ".turn.north", "around": body, "from": sun, "equals": (360 - degrees) % 360}
        elif rows[body][3] != sun:
            st_events[n] = {"kind": "reaches", "object": body, "around": rows[body][3], "from": sun, "equals": degrees % 360}
        spoken = st.voice["lines"][n - 1][2] if st.voice else ""
        other = _other_event(f"{st.steps[n - 1][0]} . {spoken}", "place" if who in spots else "season" if rows[body][3] == sun else "moon", what) if isinstance(what, str) else None
        if other:
            st.odd.append({"object": f"Step{n}", "says": other, "event": what, "frames": [f0, f1], "from": f"scene.py, EVENTS, step {n}"})
    if not knots:
        raise ValueError("turning: EVENTS is empty: name what a step must show, such as {2: (\"Home\", \"sunrise\")}")
    angle = {key: np.radians(_through(st.frames, path, 40 if central else 150)) for key, path in knots.items()}

    # --- the bodies ---
    st.add(name)
    done, turned = {}, {}

    def place(b):
        _, look, _, hub, far = rows[b]
        if b in done:
            return done[b]
        at = np.zeros((len(st.frames), 3))
        if b == sun and not central:
            at[:, 0] = side
        elif hub is not None:
            a = angle.get((b, False), np.zeros(len(st.frames)) + (0.8 if hub != sun else 2.2 * list(rows).index(b)))
            if hub != sun:  # a moon: counted from where the Sun stands, seen from its planet
                to_sun = (0 if central else side) - place(hub)[:, 0], -place(hub)[:, 1]
                a = a + (np.unwrap(np.arctan2(to_sun[1], to_sun[0])) if central else 0)
            turned[b] = a
            at = place(hub) + far * k * np.stack([np.cos(a), np.sin(a), 0 * a], axis=1)
            st.add(f"{b}.way", S.tube([(far * k * np.cos(t), far * k * np.sin(t), 0) for t in np.linspace(0, M.TAU, 97)], 0.007, 8), st.colour("#8FA3D6", flat=True), name, line=0, shadow=False, role="set")
            st.move(f"{b}.way", **dict(zip("xyz", place(hub).T)))
        done[b] = at
        if look == "sun":
            P.sun(st, b, name, tuple(at[0]), size[b])
            return at
        st.add(b, parent=name)
        st.move(b, **dict(zip("xyz", at.T)))
        tip = np.radians(lean.get(b, 0))
        turn = st.add(b + ".lean", parent=b, turn=(0, tip, 0) if leans.get(b) == 0 else (-tip, 0, 0))
        spin = angle.get((b, True))
        if look == "earth":
            P.globe(st, b + ".turn", turn, radius=size[b], axis=(1.35 if central else 1.16) if b in lean else False)
        elif look == "moon":
            P.moon(st, b + ".turn", turn, radius=size[b])
        else:
            st.add(b + ".turn", parent=turn)
            st.part(b + ".ball", S.ball(size[b], seg=56), look, b + ".turn", rough=0.8, line=0)
        if spin is None and hub is not None and hub != sun:
            spin = turned[b]  # a moon always shows its planet the same side
        if spin is not None:
            st.move(b + ".turn", rz=spin)
        for part, _, lat, lon, kind in [p for p in places if p[1] == b]:
            a, c = np.radians(lat), np.radians(lon - 90)
            up = np.array([np.cos(a) * np.cos(c), np.cos(a) * np.sin(c), np.sin(a)])
            east = np.array([-np.sin(c), np.cos(c), 0])
            st.add(part, parent=b + ".turn", at=tuple(up * size[b] * 0.985), turn=angles(np.stack([east, np.cross(up, east), up], axis=1)))
            if kind == "house":
                P.house(st, part + ".house", part, wall="#FFF1D6", roof="#E8483F")
            else:
                P.pin(st, part + ".pin", part)
            s = size[b] * (0.075 if kind == "house" else 0.42)
            st.move(part + "." + kind, sx=s, sy=s, sz=s)
        return at
    for b in rows:
        place(b)
    for b in rows:
        if b != sun:
            st.sunlight(sun, b, [(o, size[o]) for o in rows if eclipse and o not in (b, sun)])
    for b in lean:  # the axis is a sign: seen by day and by night
        for n, colour in ((".turn.rod", "#F4F1E8"), (".turn.north", "#E8483F")):
            if b + n in st.nodes:
                st.nodes[b + n].paint = [st.colour(colour, flat=True)]
    for part, _, _, _, kind in places:  # lights on in the windows
        for n in st.family(part):
            if ".glass." in n:
                st.nodes[n].paint, st.nodes[n].shadow = [st.colour("#FFD56B", flat=True)], False
    subjects, light = list(rows), []
    if not central:
        a, b = side - hand * size[sun] * 0.55, hand * size[middle] * 1.03
        light = X.rays(st, "Light", (a, 0, 0), (b if alone else hand * reach(middle) * k * 1.04, 0, 0), size[sun] * 0.8, size[middle] * 0.98, parent=name, into=size[middle] * 0.6 + (reach(middle) - rows[middle][2]) * k)
    above = 14.0 if alone or central else 26.0
    for b, (_, _, radius, hub, far) in rows.items():  # from so high that a moon behind its planet shows above it
        if hub not in (None, sun) and not central:
            above = max(above, min(44.0, math.degrees(math.asin(min(1, 0.92 * (radius + rows[hub][2]) / far)))))
    if seen:
        m, planet = seen
        if m not in rows or rows[m][3] != planet:
            raise ValueError(f"turning: SEEN is (moon, planet) and the moon goes round that planet; not {seen!r}")
        r = inset * k
        st.add("View", parent=name, at=(-hand * aside * k, 0, 0))
        P.moon(st, "View.turn", "View", radius=r)
        st.move("View.turn", rz=np.radians(90))
        st.add("View.lamp", parent=name)
        st.sunlight("View.lamp", "View")
        subjects.append("View")
        st.tag(f"Seen from\n{st.sheet.words(planet)}", "View", r, 1)
    # --- words, camera and what the checks need ---
    st.events.update(st_events)
    st.rounds = [(b, size[b]) for b in rows] + ([("View", inset * k)] if seen else [])
    st.put(name, "space")
    st.plan["whole"] = [{"object": name, "apart": "bodies in space do not touch"}]
    st.plan["solids"] = [b for b in rows]
    for n, (_, parts, _) in enumerate(st.steps, 1):
        for p in parts:
            if any(w["part"] == p or w["words"] == p for w in st.wanted):
                continue
            if halves and p in halves[1:]:
                st.tag(st.sheet.words(p), halves[0], size[halves[0]], n, aside=0.5 * hand if p == halves[1] else -0.5 * hand, level=-0.5, over=light)
            elif p in rows:
                last = next((q - 1 for q in range(n, len(st.steps) + 1) if p not in st.steps[q - 1][1]), None)
                st.tag(st.sheet.words(p), p, size[p], n, until=last, hub=rows[p][3], under=not any(r[3] == p for r in rows.values()) or bool(seen), over=light)
            elif p in spots:
                st.tag(st.sheet.words(p), p, 0.5 * size[spots[p][1]], n, under=False, hub=spots[p][1], over=[spots[p][1]])
            else:
                raise ValueError(f"turning: STEPS, step {n} names {p!r}. It can name: {', '.join([*rows, *spots, *(halves[1:] if halves else [])])}")
    if not central:
        subjects.remove(sun)  # it may be cut off by the edge: what it lights matters more
    st.subject(*subjects)
    st.plan["in_frame"] += [{"object": b, "margin": 0.02, "least": 0.0, "tall": round(float(np.ptp(st.family_verts(b, 0)[:, 2])), 3)} for b in subjects]
    for n, (_, parts, _) in enumerate(st.steps, 1):
        for p in sorted({p for p in parts if p in spots} | {who for who, _ in [events.get(n, (None, None))] if who in spots}):
            f0, f1 = st.step(n)
            what = asked.get(n) if events.get(n, (None,))[0] == p else None
            st.shows.append({"object": p, "around": spots[p][1], "radius": round(size[spots[p][1]], 4), "lamp": sun, "frames": [(f0 + f1) // 2, f1],
                             "state": "day" if what in BY_DAY else "night" if what in ("night", "midnight") else "", "from": f"scene.py, EVENTS, step {n}"})
    across = (0.06, 0.94) if central else (0.08, 0.62) if alone else (0.05, 0.78)
    st.finish(above=above, across=across if hand > 0 else (1 - across[1], 1 - across[0]), corner=not central)
    if seen:  # lit from the side the people see; measured from where the camera is, because the picture stands beside the middle
        m, planet = seen
        to_sun, to_moon = done[sun] - done[planet], done[m] - done[planet]
        t = np.arctan2(to_moon[:, 1], to_moon[:, 0]) - np.arctan2(to_sun[:, 1], to_sun[:, 0])
        toward = np.stack([st.world("Camera", i)[:3, 3] - st.world("View", i)[:3, 3] for i in range(len(st.frames))])
        toward /= np.linalg.norm(toward, axis=1)[:, None]
        right = np.cross((0, 0, 1), toward)
        right /= np.linalg.norm(right, axis=1)[:, None]
        way = -np.cos(t)[:, None] * toward + np.sin(t)[:, None] * right
        st.move("View.lamp", **dict(zip("xyz", (np.array(st.path("View")) + 20 * way).T)))
    ways = [(0, 0, 0)] if central else [(-hand * f * (side * hand), 0, 0) for f in np.linspace(0, 1, 9)]
    _clear_sky(st, sun, [(off, 2.05 * size[sun] if n == 0 else 1.05 * max(size[sun], size[middle])) for n, off in enumerate(ways)])
    return st


def _clear_sky(st, lamp, spots):
    """Take away the stars that would shine through the glow and the beam of a lamp: [(way from the lamp, radius)]."""
    stars = st.nodes["Stars"].mesh
    n = len(S.ball(0.1, seg=6).v)
    v, gone = stars.v.reshape(-1, n, 3), np.zeros(len(stars.v) // n, bool)
    for i in np.linspace(0, len(st.frames) - 1, 12).astype(int):
        m, eye = st.world("Stars", i), st.world("Camera", i)[:3, 3]
        way = np.einsum("nj,kj->nk", v.mean(axis=1), m[:3, :3]) + m[:3, 3] - eye  # not @: on some Macs that warns of an overflow with plain small numbers
        for off, radius in spots:
            c = st.world(lamp, i)[:3, 3] + off - eye
            t = np.maximum(0, np.einsum("nj,j->n", way, c) / (way * way).sum(axis=1))
            gone |= np.linalg.norm(way * t[:, None] - c, axis=1) < radius
    faces = len(stars.f) // len(gone)
    new = np.cumsum(~gone) - 1
    st.nodes["Stars"].mesh = S.mesh(v[~gone].reshape(-1, 3), [tuple(int(new[q // n] * n + q % n) for q in f) for k, f in enumerate(stars.f) if not gone[k // faces]])


def _through(frames, knots, most):
    """A smooth way through (frame, degrees) knots that never turns back; before the first and after the last it goes on at the same pace.
    most: how many degrees it may pass before the first: beside the Sun few, so that it is not behind it while the first lines are spoken."""
    x, y = (np.array(v, float) for v in zip(*sorted(knots)))
    pace = (y[-1] - y[0]) / (x[-1] - x[0]) if len(x) > 1 else 300 / (frames[-1] - frames[0])
    first, last = min(pace * (x[0] - frames[0]), most), min(pace * (frames[-1] - x[-1]), 75)
    x = np.concatenate([[frames[0] - 1], x, [frames[-1] + 1]])
    y = np.concatenate([[y[0] - max(first, 1)], y, [y[-1] + max(last, 1)]])
    d = np.diff(y) / np.maximum(np.diff(x), 1e-6)
    m = np.concatenate([[d[0]], 2 * d[:-1] * d[1:] / np.maximum(d[:-1] + d[1:], 1e-9), [d[-1]]])
    i = np.clip(np.searchsorted(x, frames, "right") - 1, 0, len(x) - 2)
    h = np.maximum(x[i + 1] - x[i], 1e-6)
    t = (frames - x[i]) / h
    return (y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) - m[i + 1] * h * t * t * (1 - t))


def _done(st, name, tall, close=None, dim=0.45, stay=True, **layout):
    """close: (step, parts), or a list of them: from that step on those parts fill the picture. The name of the whole goes back out."""
    st.subject(name)
    st.plan["in_frame"].append({"object": name, "margin": 0.02, "tall": round(tall or float(np.ptp(st.family_verts(name, 0)[:, 2])), 3)})
    st.point_out(stay, dim=dim)
    views = [close] if isinstance(close, tuple) else list(close or [])
    for n, v in enumerate(views):
        if not (isinstance(v, tuple) and len(v) == 2 and (isinstance(v[0], int) or v[0] in st.halves) and v[1] and not isinstance(v[1], str)):
            raise ValueError(f"CLOSE: write (3, [\"Crank\", \"Rod\"]), or a list of them, not {v!r}")
        if not (views[n - 1][0] if n else 0 if st.cuts else 1) < v[0] < len(st.steps) + 1:  # 3.5 is the second picture of step 3
            raise ValueError(f"CLOSE: the steps must go up, from step 2 to step {len(st.steps)}: step {v[0]} does not fit")
    st.finish(views=views, **layout)
    if views:  # the whole stays in the picture until the camera moves in, then the parts of each view
        whole, seen = st.plan["in_frame"].pop(), []
        for (n, parts, _, there), end in zip(st.views, [v[2] - (v[0] in st.cuts) for v in st.views[1:]] + [st.last]):
            for p in parts if st.cuts.get(n, {}).get("points") is None else ():  # a close view shows a piece of its part
                high = [float(np.ptp(st.family_verts(p, f - st.first)[:, 2])) for f in (there, (there + end) // 2, end)]
                seen.append({**whole, "object": p, "frames": [there, end], **({} if p == name else {"least": 0.0, "tall": round(high[0], 3)})})
                if p != name and np.ptp(high) > 0.04 * max(high):  # it turns, so its height says nothing
                    del seen[-1]["tall"]
                    seen[-1]["turns"] = True
        st.plan["in_frame"] += seen
    return st

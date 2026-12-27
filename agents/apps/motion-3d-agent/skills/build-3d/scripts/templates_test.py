#!/usr/bin/env python3
"""Every template must build at any length and size, give the same checks.json twice, and answer wrong input in plain words.

Usage, in the sandbox: templates_test.py [-- <template> ...]
"""
import glob
import json
import os
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "check-3d", "scripts")]
import numpy as np  # noqa: E402

import audit  # noqa: E402
import make_checks  # noqa: E402
import shapes  # noqa: E402
import sheet  # noqa: E402
import spread  # noqa: E402
import to_blender  # noqa: E402
import explain as X  # noqa: E402
import parts  # noqa: E402
import matter  # noqa: E402
import templates as T  # noqa: E402
from shot import LONGEST  # noqa: E402
from preflight import load, run  # noqa: E402
from stage import Stage  # noqa: E402

TEMPLATES = os.path.join(HERE, "..", "..", "explain-3d", "templates")


def shot(folder, source, rows, seconds=None, size=(1280, 720), fps=24):
    """Write a shot as movie.py does: scene.py, facts.json and the voice.json of a silent movie. seconds: of each line, or a list with one for each."""
    path = os.path.join(folder, "scene.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    with open(os.path.join(folder, "facts.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    if not seconds and os.path.exists(os.path.join(folder, "voice.json")):  # then the third value of each step counts
        os.remove(os.path.join(folder, "voice.json"))
    if seconds:
        steps = {}
        exec(re.search(r"(?ms)^STEPS = .*?(?=^# END)", source)[0], steps)
        ends = np.cumsum([round(s * fps) for s in (seconds if isinstance(seconds, list) else [seconds] * len(steps["STEPS"]))]).tolist()
        with open(os.path.join(folder, "voice.json"), "w", encoding="utf-8") as f:
            json.dump({"fps": fps, "frames": ends[-1], "size": size, "cues": {}, "mouth": [0.0] * ends[-1],
                       "lines": [[a + 1, b, ""] for a, b in zip([0, *ends], ends)]}, f)
    return path


def refused(what, folder, source, rows, *say, **more):
    try:
        make_checks.make(load(shot(folder, source, rows, **{"seconds": 4, **more})))
    except (ValueError, NameError) as e:
        assert all(s in str(e) for s in say), f"{what}: {e}"
        print(f"ok  refused: {what}")
        return
    raise AssertionError(f"accepted: {what}")


STRAY = """

whole = build


def build(mute=False):
    st = whole(mute)
    i = len(st.frames) // 2
    eye, (lo, hi) = st.path("Camera")[i], st.box("Cow", i)
    edge = np.array([lo[0] + 0.12 * (hi[0] - lo[0]), (lo[1] + hi[1]) / 2, lo[2] + 0.6 * (hi[2] - lo[2])])
    at, far = eye + 1.4 * (edge - eye), 1.4 * np.linalg.norm(edge - eye)
    main = eye + far * st.world("Camera", i)[:3, :3] @ np.array((0.27, 0.05, -1))  # its main part, 300 to 500 cells of the picture, stands free
    tuft = S.join((S.ball(0.12 * (hi[2] - lo[2]), seg=16), (0, 0, 0), 0), (S.ball(0.115 * far * 36 / st.lens, seg=24), main - at, 0))
    st.add("Tuft", tuft, st.colour("#3E7D3A"), at=at, line=0, role="backdrop")
    return st
"""


def ready_parts(folder):
    """Every ready thing of parts.py passes every rule beside a person, and wrong comparisons in captions are found."""
    with open(os.path.join(TEMPLATES, "sizes.py"), encoding="utf-8") as f:
        source = re.sub(r'(?m)^PLACE = .*$', 'PLACE = "outdoors"', re.sub(r'(?m)^MEASURE = .*$', 'MEASURE = "height"', f.read()))
    things = {**{k.capitalize(): "P.animal" for k in parts.KINDS}, "Door": "P.door", "House": "P.house",
              "Mountain": "P.mountain", "Volcano": "lambda st, n: P.mountain(st, n, crater=0.2, top=\"#FF8A2A\")"}
    base = {"source": "https://example.org/test", "quote": "a test row, no real source", "shown": "true", "measure": "height", "unit": "m"}
    bad = []
    for name, maker in things.items():
        new = f'THINGS = [("{name}", {maker}), ("Person", P.person)]'
        here = re.sub(r"(?m)^THINGS = .*$", lambda _: new, re.sub(r"(?m)^STEPS = .*$", f'STEPS = [("", "{name}"), ("", "Person")]', source))
        rows = [{**base, "claim": "test", "part": name, "number": 2.4, "words": name}, {**base, "claim": "test", "part": "Person", "number": 1.7, "words": "Person"}]
        path = shot(folder, here, rows, 4)
        found = run(path, make_checks.make(load(path)))[0]
        print(f"{'BAD' if found else 'ok '} parts: {name}" + (f": {[x[1:] for x in found][:4]}" if found else ""), flush=True)
        bad += [name] if found else []
        if name == "Cow":  # planted: the end of something that hides behind the cow
            path = shot(folder, here + STRAY, rows, 4)
            assert any("stray part" in str(x) and "Tuft" in str(x) for x in run(path, make_checks.make(load(path)))[0]), "a stray piece beside a cow is not found"
            print("ok  caught: parts: a stray piece beside a cow")
    if bad:
        sys.exit(f"BAD: {', '.join(bad)}")  # exit code 1, however this is called
    rows = [{**base, "claim": "test", "part": p, "number": n} for p, n in (("Giraffe", 5.5), ("Door", 2.0))]
    with open(os.path.join(folder, "facts.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f)
    numbers = sheet.load(folder)
    for text in ("As tall as three doors", "A door is half as tall as a giraffe", "Exactly 2 times as tall as a door"):
        assert sheet.compared(text, numbers, ["Giraffe"]), text
    for text in ("Almost as tall as three doors", "More than twice as tall as a door", "2.75 times as tall as a door", "How tall is a giraffe?", "Three doors", "Three times as heavy as a door"):
        assert not sheet.compared(text, numbers, ["Giraffe"]), text
    print("ok  parts: comparisons in captions")
    st = Stage(1, 24, size=(1280, 720))
    st.paint("Red", "#E8483F")
    for part, x in (("Near", 0.0), ("Between", 1.5), ("Aside", 1.5)):
        st.add(part, shapes.ball(0.4, seg=16), "Red", at=(x, 0, 2.0 if part == "Aside" else 0.0))
    st.camera((0, -12, 0), (0, 0, 0))
    tip = audit.project(st, np.zeros((1, 3)), 0)[0][0]
    assert audit.crossed(st, tip + (0.4, 0), tip, "Near", 0)[0] == "Between" and audit.crossed(st, tip - (0.4, 0), tip, "Near", 0)[0] is None
    print("ok  parts: a label's line across another part")


def fills(st):
    """The share of its room that the picture uses in the last view of whole things: what is shown, with the words that stand by it."""
    k = max(k for k, v in enumerate(st.views) if st.cuts.get(v[0], {}).get("points") is None)
    end = st.views[k + 1][2] - st.first if k + 1 < len(st.views) else len(st.frames)
    q = np.concatenate([audit.project(st, st.family_verts(n, i), i)[0] for i in np.linspace(st.views[k][3] - st.first, end - 1, 9).astype(int)
                        for n in [*st.views[k][1], *(k for k, p in st.nodes.items() if p.role == "label" and re.match(r"L\d+\.[^.]+$", k) and st.value(k, "fade", i) < 0.5)]])
    return max(np.ptp(np.clip(q[:, 0], 0, 1)) / 0.88, np.ptp(np.clip(q[:, 1], 0, 1)) / (0.6 if "Note" in st.nodes else 0.7))


def arrivals(folder, source, rows):
    """sizes: each thing comes with its own line, the camera holds what is there, and nothing is a dot."""
    base = {"source": "https://example.org/test", "quote": "a test row, no real source", "shown": "true", "measure": "height", "unit": "m"}

    def two(steps, small, things='[("House", P.house), ("Tower", lambda st, n: st.part("Mast", S.block((10, 10, 100)), "#F5F3EC", n, (0, 0, 50)))]', place="outdoors"):
        text = re.sub(r"(?m)^STEPS = .*$", lambda _: "STEPS = " + steps, re.sub(r"(?m)^THINGS = .*$", lambda _: "THINGS = " + things, source))
        return re.sub(r"(?m)^PLACE = .*$", f'PLACE = "{place}"', text.replace('MEASURE = "radius"', 'MEASURE = "height"')), [{**base, "claim": "test", "part": p, "number": n, "words": p} for p, n in (("House", small), ("Tower", 170))]
    st = load(shot(folder, *two('[("", "House"), ("", "Tower")]', 7), 4))  # 4% of the tower, but it comes first
    shown = [[p for p in ("House", "Tower") if st.value(p, "fade", f - 1) < 0.5] for f in (30, st.last)]
    assert shown == [["House"], ["House", "Tower"]], shown
    house = [np.ptp(audit.project(st, st.family_verts("House", f - 1), f - 1)[0], axis=0).max() for f in (90, st.last)]
    assert house[0] > 0.5 and house[1] < 0.08, house
    path = shot(folder, *two('[("", "House"), ("", "Tower")]', 7), 4)
    found = run(path, make_checks.make(load(path)))[0]
    assert not any(x[0] == "FAIL" for x in found), found
    print("ok  sizes: each comes with its line, the small one first and large; parts without a parent go under their thing")
    pile = lambda up: f'[("House", P.house), ("Tower", lambda st, n: [st.part("Mast", S.block((10, 10, 100)), "#F5F3EC", n, (0, 0, 50)), st.part("Blade", S.block((10, 10, 40)), "#E8483F", n, (0, 0, 120 + {up}))])]'  # noqa: E731
    for up in (-1, 0.3):  # sunk in, or a gap too small to be found while the tower is still small
        path = shot(folder, *two('[("", "House"), ("", "Tower")]', 7, pile(up)), 4)
        assert (up > 0) == any(x[1] == "17 one piece" and "Blade" in str(x) for x in run(path, make_checks.make(load(path)))[0]), up
    print("ok  sizes: a gap in a thing that comes up is found when it stands there full-grown")
    text, _ = two('[("First the ordinary front door", "Door"), ("Then the reticulated giraffe", "Giraffe"), ("At last the elephant", "Elephant")]', 7,
                  '[("Door", P.door), ("Giraffe", P.animal), ("Elephant", P.animal)]')
    rows = [{**base, "claim": "test", "part": p, "number": n, "words": w} for p, n, w in (("Door", 2, "Ordinary front door"), ("Giraffe", 5.5, "Reticulated giraffe"), ("Elephant", 3.3, "African bush elephant"))]
    rows += [{**base, "claim": "test", "words": w} for w in ("First the ordinary front door", "Then the reticulated giraffe", "At last the elephant")]
    path = shot(folder, text, [{k: v for k, v in r.items() if "part" in r or k not in ("measure", "unit")} for r in rows], 3.5)
    st = load(path)
    found = run(path, make_checks.make(st))[0]
    assert not any(x[0] == "FAIL" for x in found), found
    print("ok  sizes: long words stay clear of the caption when the camera arrives")
    to_blender.prove(st, *to_blender.build(st))
    print("ok  sizes: no eyes in the air before their animal comes")
    signs = {"Wind": 'X.wind(st, "Wind", n, (0, -3, 2), (1, 0, 0), 2, 4, 5)', "Flow": 'X.flow(st, "Flow", [(-3, -3, 1), (3, -3, 1)], 5, 2, 0.2, st.colour("#FFD21F"), parent=n)',
             "Wire": 'X.wire(st, "Wire", n, [(-3, -3, 1), (3, -3, 1)], 0.1)', "Rays": 'X.rays(st, "Rays", (-3, -3, 4), (0, -3, 1), 0.3, 0.6, parent=n)'}
    path = shot(folder, *two('[("", "House"), ("", "Tower")]', 100, f'[("House", P.house), ("Tower", lambda st, n: [P.house(st, "Hut", n), {", ".join(signs.values())}])]'), 4)
    st = load(path)
    hung = [n for n, p in st.nodes.items() if p.role == "sign"]
    assert {n.split(".")[0] for n in hung} == set(signs) and all(st.value(n, "fade", i) == 1 for n in hung for i in range(st.step(2)[0] - st.first)), "an arrow or a bead shows before its tower comes"
    px = [np.ptp(audit.project(st, st.verts(n, i)[1:13], i)[0][:, 1]) * 720 for n in st.winds[0][0] for i in range(st.there(2) - st.first, len(st.frames), 6) if st.value(n, "sx", i) == 1]
    assert len(px) > 10 and 11 < min(px) and max(px) < 16, f"arrows of X.wind {min(px):.1f} to {max(px):.1f} pixels thick beside a tower that stands"
    print("ok  sizes: wind, flow, wire and rays come with their thing; the wind is measured when it stands full-grown")
    checks = make_checks.make(st)
    early = lambda: {(x[0], x[2].split(".")[0]) for x in audit.judge(st, checks) if "shows before" in x[4]}  # noqa: E731
    st.camera(*st.fit(["Tower"], frames=[st.first]))  # planted: the camera looks where the tower will stand, and nothing hides what hangs on it
    assert not early(), early()
    for n in hung:
        st.move(n, fade=0)
    assert early() == {("WARN", k) for k in signs}, early()
    assert sum("shows before" in x[4] for x in audit.judge(st, checks)) == len(signs), "one word for each flow is enough"
    print("ok  warned: sizes: each of the four when it shows before its thing")
    refused("sizes: a small thing that comes last is a dot", folder, *two('[("", "Tower"), ("", "House")]', 7), "pixels", "before the larger things")
    refused("sizes: under 3% of the largest", folder, *two('[("", "House"), ("", "Tower")]', 4), "a second shot")


def helpers():
    """Plates of any outline, bends, wires, wind and a house of any size."""
    volume = lambda m: (lambda a, b, c: (a * np.cross(b, c)).sum() / 6)(*audit.corners(m))  # noqa: E731
    corner = [(1, 1), (5, 1), (5, 2), (2, 2), (2, 5), (1, 5)]  # not seen whole from (0, 0), nor from its middle
    for axis in "XYZ":
        for outline in (corner, corner[::-1], [(0, 0), (0.3, 0), (0.8, 1.6), (0.2, 6), (-0.1, 6), (-0.4, 1.6)]):
            p = np.array(outline, float)
            q = np.roll(p, -1, axis=0)
            assert abs(volume(shapes.prism(outline, 0.1, axis)) - 0.2 * abs((p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum() / 2)) < 1e-9, (axis, outline)
    try:
        shapes.prism([(0, 0), (1, 1), (1, 0), (0, 1)], 0.1)
        raise AssertionError("accepted: an outline that crosses itself")
    except ValueError as e:
        assert "crosses itself" in str(e)
    print("ok  parts: a flat plate of any outline, no sliver; one that crosses itself is refused")
    st = Stage(1, 96, size=(1280, 720))
    st.part = lambda name, mesh, colour, parent=None: st.add(name, mesh, st.paint(colour, colour), parent)
    st.colour = lambda colour, **more: st.paint(colour + " bead", colour, **more)
    X.wire(st, "Wire", None, [(0, 0, 0), (0, 0, 2), (3, 0, 2)], 0.05, f0=10)
    beads = [n for n in st.nodes if n.startswith("Wire.bead")]
    pipe = shapes.bend([(0, 0, 0), (0, 0, 2), (3, 0, 2)], 0.3)
    line = np.concatenate([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(pipe, pipe[1:])])
    off = max(np.linalg.norm(line - st.world(n, i)[:3, 3], axis=1).min() for n in beads for i in range(20, 96, 5))
    assert off < 0.05, f"a bead stands {off:.3f} beside its wire"
    assert sum(st.value(n, "sx", 95) > 0.9 for n in beads) > len(beads) / 2, "the beads run dry at the end"
    assert np.allclose(shapes.bend([(0, 0, 0), (0, 0, 0), (0, 0, 2), (0, 0, 2)], 0.3), [(0, 0, 0), (0, 0, 2)])  # a point given twice
    print("ok  parts: beads stay on their wire, through its bends, to the end of the shot")
    X.wind(st, "Wind", None, (0, 0, 2), (0, 1, 0), 4, 4, 3)
    at = np.array([st.path(f"Wind.{k}") for k in range(1, 6)])
    size = np.array([st.channels[f"Wind.{k}", "sx"] for k in range(1, 6)])
    assert np.ptp(at[:, :, 0]) > 3 and np.ptp(at[:, :, 2]) > 3 and np.abs(np.diff(size, axis=1)).max() < 0.2 and size[:, :-1][np.linalg.norm(np.diff(at, axis=1), axis=2) > 0.2].max() < 0.1
    print("ok  parts: wind covers the whole width, and no arrow pops")
    for size, windows in (((2.4, 2.0, 1.3), 2), ((6.0, 5.0, 5.6), 5)):
        st = Stage(1, 2)
        st.part = lambda name, mesh, colour, parent=None, at=(0, 0, 0), turn=(0, 0, 0), st=st, **more: st.add(name, mesh, st.paint(colour, colour), parent, at, turn)
        parts.house(st, "House", size=size)
        box = {n: (st.verts(n, 0).min(axis=0), st.verts(n, 0).max(axis=0)) for n in st.nodes if st.nodes[n].mesh}
        glass = [b for n, b in box.items() if ".glass." in n]
        assert len(glass) == windows and all(b[1][2] < size[2] and b[0][0] > -size[0] / 2 for b in glass) and box["House.door.leaf"][1][2] < size[2], (size, len(glass))
    print("ok  parts: door and windows fit a house of any size; high walls get a second row")
    st = Stage(1, 2)
    st.paint("Red", "#E8483F")
    st.add("Hub", shapes.cylinder and shapes.lathe([(0, -0.3), (0.26, -0.3), (0.26, 0.3), (0, 0.3)], axis="Y"), "Red")
    st.add("Blade", shapes.prism([(-0.14, 0), (0.14, 0), (0.2, 3), (-0.1, 3)], 0.045), "Red", at=(0, 0, 0.24))
    st.add("Loose", shapes.prism([(-0.14, 0), (0.14, 0), (0.2, 3), (-0.1, 3)], 0.045), "Red", at=(0, 0, 0.27))
    world = {n: st.verts(n, 0) for n in st.nodes}
    assert audit.touch(st, world, "Blade", "Hub") and not audit.touch(st, world, "Loose", "Hub")
    print("ok  parts: a flat end 0.02 deep in something round touches it; one 0.01 above it does not")


HOME = '{"Earth": 23.4}, [("Home", "Earth", 48, 10, "house")]'
SWAPS = {  # other subjects of `turning`: BODIES after the Sun, LEAN and PLACES, HALVES to ECLIPSE, and for each step (the names in it, its event)
    "last quarter": (None, "{}, []", 'None, ("Moon", "Earth"), False', [(["Earth", "Moon"], None), ("Moon", "full"), ("Moon", "last quarter"), ("Moon", "new")]),
    "day and night": ('("Earth", "earth", 1.0)', HOME, '("Earth", "Day", "Night"), None, False', [(["Sun", "Earth"], None), (["Day", "Night"], None), ("Home", "sunrise"), ("Home", "morning"), ("Home", "night")]),
    "noon, midnight": ('("Earth", "earth", 0.5)', HOME, '("Earth", "Day", "Night"), None, False', [("Sun", None), ("Home", "noon"), ("Home", "midnight")]),
    "sunset": ('("Earth", "earth", 0.5)', HOME, '("Earth", "Day", "Night"), None, False', [(["Sun", "Earth"], None), ("Home", "afternoon"), ("Home", "sunset"), ("Home", "night")]),
    "eclipse": (None, "{}, []", "None, None, True", [(["Earth", "Moon"], None), ("Moon", "new"), ("Moon", "full")]),
    "seasons": ('("Earth", "earth", 0.55, "Sun", 2.4)', '{"Earth": 23.4}, []', "None, None, False", [(["Sun", "Earth"], None), ("Earth", "summer"), ("Earth", "autumn"), ("Earth", "winter")]),
    "a moon on the way round the Sun": ('("Earth", "earth", 0.4, "Sun", 3.0), ("Moon", "moon", 0.15, "Earth", 0.8)', "{}, []", "None, None, False", [(["Earth", "Moon"], None), ("Moon", "full"), ("Moon", "new")])}


def swapped(source, bodies, lean, halves, steps):
    """(scene.py, facts.json) of another subject: only marked parts change."""
    said = [f"Line {'abcdef'[n]}" for n in range(len(steps))]
    if bodies:
        source = re.sub(r"(?m)^BODIES = .*$", lambda _: f'BODIES = [("Sun", "sun", 0.5), {bodies}]', source)
    source = re.sub(r"(?m)^LEAN, PLACES = .*$", lambda _: "LEAN, PLACES = " + lean, source)
    source = re.sub(r"(?m)^HALVES, SEEN, ECLIPSE = .*$", lambda _: "HALVES, SEEN, ECLIPSE = " + halves, source)
    source = re.sub(r"(?ms)^STEPS = .*?(?=^# END)", lambda _: f"STEPS = {[(w, p) for w, (p, _) in zip(said, steps)]}\n", source)
    source = re.sub(r"(?m)^EVENTS = .*$", lambda _: f"EVENTS = { {n: (p, what) for n, (p, what) in enumerate(steps, 1) if what} }", source)
    proof = {"source": "https://example.org", "title": "Test", "quote": "a test, not a source"}
    names = list(dict.fromkeys(p for ps, _ in steps for p in ([ps] if isinstance(ps, str) else ps)))
    return source, [*({**proof, "claim": w, "words": w, "shown": "true"} for w in said), {**proof, "claim": "a model", "words": "Model, not to scale", "shown": "not to scale", "note": "drawn nearer"},
                    *({"words": p, "check": "plain", **({} if p in ("Day", "Night") else {"part": p})} for p in names), *([{"words": "Seen from\nEarth", "check": "plain"}] if '"Moon", "Earth"' in halves else [])]


def turning_swaps(folder, source, rows):
    for name, swap in SWAPS.items():
        found = run(*(lambda path: (path, make_checks.make(load(path))))(shot(folder, *swapped(source, *swap), 4)))[0]
        wrong = [x[1:] for x in found if "no exact check" not in str(x) and "nothing says how big" not in str(x)]
        print(f"{'BAD' if any(x[0] == 'FAIL' for x in found) else 'ok '} turning: {name}" + (f"; warns: {wrong[:4]}" if wrong else ""), flush=True)
        assert not any(x[0] == "FAIL" for x in found), name
    moon, day = SWAPS["last quarter"], SWAPS["day and night"]
    for swap, word in (((*moon[:2], 'None, ("Moon", "Earth"), True', moon[3]), "SEEN together with ECLIPSE"), ((*day[:3], [(["Sun"], None), ("Home", "morning"), ("Home", "sunset")]), "different sides")):
        refused("turning: " + word, folder, *swapped(source, *swap), word)
    # planted: a moon that is late, a place on the far side, a card that fades
    path = shot(folder, *swapped(source, *day), 4)
    for plant, words in ((lambda c: c["facts"][3]["check"].update(equals=300), "leaves too early"), (lambda c: c["shows"][0].update(frames=[330, 400]), "is behind"),
                         (lambda c: c["shows"][-1].update(state="day"), "is in the dark")):
        checks = make_checks.make(load(path))
        plant(checks)
        assert any(x[0] == "FAIL" and words in str(x) for x in run(path, checks)[0]), words
        print(f"ok  caught: turning: {words}")
    # planted: two events in each other's place; and words that only sound like an event
    def odd(text):
        path = shot(folder, text, rows, 4)
        return [str(x) for x in run(path, make_checks.make(load(path)))[0] if "its words say" in str(x)]
    mixed = re.sub(r"(?m)^EVENTS = .*$", lambda _: 'EVENTS = {2: ("Moon", "first quarter"), 3: ("Moon", "new"), 4: ("Moon", "full")}', source)
    assert not odd(source) and [w in x for w, x in zip(("'new', but EVENTS shows 'first quarter'", "'first quarter', but EVENTS shows 'new'"), odd(mixed))] == [True, True], odd(mixed)
    print("ok  warned: turning: two events in each other's place")
    for text, kind, what, other in (("A full turn brings a new day", "moon", "first quarter", None), ("We see the full lit side", "moon", "new", None), ("Now the *Moon* is full", "moon", "new", "full"),
                                    ("Why do we have day and night?", "place", "morning", None), ("Then it is night", "place", "morning", "night"), ("Deep in the night", "place", "midnight", None),
                                    ("After the night comes sunrise", "place", "sunrise", None), ("Half a year later: winter", "season", "summer", "winter")):
        assert T._other_event(text, kind, what) == other, (text, T._other_event(text, kind, what))
    st = load(path)
    st.move("Step2", fade=0.5)
    assert any("half see-through" in str(x) for x in audit.judge(st, make_checks.make(load(path))))
    print("ok  caught: a card that is half see-through")


CRANK = """NAME, FRONT = "Engine", []
R, L = 0.3, 0.95  # crank radius, rod length
JOINTS = [("Rod", (0, 0, -L / 2), "Pin", (0, -0.22, 0)), ("Rod", (0, 0, L / 2), "Piston", (0, -0.02, 0))]


def build_thing(st, name):
    st.part("Base", S.block((1.5, 1.0, 0.14), 0.04), "#7A5C46", name, (0, 0, 0.07))
    st.part("Post", S.block((0.9, 0.12, 2.3), 0.03), "#6C7891", name, (0, 0.34, 1.27))
    turns = st.during(2, 0.1, 0.9) + 2 * st.during(3, 0.05, 0.95)
    st.part("Crank", S.lathe([(0, -0.05), (0.42, -0.05), (0.42, 0.05), (0, 0.05)], axis="Y"), "#F2B632", name, (0, 0.2, 0.62))
    st.part("Pin", S.lathe([(0, 0), (0.06, 0), (0.06, 0.3), (0, 0.3)], 24, "Y"), "#E8483F", "Crank", (0, 0, R))
    st.spin("Crank", turns)
    px, pz = R * np.sin(M.TAU * turns), 0.62 + R * np.cos(M.TAU * turns)
    top = pz + np.sqrt(L ** 2 - px ** 2)
    st.part("Piston", S.lathe([(0, -0.16), (0.3, -0.16), (0.3, 0.16), (0, 0.16)]), "#2F86D6", name)
    st.move("Piston", z=top)
    st.part("Rod", S.block((0.1, 0.06, L), 0.02), "#2FB7A8", name)
    st.move("Rod", x=px / 2, y=-0.02, z=(pz + top) / 2, ry=np.arctan2(-px, top - pz))
"""


def crank_and_piston(folder, source):
    """Another subject of `mechanism`: it passes; a wheel that tumbles and a rod off its pin do not."""
    source = re.sub(r"(?ms)^STEPS = .*?(?=^# END)", lambda _: 'STEPS = [("Line a", None), ("Line b", "Crank"), ("Line c", ["Rod", "Piston"])]\n', source)
    source = re.sub(r"(?ms)^NAME, FRONT = .*?(?=^# END)", lambda _: CRANK, source)
    source = re.sub(r"(?m)^PLACE, TURN, CLOSE = .*$", 'PLACE, TURN, CLOSE = "indoors", 20, None', source)
    proof = {"claim": "a test", "source": "https://example.org", "title": "Test", "quote": "a test, not a source", "shown": "true"}
    rows = [{**proof, "words": w} for w in ("Line a", "Line b", "Line c")] + [{"words": p, "check": "plain", "part": p} for p in ("Crank", "Rod", "Piston")]
    swap = lambda a, b: source.replace(a, b) if a in source else 1 / 0  # noqa: E731
    laid = swap('(0, 0.05)], axis="Y"), "#F2B632", name, (0, 0.2, 0.62))', '(0, 0.05)]), "#F2B632", name, (0, 0.2, 0.62), (M.TAU / 4, 0, 0))')
    for what, text, level, say in (("the crank and piston", source, "FAIL", None), ("a wheel that tumbles", laid.replace('st.spin("Crank", turns)', 'st.move("Crank", ry=M.TAU * turns)'), "WARN", "tumbles"),
                                   ("a rod off its pin", swap("x=px / 2, y", "x=px / 3, y"), "FAIL", "the joint opens"), ("a wrong point in JOINTS", swap("(0, 0, -L / 2)", "(0, 0, -L / 3)"), "FAIL", "at its best it is 0.1")):
        path = shot(folder, text, rows, 4)
        found = run(path, make_checks.make(load(path)))[0]
        assert load(path).loose == [], load(path).loose
        got = [x for x in found if x[0] == level and (say or "") in str(x)]
        assert bool(got) == bool(say), (what, found)
        print(f"ok  {'caught' if say else 'passes'}: mechanism: {what}" + (f": {got[0][1:]}" if say else ""))
    none = load(shot(folder, re.sub(r"(?m)^JOINTS = .*$", "JOINTS = []", source), rows, 4)).loose  # then the last stills sheet asks about them
    one = load(shot(folder, re.sub(r"(?m)^JOINTS = .*$", 'JOINTS = [("Rod", (0, 0, -L / 2), "Pin", (0, -0.22, 0))]', source), rows, 4)).loose
    assert sorted(none) == ["Crank", "Piston", "Rod"] and one == ["Piston"], (none, one)
    print("ok  asked: mechanism: the moving parts that are in no joint")
    refused("mechanism: st.spin on a wheel that is laid down with a turn", folder, laid, rows, "does not lie along Y")
    refused("mechanism: st.spin on a wheel whose mesh lies another way", folder, laid.replace(", (M.TAU / 4, 0, 0))", ")"), rows, "does not lie along Y")
    refused("mechanism: JOINTS left out", folder, re.sub(r"(?m)^JOINTS = .*\n", "", source), rows, "JOINTS")


DRIVE = '''NAME, FRONT = "Drive", []
JOINTS = []
BB, REAR = (0.7, 0, 0.75), (-0.7, 0, 0.85)  # the two axles


def build_thing(st, name):
    st.part("Foot", S.block((4.4, 0.7, 0.08), 0.03), "#7A5C46", name, (0, 0.3, 0.04))
    st.part("Post.1", S.tube([(0.7, 0.2, 0.06), (0.7, 0.2, 0.75)], 0.05), "#8E9BB3", name)
    st.part("Post.2", S.tube([(-0.7, 0.3, 0.06), (-0.7, 0.3, 0.85)], 0.05), "#8E9BB3", name)
    bar = lambda y0, y1, r: S.lathe([(0, y0), (r, y0), (r, y1), (0, y1)], 32, axis="Y")
    st.part("Crank", bar(-0.2, 0.24, 0.04), "#8E9BB3", name, BB)
    st.part("Arm", S.block((0.4, 0.05, 0.08), 0.02), "#E4E9F2", "Crank", (0.17, -0.18, 0))
    st.part("Pedal", S.block((0.2, 0.16, 0.05), 0.02), "#E8483F", "Crank", (0.34, -0.27, 0))
    P.gear(st, "Ring", "Crank", (0, -0.06, 0), teeth=32, pitch=0.063)
    ring = lambda p: np.hypot(np.hypot(p[..., 0], p[..., 2]) - 0.5, p[..., 1]) - 0.05
    st.part("Wheel", S.skin(ring, (-0.6, -0.1, -0.6), (0.6, 0.1, 0.6), 0.02), "#2B2B33", name, REAR)
    st.part("Spokes", S.join(*[(S.tube([(-0.49 * np.cos(a), 0, -0.49 * np.sin(a)), (0.49 * np.cos(a), 0, 0.49 * np.sin(a))], 0.012), (0, 0, 0), 0) for a in np.arange(4) * M.TAU / 8]), "#8E9BB3", "Wheel")
    st.part("Axle", bar(-0.1, 0.34, 0.03), "#8E9BB3", "Wheel")
    P.gear(st, "Sprocket", "Wheel", (0, -0.06, 0), teeth=16, pitch=0.063)
    turns = st.during(2, 0.1, 1) + 2 * st.during(3, 0, 1) + 2 * st.during(4, 0, 1) + st.during(5, 0, 0.8)
    P.chain(st, "Chain", name, "Ring", "Sprocket", turns)
    st.move("Pedal", ry=-M.TAU * turns)
'''


GEARS = '''NAME, FRONT = "Train", []
JOINTS = []


def build_thing(st, name):
    st.part("Foot", S.block((2.6, 0.7, 0.08), 0.03), "#7A5C46", name, (0.2, 0.2, 0.04))
    st.part("Post", S.block((2.4, 0.08, 1.3), 0.03), "#8E9BB3", name, (0.2, 0.2, 0.7))
    P.gear(st, "Big", name, (-0.4, 0, 0.75), teeth=32, pitch=0.08)
    P.gear(st, "Small", name, (0.255, 0, 0.75), teeth=16, pitch=0.08, colour="#E8483F")
    P.gear(st, "Last", name, (0.86, 0, 0.92), teeth=24, pitch=0.08, colour="#2FB7A8")
    P.gears(st, ["Big", "Small", "Last"], st.during(2, 0.1, 1) + st.during(3, 0, 0.9))
'''


def gear_train(folder, source):
    """Three gears in a row: opposite ways, speeds by their teeth, and never a tooth inside a tooth."""
    source = re.sub(r"(?ms)^STEPS = .*?(?=^# END)", lambda _: 'STEPS = [("Line a", None), ("Line b", ["Big", "Small"]), ("Line c", "Last")]\n', source)
    source = re.sub(r"(?ms)^NAME, FRONT = .*?(?=^# END)", lambda _: GEARS, source)
    source = re.sub(r"(?m)^PLACE, TURN, CLOSE = .*$", 'PLACE, TURN, CLOSE = "indoors", 20, None', source)
    proof = {"claim": "a test", "source": "https://example.org", "title": "Test", "quote": "a test, not a source", "shown": "true"}
    rows = [{**proof, "words": w} for w in ("Line a", "Line b", "Line c")] + [{"words": p, "check": "plain", "part": p} for p in ("Big", "Small", "Last")]
    try:  # the message says where the last one belongs: do what it says
        load(shot(folder, source, rows, 4))
        raise AssertionError("gears that do not meet were taken")
    except ValueError as e:
        assert "do not meet" in str(e) and "'Last'" in str(e), e
        source = source.replace("(0.86, 0, 0.92)", re.search(r"Put 'Last' at (\(.*?\))", str(e))[1])
    print("ok  refused: mechanism: gears that do not meet; the message says where to put them")
    path = shot(folder, source, rows, 4)
    found, _, st = run(path, make_checks.make(load(path)))
    assert not [x for x in found if "no exact check" not in str(x)], found
    big, small, last = (np.ptp(st.channels[w, "ry"]) * np.sign(st.channels[w, "ry"][-1] - st.channels[w, "ry"][0]) for w in ("Big", "Small", "Last"))
    assert abs(small / big + 2) < 1e-9 and abs(last / big - 32 / 24) < 1e-9, (big, small, last)
    cells = np.stack(np.meshgrid(np.linspace(-1, 1, 160), np.linspace(-1, 1, 160)), axis=-1).reshape(-1, 2) * 0.12

    def flat(w, i):
        """The outline of a wheel as the camera would see it from the front, in the units of the scene."""
        m = np.linalg.inv(st.world("Train", i)) @ st.world(w, i)
        v = st.nodes[w].mesh.v
        v = v[v[:, 1] < 0]
        v = v[np.hypot(v[:, 0], v[:, 2]) > 0.5 * st.nodes[w].rim[0]]
        v = v[np.argsort(np.arctan2(v[:, 2], v[:, 0]))]
        return (v @ m[:3, :3].T + m[:3, 3])[:, [0, 2]]

    def inside(q, poly):
        a, b = poly, np.roll(poly, -1, axis=0)
        x, y = q[:, :1], q[:, 1:]
        return (((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-30) + a[:, 0])).sum(axis=1) % 2 == 1
    worst = 0.0
    for i in range(st.step(2)[0] + 40, st.step(2)[0] + 52):
        for one, two in (("Big", "Small"), ("Small", "Last")):
            p, q = flat(one, i), flat(two, i)
            (a, b), (r1, n1), (r2, _) = (x.mean(axis=0) for x in (p, q)), st.nodes[one].rim, st.nodes[two].rim
            spot = a + (b - a) * (r1 + 0.27 * 0.08) / np.linalg.norm(b - a)
            worst = max(worst, (inside(spot + cells, p) & inside(spot + cells, q)).mean() * 0.24 ** 2 / 0.08 ** 2)
    assert worst < 0.02, f"teeth run into each other: {worst:.3f} of a squared pitch"
    print("ok  passes: mechanism: three gears; opposite ways, 32:16:24, no tooth inside a tooth")
    swap = lambda a, b: source.replace(a, b) if a in source else 1 / 0  # noqa: E731
    line = re.search(r"    P\.gears\(.*\n", source)[0]
    st = load(shot(folder, swap(line, line + '    X.wind(st, "Wind", "Train", (0, 0, 0.5), (1, 0, 0), 1, 1, 2)\n'), rows, 4))

    def thick():
        px = [np.ptp(audit.project(st, st.verts(n, i)[1:13], i)[0][:, 1]) * 720 for n in st.winds[0][0] for i in range(0, len(st.frames), 12) if st.value(n, "sx", i) == 1]
        assert len(px) > 20
        return min(px)
    assert thick() > 11, f"arrows of X.wind only {thick():.1f} pixels thick"
    st.winds[0][1](0.012 * 1)  # as X.wind makes them, before the camera has its say: too thin, or this test could not fail
    assert thick() < 9, f"{thick():.1f} pixels without the camera: choose a smaller wind for this test"
    print("ok  passes: mechanism: the arrows of X.wind are thick enough to see")
    refused("mechanism: gears that meet, each with its own st.spin", folder, swap(line, '    st.spin("Big", st.during(2))\n    st.spin("Small", -2 * st.during(2))\n'), rows, "P.gears(st")
    refused("mechanism: the same gears turned twice", folder, swap(line, line + line), rows, "take out your other P.gears")
    refused("mechanism: st.spin after P.gears", folder, swap(line, line + '    st.spin("Small", st.during(2))\n'), rows, "by itself", "'Small'")
    refused("mechanism: P.gears without turns", folder, swap(line, '    P.gears(st, ["Big", "Small", "Last"])\n'), rows, "give turns")


def behind_the_camera():
    """A label may point at something behind the camera only while nobody sees the label."""
    for back, fine in ((lambda f: f < 10, True), (lambda f: f > 50, True), (lambda f: f == 30, False), (lambda f: f == 11, False)):
        st = Stage(1, 60, 24, (1280, 720))
        st.paint("Red", "#FF0000")
        st.camera((0, -6, 1), (0, 0, 1))
        st.add("Box", shapes.block((1, 1, 1)), "Red", None, (0, 0, 1))
        st.move("Box", y=np.where(back(st.frames), -12.0, 0.0))
        try:
            X.label(st, "L", "Some words", (0.8, 0.8), "Box", (0.1, -0.5, 0.2), f0=10, f1=50)
        except ValueError as e:
            assert not fine and "behind the camera" in str(e), e
        else:
            assert fine, "accepted: a label that is shown while its point is behind the camera"
    print("ok  labels: a point behind the camera")


def dots_on_the_cut(name, folder, source, rows):
    """layers and presenter: the dot of each cut layer sits on the wall of the cut, the labels stand in order from the outside in, and no two lines cross."""
    for half in ("(1, 1, 1)", "(1, 1, 1.3)", "(1.2, 0.9, 0.8)"):
        st = load(shot(folder, re.sub(r"(?m)^SHAPE, HALF = None, \([^)]*\)", f"SHAPE, HALF = None, {half}", source), rows, 4))
        order, i = [p for p, _ in re.findall(r'\("(\w+)", "(#\w+)"\)', re.search(r"(?ms)^PARTS = .*?\]", source)[0])], len(st.frames) - 1
        labels = {p.points_at[0]: p for p in st.nodes.values() if hasattr(p, "points_at") and p.points_at[0] in order}
        assert set(labels) == set(order), set(labels)
        lines = []
        for part in order:
            spot = np.broadcast_to(labels[part].points_at[1], (len(st.frames), 3))[i]
            assert part == order[-1] or abs(spot[0] + spot[1]) < 0.01, f"{name} {half}: the dot of {part} is not on the cut wall: {spot.round(2)}"
            m = st.world(part, i)
            lines.append((audit.project(st, st.path(labels[part].name)[i][None], i)[0][0], audit.project(st, (m[:3, :3] @ spot + m[:3, 3])[None], i)[0][0]))
        side = lambda a, b, c: np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))  # noqa: E731
        crossed = [(order[j], order[k]) for k, (a, b) in enumerate(lines) for j, (c, d) in enumerate(lines[:k]) if side(a, b, c) != side(a, b, d) and side(c, d, a) != side(c, d, b)]
        sides = [[a[1] for a, b in lines if (a[0] > b[0]) == right] for right in (True, False)]
        assert not crossed and all((np.diff(ys) < 0).all() for ys in sides), f"{name} {half}: lines cross: {crossed}, or the labels are out of order"
    print(f"ok  {name}: each dot on the cut wall, labels from the outside in, no lines cross; a ball, a tall and a flat body")


def pedals_and_chain(folder, source):
    """A drive made of ready parts: a close-up that leaves most of it out, labels that find their own place, and a chain that keeps pace."""
    said = ["Line a", "Line b", "Line c", "Line d", "Line e"]
    source = re.sub(r"(?ms)^STEPS = .*?(?=^# END)", lambda _: 'STEPS = [("Line a", None), ("Line b", "Ring"), ("Line c", "Chain"), ("Line d", "Sprocket"), ("Line e", None)]\n', source)
    source = re.sub(r"(?ms)^NAME, FRONT = .*?(?=^# END)", lambda _: DRIVE, source)
    source = re.sub(r"(?m)^PLACE, TURN, CLOSE = .*$", 'PLACE, TURN, CLOSE = "indoors", 20, [(3, ["Ring", "Sprocket"]), (5, ["Drive"])]', source)
    proof = {"claim": "a test", "source": "https://example.org", "title": "Test", "quote": "a test, not a source", "shown": "true"}
    rows = [{**proof, "words": w} for w in said] + [{"words": p, "check": "plain", "part": p} for p in ("Ring", "Chain", "Sprocket")]
    rows[4]["check"] = {"kind": "rate", "of": ["Wheel", "Crank"], "about": [0, 1, 0], "equals": 2, "step": 5}
    swap = lambda a, b: source.replace(a, b) if a in source else 1 / 0  # noqa: E731
    path = shot(folder, source, rows, 4)
    found, _, st = run(path, make_checks.make(load(path)))
    assert not [x for x in found if "no exact check" not in str(x)], found
    wide, near = (np.ptp(audit.project(st, st.verts("Ring", i), i)[0][:, 0]) for i in (st.step(2)[1] - 1, st.step(4)[1] - 1))
    assert near > 1.3 * wide and near > 0.2, (wide, near)
    print(f"ok  passes: mechanism: pedals and chain; the big ring grows from {wide:.0%} to {near:.0%} of the picture")
    k, turned = 3, st.channels[("Crank", "ry")] / np.radians(360)
    way = np.cumsum(np.linalg.norm(np.diff(st.path(f"Chain.{k}") - st.path("Drive"), axis=0), axis=1))[-1]
    size = st.world("Ring", 0)[:3, 0] @ st.world("Ring", 0)[:3, 0]
    assert abs(way / (np.ptp(turned) * 32 * 0.063 * size ** 0.5) - 1) < 0.03, "the chain does not keep pace with its wheels"
    for w in st.wanted:  # the dot stands still while its wheel turns, and a label leaves with its step
        i, j = (max(st.step(w["step"])[0] + 45, w["f0"] + 12) - st.first, st.step(w["step"])[1] - st.first)
        assert np.linalg.norm(st._seen(w, i) - st._seen(w, j)) < 0.03 and w["f1"] <= st.step(w["step"])[1], w
    print("ok  mechanism: the chain keeps pace, the dots stand still, each label leaves with its step")
    for n, a, b in ((2, '("Line c", "Chain")', '("Line c", ["Ring", "Chain"])'), (3, '("Line c", "Chain")', '("Line c", None)')):
        seen = load(shot(folder, swap(a, b), rows[:5] + [r for r in rows[5:] if f'"{r["part"]}"' in swap(a, b).split("# END")[0]], 4))
        assert len([w for w in seen.wanted if w["part"] == "Ring"]) == 1 and (n == 3 or seen.wanted[0]["f1"] == seen.step(3)[1]), n
    print("ok  mechanism: a part named twice in a row keeps its label")
    checks = make_checks.make(load(path))
    checks["in_frame"] = [{**checks["in_frame"][0], "frames": [st.first, st.last]}]
    assert any(x[0] == "FAIL" and x[1] == "20 framing" for x in run(path, checks)[0])
    print("ok  caught: mechanism: a part that must be whole and leaves the picture")
    refused("mechanism: steps of CLOSE that go back", folder, swap('(5, ["Drive"])', '(2, ["Drive"])'), rows, "CLOSE", "must go up")
    refused("mechanism: CLOSE without a list", folder, swap('(5, ["Drive"])', '(5, "Drive")'), rows, "CLOSE", "write")
    refused("mechanism: a chain on two sizes of teeth", folder, swap("teeth=16, pitch=0.063", "teeth=16, pitch=0.05"), rows, "same pitch")
    after = lambda line: swap("    st.move(\"Pedal\", ry", f"    {line}\n    st.move(\"Pedal\", ry")  # noqa: E731
    for line, word in (('st.spin("Crank", 3 * turns)', "'Crank'"), ('st.spin("Wheel", turns)', "'Wheel'"), ('st.move("Ring", ry=turns)', "'Ring'"), ('st.move("Ring", x=0.3)', "'Ring'")):
        refused(f"mechanism: {line} after the chain", folder, after(line), rows, "by itself", word)
    refused("mechanism: a chain and st.spin on one crank", folder, swap('    P.chain(', '    st.spin("Crank", turns)\n    P.chain('), rows, "take out your st.spin")
    belt = swap("P.gear(st, \"Ring\", \"Crank\", (0, -0.06, 0), teeth=32, pitch=0.063)", "P.pulley(st, \"Ring\", \"Crank\", (0, -0.12, 0), radius=0.32)")
    belt = belt.replace("P.gear(st, \"Sprocket\", \"Wheel\", (0, -0.06, 0), teeth=16, pitch=0.063)", "P.pulley(st, \"Sprocket\", \"Wheel\", (0, -0.12, 0), radius=0.16)")
    path = shot(folder, belt, rows, 4)
    found = [x for x in run(path, make_checks.make(load(path)))[0] if "no exact check" not in str(x)]
    print("ok  passes: mechanism: a belt on two pulleys" + (f"; warns: {found[:3]}" if found else ""))
    assert not any(x[0] == "FAIL" for x in found), found


def changing(folder, source):
    """The examples of changes.md, as an author copies them, in plain colours and with a ready material; and every wrong call is refused."""
    with open(os.path.join(HERE, "..", "references", "changes.md"), encoding="utf-8") as f:
        examples = re.findall(r"(?ms)^```python\n(.*?)^```", f.read())
    assert len(examples) == 3
    made = []
    for text in examples:
        new = re.sub(r'(?m)^(ARROWS|FREE) = .*$', r"\1 = []", source)
        for block, body in re.findall(r"(?ms)^# ([A-Z]+)\n(.*?)(?=^# [A-Z]+$|\Z)", text):
            new = re.sub(rf"(?ms)^(# CHANGE {block}: [^\n]*\n).*?^# END$", lambda m: m[1] + body + "# END", new, count=1)  # noqa: B023
        rows = [{"words": w, "check": "plain"} for w in re.findall(r'\("([^"]+)", (?:"|None)', new)]
        rows += [{"part": p, "words": p, "check": "plain"} for p in ("Flame", "Candle", "Apple", "Ice", "Water", "Berry") if f'", "{p}")' in new]
        made.append((new, rows))
    candle, apple, berry = made
    for new, rows in (candle, berry, apple, (apple[0].replace('"#5A3A1C"', '("rock", "#5A3A1C")').replace('"#7DB13F"', '("metal", "#7DB13F")'), apple[1])):
        for seconds in (3, 9):
            path = shot(folder, new, rows, seconds)
            st = load(path)
            found = run(path, make_checks.make(st))[0]
            assert not [x for x in found if "no exact check" not in str(x)], found
    turns = st.nodes["Apple"].turns
    ends = [f - st.first for f in st.changes[0]["frames"]]
    half = int(np.argmin(np.abs(turns[0]["share"] - 0.45)))
    got = spread.covered(st, "Apple", turns[0], [0, half, ends[1]])
    assert np.abs(np.array(got) - turns[0]["share"][[0, half, ends[1]]]).max() < 0.02, got
    top = st.nodes["Apple"].mesh.v
    early = spread.field(st.nodes["Apple"].mesh, top, turns[0])
    assert early[top[:, 2] > 1].mean() < early[top[:, 2] < 0.2].mean(), "a look that comes from the top starts there"
    scene, objs = to_blender.build(st)
    to_blender.prove(st, scene, objs)
    print("ok  changes: the three examples, with colours and with materials")
    path = shot(folder, *apple, 4)
    checks = make_checks.make(load(path))
    for e in checks["changed"]:  # planted: the scene does something else than was said
        e.update({"way": "larger"} if e["kind"] == "shape" else {"share": [0.5, 0.9]})
    found = [str(x) for x in run(path, checks)[0] if x[1] == "28 change" and x[0] == "FAIL"]
    assert any("is said to get larger" in x for x in found) and any("its new look covers 0% of it, but scene.py says 50%" in x for x in found), found
    for a, b, say in (('"#C9281E", n, share=(0, 0.9)', '"#7DB140", n, share=(0, 0.9)', "nearly alike"), ("share=(0, 0.35)", "share=(0, 0.03)", "too little to see"), ('start="top", a=0.1, b=0.9', 'start="top", a=0.1, b=0.2', "too quick")):
        assert a in apple[0], a
        path = shot(folder, apple[0].replace(a, b), apple[1], 4)
        found = run(path, make_checks.make(load(path)))[0]
        assert any(x[0] == "WARN" and x[1] == "28 change" and say in str(x) for x in found), (say, found)
    print("ok  caught: changes: another way or share than was said, too little, too quick, alike")
    for (new, rows), a, b, say in ((candle, 'n, "smaller"', 'n, "larger"', "is said to get larger"), (candle, "candle(0.7), n", "S.ball(0.3), n", "built of other faces"), (candle, "candle(0.7), n", "-0.5, n", "folds over itself"),
                                   (candle, '"larger", 0.1, 0.9', '"larger", 0.9, 0.1', "shares of the step"), (candle, 'X.reshape(st, "Pool", pool(0.8), n', 'X.reshape(st, "Pool", pool(0.8), n - 1', "still changing"),
                                   (candle, 'X.reshape(st, "Candle"', "X.reshape(st, NAME", "only carries other parts"), (apple, 'start="top"', 'start="up"', "start must be"), (apple, "share=(0, 0.9)", "share=(0, 90)", "share is how much"),
                                   (apple, '"#5A3A1C", n, share=(0, 0.35)', '"#C9281E", n, share=(0, 0.35)', "share must start with 0.9"), (apple, '"#C9281E"', '"#7DB13F"', "looks like"), (apple, '"#C9281E"', '"red"', "there is no 'red'"),
                                   (apple, "CYCLE = False", "CYCLE = True", "keeps its new shape or look")):
        assert a in new, a
        refused(f"changes: {say}", folder, new.replace(a, b, 1), rows, say)
    back = apple[0].replace("CYCLE = False", "CYCLE = True").replace('    X.turn_into(st, "Apple", "#5A3A1C", n, share=(0, 0.35), a=0.1, b=0.9)\n', '    X.turn_into(st, "Apple", "#C9281E", n, share=(0.9, 0), a=0.1, b=0.9)\n')
    back = re.sub(r'(?m)^    X\.reshape\(st, "Apple".*\n', "", back)
    assert len(load(shot(folder, back, apple[1], 4)).nodes["Apple"].turns) == 1, "the same look goes back"
    print("ok  changes: a look that goes back closes a cycle")
    first = candle[0].replace("CYCLE = False", "CYCLE = True").replace("pool(0.8), n", 'st.nodes["Pool"].mesh, n')
    first = first.replace('st.nodes["Pool"].mesh, n, "larger"', 'st.nodes["Pool"].mesh, n, "smaller"').replace('    X.reshape(st, "Pool", pool(0.55)', '    X.reshape(st, "Candle", candle(0.7), n, "smaller", 0.1, 0.9)\n    X.reshape(st, "Pool", pool(0.55)')
    first = re.sub(r'(?m)^    (lower = |st\.move\("(Wick|Flame)").*\n', "", first.replace('"Candle", candle(0.7), n, "smaller", 0.1, 0.9)\n    X.reshape(st, "Pool", st', '"Candle", st.nodes["Candle"].mesh, n, "larger", 0.1, 0.9)\n    X.reshape(st, "Pool", st'))
    load(shot(folder, first, candle[1], 4))
    print("ok  changes: the first shape comes back exactly")
    # planted: a part that shrinks away from what it carries, and nothing else moves; and a mesh that is turned half round
    loose = apple[0].replace("(p[:, 2] - 0.05) / 0.3, 0, 1)", "1, 1, 1)")
    path = shot(folder, loose, apple[1], 4)
    assert loose != apple[0] and any(x[1] == "17 one piece" for x in run(path, make_checks.make(load(path)))[0]), "a part that shrinks off its ground is not seen"
    turned = candle[0].replace("candle(0.7), n", "S.Mesh(candle(1.6).v * (-1, -1, 0.9), candle(1.6).f, candle(1.6).m), n")
    path = shot(folder, turned, candle[1], 4)
    assert turned != candle[0] and any(x[0] == "WARN" and x[1] == "28 change" and "on the way to its new shape" in str(x) for x in run(path, make_checks.make(load(path)))[0]), "a mesh that collapses half way"
    print("ok  caught: changes: loose after a change of shape, and a mesh that collapses on the way")
    box = shapes.box((0, 0, 0.6), (0.6, 0.5, 0.6), 0.05)
    room = (-0.7, -0.6, -0.1), (0.7, 0.6, 1.3)
    ways = {"cylinder": shapes.lathe([(0, 0), (0.4, 0), (0.4, 1), (0, 1)]), "cone": shapes.lathe([(0, 0), (0.4, 0), (0, 1)]), "crystal": shapes.lathe([(0, 0), (0.4, 0), (0.4, 0.8), (0, 1.2)], 6),
            "prism": shapes.prism([(0, 0), (1, 0), (1.2, 0.6), (0.4, 1)], 0.3), "tube": shapes.tube([(0, 0, 0), (0, 0, 1), (0.6, 0, 1.5)], 0.15), "ball": shapes.ball(0.5), "flat ball": shapes.ball(0.5, flat=-0.2),
            "limb": shapes.limb(1, 0.2, 0.15), "capsule": shapes.capsule_mesh(1, 0.2, 0.15), "block": shapes.block((1, 0.8, 0.6)), "strip": shapes.strip([(x, 0, 0.5 + 0.2 * np.sin(3 * x)) for x in np.linspace(-1, 1, 20)], 0.5),
            "skin": shapes.skin(box, *room, 0.05), "coarse skin": shapes.skin(box, *room, 0.2), "painted": shapes.painted(box, shapes.stripes(0.2), *room, 0.06), "join": shapes.join((shapes.ball(0.3), (0, 0, 0), 0), (shapes.ball(0.2), (1, 0, 0), 0))}
    for kind, m in ways.items():
        area, thin = np.linalg.norm(shapes._facing(m.v, m.f)[1], axis=1).sum() / 2, np.ptp(m.v, axis=0).min()
        for share, room in ((-0.001, 0.08), (-0.1, 0.35), (0.1, 0.35)):  # the surface times the distance; over a longer way it gets smaller or larger itself
            new = shapes.swell(m, share * thin)
            got = (shapes.volume(new.v, m.f) - shapes.volume(m.v, m.f)) / (share * thin * area)
            assert abs(got - 1) < room and not shapes.strays(m.v, new.v, share * thin), f"{kind} moved by {share} of its size: {got:.2f} of what was asked"
    assert shapes.strays(ways["ball"].v, ways["ball"].v * 0.5, 0.01), "a point that goes 25 times too far"
    print(f"ok  changes: {len(ways)} kinds of mesh move as far as asked")
    block = shapes.skin(shapes.box((0, 0, 0.6), (0.6, 0.5, 0.6), 0.05), (-0.7, -0.6, -0.1), (0.7, 0.6, 1.3), 0.05)
    small = shapes.swell(block, -0.2)
    assert shapes.folded(block.v, small.v, block.f) == 0 and abs(shapes.volume(small.v, small.f) / (0.8 * 0.6 * 0.8) - 1) < 0.05, "a block that is worn away on all sides"
    assert shapes.folded(block.v, shapes.rounded(block.v, (0, 0, 0.6), 0.55), block.f) < 0.005
    print("ok  changes: a block wears away without a fold")


def main():
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = names or ["parts", *sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(glob.escape(TEMPLATES), "*.py")))]
    with tempfile.TemporaryDirectory() as d:
        if "parts" in names:
            helpers()
            ready_parts(d)
        for name in [n for n in names if n != "parts"]:
            with open(os.path.join(TEMPLATES, name + ".py"), encoding="utf-8") as f:
                source = f.read()
            with open(os.path.join(TEMPLATES, name + ".facts.json"), encoding="utf-8") as f:
                rows = json.load(f)
            for seconds, size, fps in ((3, (1280, 720), 24), (9, (1920, 1080), 30), (4, (1080, 1080), 24)):
                path = shot(d, source, rows, seconds, size, fps)
                checks = make_checks.make(load(path))
                assert json.dumps(checks) == json.dumps(make_checks.make(load(path))), f"{name}: not the same twice"
                found, _, st = run(path, checks)
                assert not any(re.search(r"\.\d{10,}$", p) for p in [*st.paints, *st.nodes, st.colour("#FFFFFF", glow=0.05 * 3)]), "a name that crashes Blender"
                assert (st.size, st.fps) == (size, fps)
                assert fills(st) > 0.8, f"{name}: the things use only {fills(st):.0%} of the picture that they could"
                wrong = [x[1:] for x in found if "no exact check" not in str(x)]
                print(f"ok  {name}: {seconds} s a step, {size[0]}x{size[1]}, {fps} fps" + (f"; warns: {wrong[:3]}" if wrong else ""), flush=True)
                assert not any(x[0] == "FAIL" for x in found), name
            row = next(i for i, r in enumerate(rows) if r.get("check") != "plain")

            def change(**more):
                return [{**r, **more} if i == row else r for i, r in enumerate(rows)]
            refused(f"{name}: an unknown key", d, source, change(colour="red"), "colour", f"row {row + 1}")
            refused(f"{name}: a claim without a source", d, source, change(source=""), "source", f"row {row + 1}")
            refused(f"{name}: a claim passed off as a note", d, source, [*rows, {"shown": "simplified", "note": "Seen from above", "words": "9 km wide", "check": "note"}], "makes no claim")
            refused(f"{name}: words that no label says", d, source, [*rows, {"words": "Nobody says this", "check": "plain"}], "Nobody says this")
            refused(f"{name}: words on the screen without a row", d, source, [{k: v for k, v in r.items() if k != "words"} for r in rows if r.get("check") != "plain"], "no row of facts.json")
            refused(f"{name}: a step that names no part", d, re.sub(r"(?m)^STEPS = \[\(\"([^\"]*)\", (?:None|\[[^\]]*\])\)", r'STEPS = [("\1", "Nobody")', source, count=1), rows, "Nobody")
            refused(f"{name}: a line too short to show", d, source, rows, "lasts", seconds=1)
            refused(f"{name}: a picture higher than wide", d, source, rows, "at least as wide", size=(720, 1280))
            if name == "process":
                path = shot(d, source, rows, 4)
                checks = make_checks.make(load(path))
                checks["lively"] = [{"object": "Step2", "frames": [100, 101]}]  # nothing gets anywhere in one frame
                assert any("nothing but the camera" in str(x) for x in run(path, checks)[0])
                print("ok  warned: process: a step in which nothing moves")
                buried = source.replace('("Vapour cools and forms clouds", None)', '("Vapour cools and forms clouds", "Stone")').replace("def scenery(st, name):\n", 'def scenery(st, name):\n    st.part("Stone", S.ball(0.1), "#888888", name, (1.9, 0, 0.8))\n')
                refused("process: a label for a part inside another", d, buried, rows, "'Land' covers it", "leave a side of that open")
                refused("process: FREE of another scene", d, source.replace('FREE = ["Sun", "Cloud"]', 'FREE = ["Kite"]'), rows, "FREE names")
            if name == "sizes":
                arrivals(d, source, rows)
            if name == "mechanism":
                path = shot(d, re.sub(r"(?m)^PLACE, TURN, CLOSE = .*$", 'PLACE, TURN, CLOSE = "studio", (24, -20), None', source), rows, 4)
                assert abs(np.degrees(load(path).channels[re.search(r'(?m)^NAME.*?"(\w+)"', source)[1], "rz"][-1]) + 20) < 1e-6
                print("ok  mechanism: TURN = (24, -20) stays turned")
                buried = source.replace('["Driver.5", "KeyPin.5", "ShearLine"]', '"Stone"').replace('    st.part("Base"', '    st.part("Stone", S.ball(0.03), "#888888", name, (0, 0, 0.08))\n    st.part("Base"')
                refused("mechanism: a label for a part inside another", d, buried, rows, "covers it", "TURN = (24, -50)")
                crank_and_piston(d, source)
                pedals_and_chain(d, source)
                gear_train(d, source)
            if name == "process":
                changing(d, source)
            if name == "process":  # a part that is not named in FREE may not hang loose
                path = shot(d, source.replace('FREE = ["Sun", "Cloud"]', 'FREE = ["Sun"]'), rows, 4)
                found = run(path, make_checks.make(load(path)))[0]
                assert any(x[0] == "FAIL" and x[1] == "17 one piece" and "Cloud" in x[2] for x in found), found
                print("ok  caught: process: a loose part")
            if name == "turning":
                turning_swaps(d, source, rows)
            if name == "turning":  # what a line says must happen while it is spoken
                path = shot(d, source, rows, 4)
                checks = make_checks.make(load(path))
                assert sum(e["check"].get("kind") == "reaches" for e in checks["facts"] if isinstance(e["check"], dict)) == 3
                for old, new, word in (("full\")}", "blue\")}", "no event"), ("1.4)", "0.5)", "would hit"), ('"moon", 0.3', '"cheese", 0.3', "the look of"), ('"sun", 0.5)', '"#FFFFFF", 0.5)', "0 suns")):
                    assert old in source, old
                    refused(f"turning: {word}", d, source.replace(old, new), rows, word)
            if name in ("layers", "presenter", "exploded"):  # a line promises a change: a camera, a light or a talking character is none
                path = shot(d, source, rows, 4)
                with open(os.path.join(d, "voice.json"), encoding="utf-8") as f:
                    voice = json.load(f)
                with open(os.path.join(d, "voice.json"), "w", encoding="utf-8") as f:
                    json.dump({**voice, "changes": ["", "it changes"] + [""] * (len(voice["lines"]) - 2)}, f)
                got = [x for x in run(path, make_checks.make(load(path)))[0] if "nothing but the camera" in str(x)]
                assert len(got) == (name != "exploded") and all(x[0] == "WARN" and "it changes" in str(x) for x in got), (name, got)
                print(f"ok  {name}: a change that a line promises is " + ("missed" if got else "there"))
            if name in ("layers", "presenter"):
                dots_on_the_cut(name, d, source.replace("VIEWS = None", "VIEWS = [(1, \"wide\")]"), rows)
            if name in ("layers", "exploded", "presenter"):
                wet = re.sub(r'(?m)^(PARTS = .*?)"#\w{6}"', r'\1"water"', source)
                assert wet != source
                refused(f"{name}: water", d, wet, rows, '"water" works only in the templates process, mechanism and sizes')
            if name == "layers":  # a picture for each step, cut hard, or the author's own list
                path = shot(d, source, rows, 4)
                st = load(path)
                cuts = [st.step(n)[0] for n in (2, 3, 4)]
                assert [v[2] for v in st.views] == [1, *cuts] and make_checks.make(st)["cuts"]["frames"] == cuts, st.views
                way = np.linalg.norm(np.diff(st.path("Camera"), axis=0), axis=1)
                assert [k + 2 for k in np.flatnonzero(way > 0.02)] == cuts and way[[f - 2 for f in cuts]].min() > 0.3, "the camera must cut, not move"
                assert all(st.value(p, c, f - 1) < 1e-6 for f in cuts for p in ("Convection", "Radiative", "Core") for c in ("dim", "glow")), "light of the last step lingers after a cut"
                words = {n.name for n in st.nodes.values() if n.role == "label"}
                on = lambda frame: {n for n in words if st.value(n, "fade", frame - 1) < 1 and st.value(n, "sx", frame - 1) > 0.99}  # noqa: E731
                step = lambda frame: {n.split(".")[0] for n in on(frame) if n.startswith("Step")}  # noqa: E731
                assert all(on(f - 1) == on(f - 12) and [step(f - 1), step(f)] == [{f"Step{n}"}, {f"Step{n + 1}"}] for n, f in enumerate(cuts, 1)), "words must stay until the cut, and the next ones must be there after it"
                sides = {w["part"]: w["side"] for w in st.wanted if w["part"] != "Core"}
                assert set(sides.values()) == {"left", "right"} and "Core" in st.dots, f"one close view is the mirror of the next: {sides}"
                own = lambda new: source.replace("VIEWS = None", "VIEWS = " + new)  # noqa: E731
                st = load(shot(d, own('[(1, "wide"), (2, "close", "Convection"), (3, "wide")]'), rows, 4))
                assert [v[2] for v in st.views] == [1, *cuts[:2]] and [(w["part"], w["step"]) for w in st.wanted] == [("Convection", 2), ("Radiative", 3), ("Core", 4), ("Convection", 3)], st.wanted
                told = lambda *steps: re.sub(r"(?ms)^STEPS = .*?(?=^# END)", f"STEPS = {[('', *s) for s in steps]}\n", source)  # noqa: E731
                st = load(shot(d, told(("Convection", 4), ("Convection", 4), ("Convection", 4), ("Core", 4)), rows))
                assert st.cuts[1]["points"] is None and [st.cuts[n]["above"] for n in (2, 3, 4)] == [12, 38, 38], f"first the whole, then two lines about one layer in two pictures: {st.cuts}"
                closing = source.replace('("Fusion here powers the Sun", "Core")]', '("Fusion here powers the Sun", "Core"), ("", None)]')
                for last in (1.3, 1.6, 2.0, 4):  # the last picture names all again, however short it is
                    path = shot(d, closing, rows, [4, 4, 4, 4, last - 0.25])  # a step begins 6 frames before its line
                    st = load(path)
                    a, b = st.step(5)
                    assert b - a + 1 == round(24 * last), (last, a, b)
                    found = run(path, make_checks.make(st))[0]
                    assert not any(x[0] == "FAIL" or x[1] == "21 labels" for x in found), (last, found)
                long = [{**r, "words": "The hot core of it all"} if r.get("part") == "Core" else r for r in rows]
                refused("layers: a last picture too short for its labels", d, closing, long, "step 5 shows", "give them 2.", "s or more", seconds=[4, 4, 4, 4, 1.05])
                small = [{**r, "number": {70: 55, 25: 12}.get(r["number"], r["number"])} if "number" in r else r for r in rows]
                path = shot(d, source, small, 4, (1080, 1080))
                assert not any(x[0] == "FAIL" for x in run(path, make_checks.make(load(path)))[0]), "a small core: the camera stands inside the outer layers"
                for shape in ("lambda s: S.ellipsoid((0, 0, 0.5 * (1 - s)), (0.75 * s, 0.75 * s, s)), (0.75, 0.75, 1)", "lambda s: S.ellipsoid((0, -0.45 * (1 - s), 0.1 * (1 - s)), (s, s, s)), (1, 1, 1)",
                              "None, (0.15, 0.15, 1)", "None, (1, 0.3, 1)", "None, (1, 1, 0.1)", "lambda s: S.cylinder((0, 0, 0), 0.25 * s, s, 'X'), (1, 0.25, 0.25)"):
                    for new in ("None", '[(1, "wide")]'):
                        path = shot(d, re.sub(r"(?m)^SHAPE, HALF = [^#\n]*", f"SHAPE, HALF = {shape}  ", own(new)), rows, 4)
                        found = run(path, make_checks.make(load(path)))[0]
                        assert not any(x[0] == "FAIL" or "hides that spot" in str(x) for x in found), (shape, new, found)
                deep = re.sub(r"(?m)^SHAPE, HALF = [^#\n]*", "SHAPE, HALF = lambda s: S.ellipsoid((0, 0, -0.9 * (1 - s)), (s, s, s)), (1, 1, 1)  ", source)
                refused("layers: an inner part that the opening does not reach", d, deep, [{**r, "number": {70: 40}.get(r["number"], r["number"])} if "number" in r else r for r in rows], "never sees")
                print("ok  layers: a short last picture, a small core, and bodies that are thin or not in the middle")
                st = load(shot(d, own('[(1, "wide")]').replace("\noutside = None\n", '\ndef outside(st, body, opening):\n    st.dot("Convection", (0.1, 0.9, 0.2))\n'), rows, 4))
                at = [np.asarray(p.points_at[1], float).reshape(-1, 3) for p in st.nodes.values() if hasattr(p, "points_at") and p.points_at[0] == "Convection"]
                assert at and np.allclose(at[0], (0.1, 0.9, 0.2)), f"a dot that the author placed must stay there, even where nobody sees it: {at}"
                behind_the_camera()
                st = load(shot(d, own('(1, "wide")'), rows, 4))
                assert len(st.views) == 1 and np.abs(np.diff(st.path("Camera"), axis=0)).max() < 0.1
                refused("layers: a close view of another layer than its steps name", d, own('[(1, "wide"), (2, "close", "Convection")]'), [{**r, "number": 95} if r.get("number") == 70 else r for r in rows], "out of the picture", "VIEWS")
                for new, say in (('[(1, "near", "Core")]', "write a list"), ('[(1, "close", "Kernel")]', "write a list"), ('"wide"', "write a list"), ('[(1, "wide"), (9, "close", "Core")]', "does not fit"),
                                 ('[(1, "wide"), (2, "close", "Core"), (2, "wide")]', "each step once"), ('[(1, "wide"), (3, "wide")]', "the same picture"), ('[(2, "wide")]', "does not fit"), ('[(1, "close", "Core")]', "at least once")):
                    refused(f"layers: VIEWS = {new}", d, own(new), rows, "VIEWS: ", say)
                print("ok  layers: cuts to a picture for each step, or to VIEWS")
            real = {"process": (('"#7DBB62", name, rough=0.85', '("rock", "#7A8A52"), name'), ('"#8A5A3C", name', '("rock", "#8A5A3C"), name'), ('"#FFC93C", name, (-2.9, 0.8, 3.0), glow=1.2', '"molten", name, (-2.9, 0.8, 3.0)'),
                                ('st.colour("#1F6FC4")', 'st.colour("water")')),
                    "mechanism": (('GREY, GOLD, RED, BLUE, STEEL, TEAL, WOOD = "#8E9BB3"', 'GREY, GOLD, RED, BLUE, STEEL, TEAL, WOOD = "metal"'),), "sizes": (('"#C9CCD6")', '("paste", "#C9CCD6"))'),)}.get(name, ())
            if real:  # one ready material anywhere turns on the look real, and each part has the grain of its own size
                path = shot(d, source, rows, 4)
                assert load(path).look == "round"
                new = source
                for a, b in real:
                    assert a in new, a
                    new = new.replace(a, b)
                st = load(shot(d, new, rows, 4))
                assert st.look == "real" and ("Studio" not in st.paints or st.paints["Studio"]["base"] == "#4C5364")
                found = run(path, make_checks.make(st))[0]
                assert not any(x[0] == "FAIL" or x[1] in ("20 framing", "21 labels") for x in found), found
                if name == "mechanism":  # the words of one label may not stand on the line of another
                    for seconds in (2.5, 4, 5, 6, None):
                        path = shot(d, new, rows, seconds)
                        crossing = [x for x in run(path, make_checks.make(load(path)))[0] if "across the words" in str(x)]
                        assert not crossing, (seconds, crossing)
                    st = load(shot(d, new, rows, 4))
                    a, b = (next(n for n in st.nodes if re.fullmatch(rf"L\d+\.{p}", n)) for p in ("KeyPin.5", "ShearLine"))
                    i = (st.step(2)[0] + st.step(2)[1]) // 2 - st.first
                    middle = lambda n: st.verts(n, i).mean(axis=0)  # noqa: E731
                    eye, tip = st.world("Camera", i), st.world("KeyPin.5", i)[:3, 3]
                    to = (np.linalg.inv(eye) @ [*(middle(a) + 0.5 * (tip - middle(a))), 1])[:3]  # half way along the line, as far from the camera as the words
                    to, now = to * (np.linalg.inv(eye) @ [*middle(b), 1])[2] / to[2], (np.linalg.inv(eye) @ [*middle(b), 1])[:3]
                    st.nodes[b].rest["x"] += to[0] - now[0]
                    st.nodes[b].rest["y"] += to[1] - now[1]
                    st._cache.clear()
                    assert any("across the words" in str(x) for x in audit.judge(st, make_checks.make(load(path)))), "a line through words is not seen"
                if name == "process":
                    scene, objs = to_blender.build(st)
                    to_blender.prove(st, scene, objs)
                    for part in ("Land", "Trunk.0", "Rain0.1"):
                        reach = np.ptp(st.nodes[part].mesh.v, axis=0).max() / 2
                        assert abs(objs[part]["grain"] * reach - 1) < 1e-6 and 0 < objs[part]["deep"] < 5, (part, objs[part]["deep"])
                    assert len({tuple(objs[f"Trunk.{k}"]["spot"]) for k in range(4)}) == 4, "parts that are alike look like copies"
                    scene.frame_set(25)
                    assert abs(objs["Sun"].color[2] - 1) < 1e-6 and objs["Land"].color[2] == 0, "molten material reads the seconds from its colour"
                    nodes = objs["Sun"].data.materials[0].node_tree.nodes
                    assert not any(n.outputs["Location"].links for n in nodes if n.type == "OBJECT_INFO"), "a molten part that moves would flicker"
                old, _ = real[0]
                for bad, say in (('"map.png"', "only the outside of layers"), ('"wood"', "there is no 'wood'")):
                    refused(f"{name}: material {bad}", d, source.replace(re.search(r'"#\w{6}"', old)[0], bad), rows, "material: ", say)
                if name == "process":
                    pipe = source.replace('    X.flow(st, "Run"', '    X.wire(st, "Pipe", NAME, [(-1, -0.9, 0.5), (1, -0.9, 0.5)], 0.05, beads="water")\n    X.flow(st, "Run"')
                    st = load(shot(d, pipe, rows, 4))
                    assert pipe != source and st.look == "real" and st.paints[st.nodes["Pipe.bead.1"].paint[0]]["matter"] == "water", "a ready thing sets glow by itself"
                    load(shot(d, source.replace('"#7DBB62", name, rough=0.85', '["#7DBB62", "rock"], name, rough=0.85'), rows, 4))  # rough= works on the plain one of the two
                    refused("process: glow beside a material", d, source.replace('"#FFC93C", name', '"molten", name'), rows, "material: ", "third value")
                    refused("process: clear as in exploded", d, source.replace('"#FFFFFF", name, (-1.7', '("#FFFFFF", 0.25), name, (-1.7'), rows, "shell=0.25")
                print(f"ok  {name}: a ready material turns on the look real")
            if name == "exploded":
                assert load(shot(d, source, rows, 4)).look == "round", "something clear is no ready material"
                metal = source.replace('cells, "#24408E"', 'cells, ("metal", "#24408E")')
                assert metal != source
                st = load(shot(d, metal.replace("S.block((0.15, 0.15, 0.012), 0.005, 1), (0.17 * i, 0.17 * j, 0)", "S.block((150, 150, 12), 5, 1), (170 * i, 170 * j, 0)")
                               .replace("S.block((1.1, 0.76, 0.02), 0.008)", "S.block((1100, 760, 20), 8)").replace("S.block((1.08, 0.74, 0.012), 0.005)", "S.block((1080, 740, 12), 5)")
                               .replace("S.block((1.1, 0.76, 0.03), 0.01)", "S.block((1100, 760, 30), 10)"), rows, 4))
                assert st.look == "real" and st.paints[st.nodes["Cells"].paint[0]]["matter"] == "metal" and st.paints[st.nodes["Glass"].paint[0]]["shell"] == 0.25
                assert 0.9 < np.abs(st.nodes["Glass"].mesh.v[:, 0]).max() < 1.1, "a material has the same grain whatever units the author draws in"
                found = run(os.path.join(d, "scene.py"), make_checks.make(st))[0]
                assert not any(x[0] == "FAIL" or x[1] in ("20 framing", "21 labels") for x in found), found
                assert load(shot(d, source.replace('("#CDEBF7", 0.3)', '["#CDEBF7", 0.3]'), rows, 4)).look == "round", "a list is as good as round brackets"
                two = 'S.recolour(cells, lambda p: p[:, 0]), ["#24408E", "%s"]'
                assert 'cells, "#24408E"' in source and load(shot(d, source.replace('cells, "#24408E"', two % "#E8483F"), rows, 4)).look == "round", "two plain colours are no material"
                assert load(shot(d, source.replace('cells, "#24408E"', two % "metal"), rows, 4)).look == "real"
                refused("exploded: a picture", d, source.replace('"#24408E"', '"map.png"'), rows, "material: ", "takes no picture")
                refused("exploded: material wood", d, source.replace('"#24408E"', '"wood"'), rows, "material: ", "there is no 'wood'")
                print("ok  exploded: a ready material turns on the look real")
            if name == "layers":  # small layers at the end, and nothing is wrong
                path = shot(d, source, [{**r, "number": {70: 28, 25: 12}.get(r["number"], r["number"])} if "number" in r else r for r in rows], 4)
                checks = make_checks.make(load(path))
                found = run(path, checks)[0]
                assert not any(x[0] == "FAIL" or x[1] in ("20 framing", "21 labels") for x in found), found
                print("ok  layers: small layers")
                look = lambda new: re.sub(r"(?m)^PARTS = .*$", "PARTS = " + new, source)  # noqa: E731
                st = load(shot(d, look('[("Convection", ("rock", "#8E3A22"), ("metal", "#D9A050")), ("Radiative", "molten"), ("Core", ("metal", "#FFE9BE", 0.9))]'), rows, 4))
                used = {st.paints[k]["matter"] for n in st.nodes.values() for k in n.paint}
                assert st.look == "real" and {"rock", "molten", "metal"} <= used and st.lamps, (st.look, used)
                assert matter.CLOCK * 7 * LONGEST < 1e-3, "molten metal drifts out of its place in a long shot"  # 7 steps, as plan-3d allows
                eye, starts = st.path("Camera"), [st.step(n)[0] - 1 for n in sorted(st.cuts)] + [len(st.frames)]
                for a, b in zip(starts, starts[1:]):  # every picture moves in and to the right, evenly, and never turns back at a cut
                    way = np.diff(eye[a:b], axis=0)
                    right, back = st.world("Camera", a)[:3, 0], st.world("Camera", a)[:3, 2]
                    assert (way @ right > 0).all() and (way @ back < 0).all(), f"the camera turns back within frames {a} to {b}"
                    pace = np.linalg.norm(way, axis=1)
                    assert pace.max() < 1.25 * pace.min(), f"the camera is not steady: {pace.min():.5f} to {pace.max():.5f}"
                torn = st.nodes["Convection"].torn
                assert torn.min() == 0 and torn.max() > 0.5, "the relief must end at the edges of its layer"
                labels = {n.name for n in st.nodes.values() if n.role == "label"}
                assert not [c for c in st.channels if c[1] in ("glow", "dim") and c[0] not in labels], "a colour that changes makes each picture slow"
                assert not any(x[0] == "FAIL" for x in run(os.path.join(d, "scene.py"), make_checks.make(st))[0])
                assert all(st.nodes[n + ".edge"].text == st.nodes[n + ".text"].text and st.nodes[n].unseen and n + ".disc" not in st.nodes for n in ("Step1", "Step2")), "in space the letters stand open"
                assert all(np.isfinite(p.mesh.v).all() for p in st.nodes.values() if p.mesh is not None), "a part without a size"
                long = shot(d, open(os.path.join(d, "scene.py")).read(), rows, [4, 9, 4, 4])
                spoken = json.load(open(path := os.path.join(d, "voice.json")))
                a, b, quiet = 4 * st.fps + 1, 13 * st.fps, round(st.fps * 0.4)
                for at, share, want in ((0.5, 1, 1), (0.1, 1, 0), (0.5, 0.5, 0)):  # a pause in the middle, one at the start, one that is too short
                    spoken["mouth"] = [0.5] * spoken["frames"]
                    f0 = a + round(at * (b - a))
                    spoken["mouth"][f0 - 1:f0 - 1 + round(quiet * share)] = [0.0] * round(quiet * share)
                    json.dump(spoken, open(path, "w"))
                    two = load(long)
                    assert len(two.halves) == want, (at, share, two.halves)
                    if want:
                        assert f0 <= two.halves[2.5] < f0 + quiet and make_checks.make(two)["cuts"]["frames"][1] == two.halves[2.5], "the cut lies in the pause"
                        found = run(long, make_checks.make(two))[0]
                        assert not any(x[0] == "FAIL" or x[1] in ("20 framing", "21 labels") for x in found), found
                said = lambda s, at: json.dump({**s, "mouth": [0.0 if at < i / s["fps"] < at + 0.5 else 0.5 for i in range(s["frames"])]}, open(path, "w"))  # noqa: E731
                real = look('[("Convection", "rock"), ("Radiative", "molten"), ("Core", "metal")]')
                ends = shot(d, re.sub(r"(?ms)^STEPS = .*?^# END", 'STEPS = [("Inside the Sun", None), ("Fusion here powers the Sun", "Core"), ("Hot gas rises and sinks here", "Convection")]\n# END', real), rows, [4, 4, 9])
                said(json.load(open(path)), 12)
                last = load(ends)
                assert list(last.halves) == [3.5] and len(last.views) == 4, ("the last line gets a second picture too", last.halves)
                wordy = shot(d, real, rows, [4, 9, 4, 4])
                said(json.load(open(path)), 8.5)
                cut = load(wordy).halves[2.5]
                spoken = json.load(open(path))
                for when, want in ((1.0, 1), (-0.3, 1), (-3.5, 2)):  # the name of the layer is spoken after the cut, right before it, and early
                    json.dump({**spoken, "cues": {"convection zone": cut + round(when * spoken["fps"])}}, open(path, "w"))
                    st = load(wordy)
                    seen = [(w["f0"], w["f1"]) for w in st.wanted if w["part"] == "Convection" and w["f0"] < st.step(3)[0]]
                    assert len(seen) == want and seen[-1][0] >= cut and all(f1 - f0 >= 1.4 * st.fps and (f1 < cut or f0 >= cut) for f0, f1 in seen), ("a label that comes too late for the first picture comes with the second", when, cut, seen)
                    assert not any(x[0] == "FAIL" for x in run(wordy, make_checks.make(st))[0]), when
                five = shot(d, real, [{**r, "words": ["Hot gas rises up here", *r["words"][1:]]} if r.get("part") == "Convection" else r for r in rows], [4, 7.05, 4, 4])
                said(json.load(open(path)), 4 + 1.28)
                st = load(five)
                seen = [w["f0"] >= st.halves[2.5] for w in st.wanted if w["part"] == "Convection" and w["f0"] < st.step(3)[0]]
                assert seen == [True], ("five words, no cue and an early pause: too short before the cut", st.halves, seen)
                far = lambda s: max(np.linalg.norm(np.asarray(p.points_at[1], float).reshape(-1, 3)[0]) for p in s.nodes.values() if hasattr(p, "points_at") and p.points_at[0] == "Radiative")  # noqa: E731
                lit, plain = far(load(shot(d, real, rows, 4))), far(load(shot(d, source, rows, 4)))
                assert lit > plain + 0.05, f"on the shaded left wall the dot stands near the rim, where the light reaches: {lit:.2f}, not {plain:.2f}"
                boxed = load(shot(d, look('[("Convection", "rock"), ("Radiative", "molten"), ("Core", "metal")]').replace('PLACE = "space"', 'PLACE = "studio"'), rows, 13))
                assert "Step1.edge" in boxed.nodes and "Step1.disc" not in boxed.nodes and boxed.nodes["Step1"].unseen and boxed.paints["Label.ink"]["base"] == "#FFFFFF", "in the dark studio the letters stand open and white"
                found = run(os.path.join(d, "scene.py"), make_checks.make(boxed))[0]
                assert not any("real materials" in str(x) or x[1] == "20 framing" for x in found), ("the studio is ready, and a long slow turn is no slant", found)
                assert "Step1.shade" not in boxed.nodes and any(n.endswith(".shade") for n in boxed.nodes), [n for n in boxed.nodes if n.endswith(".shade")]
                for place, ink in (("outdoors", "#10172B"), ("indoors", "#10172B"), ("underwater", "#FFFFFF")):
                    st = load(shot(d, look('[("Convection", "paste"), ("Radiative", "gel"), ("Core", "metal")]').replace('PLACE = "space"', f'PLACE = "{place}"'), rows, 4))
                    assert st.look == "real" and st.paints["Label.ink"]["base"] == ink, (place, st.paints["Label.ink"]["base"])
                    found = run(os.path.join(d, "scene.py"), make_checks.make(st))[0]
                    assert not any(x[0] == "FAIL" and x[1] == "21 labels" for x in found), place
                    assert [x[0] for x in found if "real materials" in str(x)] == ["WARN"], place
                assert st.nodes["Convection"].torn.max() > 0.5, "paste has a relief too"
                pin = load(shot(d, re.sub(r"(?m)^SHAPE, HALF = [^#\n]*", "SHAPE, HALF = lambda s: S.cylinder((0, 0, 0), 0.46 * s, 0.86 + 0.14 * s, 'Z'), (0.46, 0.46, 1.0)  ", look('[("Convection", "metal"), ("Radiative", "gel"), ("Core", "metal")]')), [{**r, "number": 15} if r.get("part") == "Core" else r for r in rows], 4))
                spots = [np.asarray(p.points_at[1], float).reshape(-1, 3)[0][2] for p in pin.nodes.values() if hasattr(p, "points_at") and p.points_at[0] == "Core"]
                top = pin.nodes["Core"].mesh.v[:, 2].max()
                assert spots and all(0.25 * top < z < 0.75 * top for z in spots), f"a pin is pointed at in its middle: {spots} of {top}"
                for words, there in (("Convection zone not to scale", [1, 0, 0]), ("Model, not to scale", [1, 1, 1]), ("Sun not to scale", [1, 1, 1])):  # in the close views of Convection, Radiative and Core
                    st = load(shot(d, source, [*rows, {"shown": "not to scale", "note": "a test", "words": words, "check": "note"}], 4))
                    assert [int(st.value("Note", "fade", st.step(n)[k] - 1) < 0.5) for n in (2, 3, 4) for k in (0, 1)] == [t for t in there for _ in (0, 1)] and st.value("Note", "fade", 0) < 0.5, words
                assert load(shot(d, source, rows, 4)).look == "round"
                for core in (5, 12, 25):  # rock comes forward as a whole: never so far that it hides what lies under it, and the words stay before it
                    small = load(shot(d, look('[("Convection", "#8A5A44"), ("Radiative", "rock"), ("Core", "metal")]'), [{**r, "number": core} if r.get("part") == "Core" else r for r in rows], 4))
                    lift = small.paints[small.nodes["Radiative"].paint[0]]["relief"] * 0.116  # the most that was measured, for a whole relief
                    assert 0 < lift < 0.4 * core / 100, (core, lift)
                    i = small.last - small.first
                    near = audit.project(small, small.verts("Core", i), i)[1].min()
                    assert near > X.DEPTH, f"a core of {core}% comes before its words: {near:.3f} m from the camera"
                with open(os.path.join(d, "page.png"), "w") as f:
                    f.write("<html>")
                for new, say in (("wood", "there is no 'wood'"), ("sun.png", "no picture 'sun.png'"), ("page.png", "holds no PNG"), ("sun.webp", "must be a .png"), ("../sun.png", "beside scene.py"), ("/sun.png", "beside scene.py")):
                    refused(f"layers: material {new}", d, look(f'[("Convection", "{new}"), ("Radiative", "#FFB52E"), ("Core", "#FFF3B0")]'), rows, "material: ", say)
                refused("layers: too much glow", d, look('[("Convection", ("rock", "#8E3A22", 9)), ("Radiative", "#FFB52E"), ("Core", "#FFF3B0")]'), rows, "material: ", "0 to 2")
                refused("layers: a glow as text", d, look('[("Convection", ("rock", "#8E3A22", "1")), ("Radiative", "#FFB52E"), ("Core", "#FFF3B0")]'), rows, "material: ", "0 to 2")
                for bad in ("None", "3", "()", "'#GGGGGG'"):
                    refused(f"layers: colour {bad}", d, look(f'[("Convection", {bad}), ("Radiative", "rock"), ("Core", "#FFF3B0")]'), rows, "#E8483F", "not ")
                st = load(shot(d, look('[("Convection", ["rock", "#00FF00"]), ("Radiative", "#FFB52E"), ("Core", "#FFF3B0")]'), rows, 4))
                assert st.look == "real" and [st.paints[k]["base"] for k in st.nodes["Convection"].paint] == ["#00FF00"], "a list is as good as round brackets"
                st = load(shot(d, source, rows, 4))
                for new in ("rock", "sun.png"):
                    try:
                        st.part("Other", shapes.ball(1), new)
                        raise AssertionError(f"{new} was taken in the look round")
                    except ValueError as e:
                        assert "only when PARTS names a material" in str(e), e
                print("ok  layers: ready materials turn on the look real")
            refused(f"{name}: a marked name that is gone", d, re.sub(r"(?m)^(PLACE|EVENTS)\b.*\n", "", source), rows, "not defined")
    print("templates selftest: every template builds at every length and size")
    return 0


if __name__ == "__main__":
    sys.exit(main())

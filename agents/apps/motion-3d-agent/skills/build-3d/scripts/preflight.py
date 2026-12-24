#!/usr/bin/env python3
"""Check a scene before anything is built in Blender: build faults, then every rule of check-3d, in seconds.

Usage: <blender> -b --factory-startup --python-exit-code 3 -P preflight.py -- scene.py checks.json
       <blender> -b --factory-startup --python-exit-code 3 -P preflight.py -- --selftest
It runs scene.py, so it runs where scene code may run: references/stack.md. It does not use the engine.
scene.py defines build(mute) -> Stage. Exit 0: nothing broke. 1: a rule broke. 2: bad input.
Solids whose boxes overlap are listed, not judged: only read_scene.py can measure those pairs.
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "check-3d", "scripts")]
import advice  # noqa: E402
import audit  # noqa: E402
import check  # noqa: E402
import meshes  # noqa: E402
from physics import SECTIONS, BadInput, report  # noqa: E402
from stage import Stage  # noqa: E402


def load(path, mute=False):
    spec = importlib.util.spec_from_file_location("scene", path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(m)
    st = m.build(mute) if hasattr(m, "build") else None
    if not isinstance(st, Stage):
        raise ValueError("scene.py must define build(mute) and return the stage")
    return st


def sample(st, checks):
    """The Stage in the format of read_scene.py, and the pairs whose boxes overlap."""
    names, pairs, nests = check.needed(checks)
    measure = meshes.watcher(2 * checks["tolerance"]["metres"])
    for n in names:
        if n not in st.nodes:
            raise BadInput(f"checks: {n!r} is not in the scene.{advice.near(n, st.nodes)}")
    frames, close = {}, {}
    for i, f in enumerate(st.frames):
        mesh = {}
        for n in names:
            v = st.family_verts(n, i)
            lo, hi = v.min(axis=0), v.max(axis=0)
            mesh[n] = {"low": float(lo[2]), "centre": v.mean(axis=0).tolist(), "box": [lo.tolist(), hi.tolist()]}
        for a, b in pairs:
            if all(mesh[a]["box"][1][k] > mesh[b]["box"][0][k] and mesh[b]["box"][1][k] > mesh[a]["box"][0][k] for k in range(3)):
                close.setdefault((a, b), int(f))
        frames[str(f)] = {
            "pose": {n: st.world(n, i).ravel().tolist() for n in st.nodes},
            "keys": {f"{n.name}#{k}": float(st.value(n.name, "#" + k, i)) for n in st.nodes.values() for k in n.keys},
            "show": {n: 1 - float(st.value(n, "fade", i)) for n in st.nodes}, "mesh": mesh,
            "held": [{"inner": a, "outer": b, **measure((a, b), st.family_verts(a, i), st.world(b, i), st.family_verts(b, i), st.family_tris(b))} for a, b in nests],
            "pairs": [{"a": a, "b": b, "crossings": 0, "inside": None} for a, b in pairs]}
    words = {n: st.nodes[n + ".text"].text for n, p in st.nodes.items() if p.role == "label" and n + ".text" in st.nodes}
    return {"frames": frames, "labels": words}, close


def run(path, checks):
    st = load(path)
    if list(checks["frames"]) != [st.first, st.last]:
        raise BadInput(f"checks: frames {checks['frames']}, but the scene has {[st.first, st.last]}")
    samples, close = sample(st, checks)
    muted = sample(load(path, True), checks)[0] if checks["talking"] else None
    return audit.judge(st, checks) + check.judge(checks, samples, muted), close, st


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if argv == ["--selftest"]:
        return selftest()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("scene")
    ap.add_argument("checks")
    a = ap.parse_args(argv)
    try:
        with open(a.checks, encoding="utf-8") as f:
            checks = json.load(f)
        found, close, st = run(a.scene, checks)
    except BadInput as e:
        print("\n".join(advice.error(str(e))))
        return 2
    except Exception as e:  # whatever scene.py did wrong, the answer is a line and a change, not a traceback
        print("\n".join(advice.scene_error(e, a.scene)))
        return 3
    print(f"SCENE frames {st.first}-{st.last}, {st.fps} fps, {st.size[0]}x{st.size[1]}")
    for (x, y), f in close.items():
        print(f"MEASURE 8 passing through: {x} and {y} come close at frame {f}: read_scene.py must decide")
    print("\n".join(report(found, checks)) or "PASS: no exact rule broke")
    return 1 if any(x[0] == "FAIL" for x in found) else 0


# --- selftest: a small scene, then one planted build fault at a time ---
EMPTY = {"tolerance": {"metres": 0.002, "degrees": 1.0}, **{k: [] for k in SECTIONS}}


def moving_scene():
    """One of everything in the motion library, and the declarations it must satisfy."""
    import motion as M
    import shapes as S
    st = Stage(1, 150)
    f = st.frames
    st.paint("P", "#E8483F")
    st.add("Walker")
    g = M.gait(f, 24, 1.6, 0.8, 0.6, M.WALK, f0=5)
    st.move("Walker", x=g["body"])
    st.add("Torso", S.ball(0.2), "P", "Walker", (0, 0, 0.7))
    for side, y in (("L", 0.1), ("R", -0.1)):
        x, up = g["feet"][side]
        st.add(f"Foot.{side}", S.block((0.2, 0.1, 0.06)), "P", None, (0, y, 0.03))
        st.move(f"Foot.{side}", x=x, z=0.03 + up)
    st.add("Shin", S.limb(0.3, 0.06, 0.05), "P", "Torso", (0, 0, -0.1))
    st.move("Shin", ry=0.9 * g["going"])
    path, yaw, _ = M.along([(0, 3), (2, 3.3), (4, 3)], M.drive(f, 10, 120, 3.0))
    st.add("Car", at=(0, 0, 0.2))
    st.move("Car", x=path[:, 0], y=path[:, 1], rz=yaw)
    st.add("Wheel", S.lathe([(0, -.05), (.2, -.05), (.2, .05), (0, .05)], 24, "Y"), "P", "Car", (0.5, -0.3, 0))
    st.move("Wheel", ry=M.roll(st.path("Wheel"), yaw, 0.2))
    z, hit = M.fall(f, 24, 10, 1.5)
    st.add("Ball", at=(-2, 0, 0))
    size = M.squash(f, hit)
    st.add("Ball.skin", S.mesh(S.ball(0.2).v + (0, 0, 0.2), S.ball(0.2).f), "P", "Ball")
    st.move("Ball", z=z, sz=np.where(f >= hit, size, 1), sx=np.where(f >= hit, M.keep_volume(size), 1), sy=np.where(f >= hit, M.keep_volume(size), 1))
    st.add("Arm", at=(3, 0, 1))
    st.add("Hand", S.ball(0.08), "P", "Arm", (0, 0, -0.5))
    st.move("Arm", ry=M.act(f, 60, 90, 0, -1.2), rz=M.track(f, (95, 0), (115, 0.8)))
    st.add("Apple", S.ball(0.06), "P", None, tuple(st.world("Hand", 0)[:3, 3]))
    st.carry("Apple", "Hand", 55, 118)
    checks = {"frames": [1, 150], **EMPTY, "vehicles": [{"object": "Car", "forward": "+X"}],
              "wheels": [{"wheel": "Wheel", "vehicle": "Car", "axle": "Y", "radius": 0.2}],
              "falling": [{"object": "Ball", "frames": [10, hit], "lands_at": 0.0}],
              "attached": [{"part": "Apple", "carrier": "Hand", "frames": [55, 118]}],
              "support": [{"object": "Ball", "on": "thrown", "frames": [10, hit - 1]}, {"object": "Ball", "on": "hangs", "why": "held before the drop", "frames": [1, 9]},
                          {"object": "Ball", "on": 0.0, "frames": [hit, 150]}],
              "feet": [{"feet": ["Foot.L", "Foot.R"], "gait": "walk"}], "soft": [{"object": "Ball"}],
              "joints": [{"joint": "Shin", "on": "Torso", "axis": "Y", "degrees": [0, 140]}]}
    return st, checks


def moving():
    st, checks = moving_scene()
    import shapes as S
    st.add("Mouth", S.block((0.1, 0.1, 0.1)), "P", "Torso", (0, -3, 0), patch=True, keys={"open": S.block((0.1, 9, 9)).v})
    shut = np.array(st.fit(["Walker"]))
    st.talk([("Mouth", "open")], 1.0)
    assert np.allclose(shut, st.fit(["Walker"])), "a talking mouth moves the camera"
    found = check.judge(checks, sample(st, checks)[0])
    assert not found, report(found)
    for name, m in {"strip": S.strip([(0, 0, 1), (1, 0, 2), (2, 0, 1)], 0.3), "prism": S.prism([(-1, -1), (1, -1), (0, 1)], 0.1), "tube": S.tube([(0, 0, 0), (1, 0, 0), (1, 1, 0)], 0.05, head=0.2),
                    "capsule": S.capsule_mesh(0.5, 0.1, 0.08), "limb": S.limb(0.5, 0.1, 0.08), "block": S.block((1, 1, 1)), "ball": S.ball(0.5, flat=0.4)}.items():
        way = [e for q in m.f for e in zip(q, q[1:] + q[:1])]
        assert len(way) == len(set(way)) and {(b, a) for a, b in way} == set(way), f"{name}: open, or a face is turned over"
    print("ok  the motion library passes: walk, joint, car on a curve, fall, squash, carry")


def selftest():
    moving()
    import shapes as S
    from explain import arrow, label, to_scale
    from stage import rotation

    def scene(plant=""):
        st = Stage(1, 72)
        for n, c in (("Red", "#E8483F"), ("Cream", "#FFF1D0")):
            st.paint(n, c)
        st.ground("Cream")
        body = S.ball(0.4)
        if plant == "hole":
            body = S.mesh(body.v, body.f[5:])
        if plant == "inside out":
            body = S.mesh(body.v, [q[::-1] for q in body.f])
        if plant == "faces turned over":
            body = S.mesh(body.v, [q[::-1] if i % 3 == 0 else q for i, q in enumerate(body.f)])
        if plant == "extra face":
            body = S.mesh(body.v, body.f + [body.f[99]])
        st.add("Hero", body, "Red", at=(0, 0, 0.4))
        for s, side in ((1, "L"), (-1, "R")):
            y = s * (0.42 if plant != "lopsided" or s > 0 else 0.36)
            st.add(f"Hero.arm.{side}", S.ball(0.1), "Cream", "Hero", at=(0, y, 0))
        st.add("Hero.hat", S.block((0.3, 0.3, 0.1)), "Cream", "Hero", at=(0, 0, 0.7 if plant == "loose" else 0.4))
        if plant == "flicker":
            for n in "AB":
                st.add(n, S.block((0.3, 0.3, 0.2), 0.02), "Cream", at=(1 + 0.1 * (n == "B"), 0, 0.1), role="set")
        if plant == "slant":
            st.floor["wall"] = "Red"
            st.camera((1, -4, 1.5), (0, 0, 0.45))
        else:
            st.camera((4 if plant != "close" else 1.2, 0, 0.5), (0, 0, 0.45))
        label(st, "Name", "The hero" if plant != "wordy" else "a b c d e f g h i j k l", (0.2, 0.8), "Hero",
              (0.4 if plant != "behind" else -0.4, 0, 0), height=0.06 if plant != "tiny" else 0.03,
              ink="#1D2233" if plant != "pale" else "#D8D8D8")
        if plant == "lamp shadow":
            st.paint("Lamp", "#FFD34D", glow=1.0)
            st.add("Sun", S.ball(0.1), "Lamp", at=(0, 1.5, 1.2), shadow=True, role="set")
        if plant in ("adrift", "across"):
            start = (0, 0.42, 0.5) if plant == "adrift" else (0.45, -0.3, 0.4)
            arrow(st, "Arrow", [start, (0.45, 0, 0.42), (0, 3, 0.5) if plant == "adrift" else (0.45, 0.3, 0.4)], 0.01, "Red", ("Hero", "Hero"))
        if plant == "edge":
            st.nodes["Name"].rest["x"] -= 0.08
        late = st.frames > 36
        if plant == "comes loose":
            st.move("Hero.hat", z=0.4 + 0.4 * late)
        if plant == "nobody holds it":
            st.add("Rock", S.ball(0.1), "Red", at=(0, 1, 1))
        if plant == "leaning":
            at, m = st.path("Camera"), st.world("Camera", 0)[:3, :3]
            st.place("Camera", at, [m @ rotation(0, 0, 0.1 * k) for k in late])
        if plant == "turned away":
            st.floor["wall"] = "Cream"
        if plant == "over a plain block":
            st.add("Box", S.block((0.1, 3, 3), 0.01, 1), "Red", at=(-1, 0, 1.5), role="sign")
        if plant in ("scenery nobody means", "over named scenery"):
            st.add("Map", S.block((0.1, 3, 3), 0.01, 1), "Red", at=(-1, 0, 1.5), role="set")
        if plant == "three times too big":
            st.move("Hero", sx=3, sy=3, sz=3, z=1.2)
        if plant == "tiny target":
            st.add("Speck", S.ball(0.02), "Red", "Hero", at=(0.4, 0, 0))
            st.nodes["Name"].points_at = ("Speck", (0.02, 0, 0))
        if plant == "beside it":
            st.nodes["Name"].points_at = ("Hero.hat", (0.6, 0, 0.6))
        if plant == "wrong part":
            label(st, "Fact", "The hat", (0.8, 0.8), "Hero.arm.L", (0.1, 0, 0))
        if plant == "wrong number":
            label(st, "Fact", "3 arms", (0.8, 0.8), "Hero.arm.L", (0.1, 0, 0))
        if plant == "crowded":
            label(st, "Other", "Also here", (0.22, 0.82))
        return st
    checks = {"frames": [1, 72], **EMPTY, "whole": [{"object": "Hero"}], "in_frame": [{"object": "Hero", "tall": 0.85}], "plain_labels": ["Name", "Other"]}
    checks["support"] = [{"object": "Hero", "on": 0.0}]
    assert not audit.judge(scene("scenery nobody means"), checks), "a label may cover scenery that no fact names"
    clean = audit.judge(scene(), checks) + check.judge(checks, sample(scene(), checks)[0])
    assert not clean, report(clean)
    cases = {"hole": "16 mesh", "inside out": "16 mesh", "loose": "17 one piece", "lopsided": "18 left and right",
             "flicker": "19 flicker", "close": "20 framing", "edge": "21 labels", "tiny": "21 labels", "pale": "21 labels",
             "wordy": "21 labels", "crowded": "21 labels", "behind": "21 labels", "comes loose": "17 one piece",
             "nobody holds it": "10 undeclared", "leaning": "20 framing", "beside it": "21 labels", "turned away": "20 framing",
             "over a plain block": "21 labels", "wrong part": "21 labels", "tiny target": "21 labels", "over named scenery": "21 labels", "three times too big": "20 framing",
             "whole left empty": "10 undeclared", "faces turned over": "16 mesh", "extra face": "16 mesh", "no size given": "10 undeclared", "wrong number": "21 labels",
             "lamp shadow": "19 flicker", "slant": "20 framing", "adrift": "20 framing", "across": "20 framing"}
    for plant, rule in cases.items():
        about = {"wrong part": "Hero.hat", "wrong number": "Hero.arm.*"}.get(plant)
        facts = [{"id": "x", "claim": "2 arms", "labels": ["Fact"], "check": {"kind": "count", "match": about}}] if about else []
        c = {**checks, "facts": facts}
        if plant == "over named scenery":
            c["in_frame"] = checks["in_frame"] + [{"object": "Map", "tall": 3.0, "margin": -9}]
        if plant == "whole left empty":
            c["whole"] = []
        if plant == "no size given":
            c["in_frame"] = [{"object": "Hero"}]
        found = audit.judge(scene(plant), c)
        hit = {r for _, r, *_ in found}
        want = {"three times too big": "planned", "over named scenery": "covers part of Map", "whole left empty": "whole does not name",
                "no size given": "how big", "beside it": "its dot lies beside"}.get(plant, "")
        assert any(want in m for *_, m in found), f"{plant}: {report(found)}"
        assert rule in hit and (hit == {rule} or plant in ("hole", "faces turned over", "extra face", "inside out", "close", "leaning", "comes loose", "across", "three times too big", "loose")), f"{plant}: wanted {rule}, got {hit}"
        print(f"ok  {rule}: caught {plant!r}")
    sizes = to_scale({"Earth": 12742, "Mars": 6779, "Moon": 3475}, 1.0)
    assert abs(sizes["Earth"] - 1) < 1e-9 and abs(sizes["Moon"] / sizes["Mars"] - 3475 / 6779) < 1e-9
    try:
        to_scale({"Sun": 1392700, "Moon": 3475}, 1.0)
        raise AssertionError("to_scale: let the Moon vanish beside the Sun")
    except ValueError:
        print("ok  to_scale: keeps ratios, refuses sizes that would vanish")
    print(f"preflight selftest: clean scene passes, {len(cases)} planted build faults caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())

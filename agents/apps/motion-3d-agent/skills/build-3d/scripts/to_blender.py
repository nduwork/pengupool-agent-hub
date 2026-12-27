"""Turn a scene script into a Blender file, and prove that the two agree.

Usage: <blender> -b --factory-startup --python-exit-code 3 -P to_blender.py -- scene.py --out x.blend [--mute]
scene.py defines build(mute) -> Stage. Materials, light and lens blur come from looks.py, eyes from eyes.py.
"""
import argparse
import math
import os
import sys
import zlib

import bpy

sys.dont_write_bytecode = True  # the installed helper folder is read-only
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402

import spread  # noqa: E402
from looks import Look, _link, rgb  # noqa: E402
from preflight import load  # noqa: E402
from matter import CLOCK, LIFT  # noqa: E402
from stage import CHANNELS, SHOWN  # noqa: E402

PATHS = {c: (("location", "rotation_euler", "scale")[i // 3], i % 3) for i, c in enumerate(CHANNELS)}


def see_through(mat, shell, sky, colour, front=False):
    """Let the object's colour drive the paint: red dims, green glows, alpha hides. front: only the side towards the viewer
    is painted; a path tracer meets the far side of a pane too, which would make it twice as solid."""
    t = mat.node_tree
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    paint = out.inputs[0].links[0].from_socket
    info, split, clear = (t.nodes.new(n) for n in ("ShaderNodeObjectInfo", "ShaderNodeSeparateColor", "ShaderNodeBsdfTransparent"))
    _link(t, (info.outputs["Color"], split.inputs[0]))
    for k, (c, most, power) in enumerate(((sky, 1.0, 0.9), (colour, 0.6, 1.5))):
        e, x, part = (t.nodes.new(n) for n in ("ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMath"))
        e.inputs[1].default_value = power
        if hasattr(c, "is_output"):  # the colour of a part whose look changes
            t.links.new(c, e.inputs[0])
        else:
            e.inputs[0].default_value = rgb(c)
        part.operation, part.inputs[1].default_value = "MULTIPLY", most
        _link(t, (split.outputs[k], part.inputs[0]), (part.outputs[0], x.inputs[0]), (paint, x.inputs[1]), (e.outputs[0], x.inputs[2]))
        paint = x.outputs[0]
    solid = info.outputs["Alpha"]
    if shell is not None:  # nearly clear face on, solid where the surface turns away
        edge, curve, span = (t.nodes.new(n) for n in ("ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMapRange"))
        curve.operation, curve.inputs[1].default_value = "POWER", 6.0 if front else 2.0  # a flat pane seen at a slant stays clear
        span.inputs[3].default_value, span.inputs[4].default_value = shell, 1.0
        times = t.nodes.new("ShaderNodeMath")
        times.operation = "MULTIPLY"
        _link(t, (edge.outputs["Facing"], curve.inputs[0]), (curve.outputs[0], span.inputs[0]),
              (span.outputs[0], times.inputs[0]), (solid, times.inputs[1]))
        solid = times.outputs[0]
        if front:
            side, only = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeMath")
            only.operation = "SUBTRACT"
            only.use_clamp = True
            _link(t, (solid, only.inputs[0]), (side.outputs["Backfacing"], only.inputs[1]))
            solid = only.outputs[0]
    x = t.nodes.new("ShaderNodeMixShader")
    _link(t, (solid, x.inputs[0]), (clear.outputs[0], x.inputs[1]), (paint, x.inputs[2]), (x.outputs[0], out.inputs[0]))


def key_all(thing, path, frames, values, index=-1):
    """One linear key per frame, written in one go."""
    thing.keyframe_insert(path, index=index, frame=int(frames[0]))
    owner = thing if hasattr(thing, "animation_data") else thing.id_data
    where = path if owner is thing else thing.path_from_id(path)
    bag = owner.animation_data.action.layers[0].strips[0].channelbag(owner.animation_data.action_slot)
    curve = next(c for c in bag.fcurves if c.data_path == where and c.array_index == max(index, 0))
    curve.keyframe_points.clear()
    curve.keyframe_points.add(len(frames))
    curve.keyframe_points.foreach_set("co", np.stack([frames, values], axis=1).astype(np.float32).ravel())
    curve.keyframe_points.foreach_set("interpolation", [1] * len(frames))  # 1 is LINEAR
    curve.update()


def build(st):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    look = Look(st.look, floor=st.floor["height"] if st.floor else 0.0)
    effects = {k for n in st.nodes.values() for k in n.paint if any((n.name, c) in st.channels for c in SHOWN) and not (n.role == "label" and st.look == "real")}
    mats, objs = {}, {}
    for name, p, n in [(name, p, None) for name, p in st.paints.items()] + [(k, st.paints[k], n) for n in st.nodes.values() if n.turns or n.sticks for k in n.paint]:
        own = f"{name} of {n.name}" if n else name  # a part that changes has materials of its own
        m = look.matter(own, p["matter"], p["base"], p["glow"], p["file"], p["relief"], getattr(st, "each", False), n is not None and n.sticks) if p["matter"] else look.shade(name, p["base"], 0.72 if getattr(st, "place_name", "") == "space" else 0.38) if p["halo"] == "dark" else look.halo(name, p["base"], *(p["halo"] if isinstance(p["halo"], tuple) else (p["halo"],))) if p["halo"] else look.lit(name, p["base"]) if p["lamp"] else look.flat(name, p["base"], 1 + p["glow"]) if p["flat"] else look.material(name, p["base"], p["rough"], p["glow"], p["shade"], p["light"])
        tint = look.turn(m, n.mesh, [(turn, st.paints[turn["paint"]]) for turn in n.turns], p["base"], n.sticks) if n and n.turns else p["base"]
        if name in effects or p["shell"] is not None:
            see_through(m, p["shell"], st.sky, tint, st.look == "real")
        mats[own] = m
    every = {n.name: n.paint + [turn["paint"] for turn in n.turns] for n in st.nodes.values()}
    for n in st.nodes.values():
        if n.name == "Floor":
            wall = st.floor["wall"]
            look.backdrop(st.paints[st.floor["paint"]]["base"], wall=st.paints[wall]["base"] if wall else None, pool=st.look == "real" and getattr(st, "place_name", "") == "studio")
            continue
        if n.role == "eye":
            from eyes import Eye
            e = Eye(look, n.name, objs[n.parent], tuple(n.rest[c] for c in "xyz"), n.eye["size"], mats[n.paint[0]], turn=n.rest["rz"], tilt=n.eye["tilt"])
            for i, f in enumerate(st.frames):
                e.pose(int(f), (n.eye["gaze"][0][i], n.eye["gaze"][1][i]), n.eye["blink"][i])
            objs[n.name] = e.root
            continue
        if n.text:
            data = bpy.data.curves.new(n.name, "FONT")
            data.body, data.size, data.align_x, data.align_y = n.text, n.fit[0], "CENTER", "CENTER"
            data.offset = n.fit[0] * getattr(n, "bold", 0.012)  # a little bolder, for small screens
            data.materials.append(mats[n.paint[0]])
        elif n.mesh is not None:
            data = bpy.data.meshes.new(n.name)
            data.from_pydata(n.mesh.v.tolist(), [], n.mesh.f)
            for k in n.paint:
                data.materials.append(mats[f"{k} of {n.name}" if n.turns or n.sticks else k])
            if n.turns or n.sticks:
                data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", n.mesh.v.astype(np.float32).ravel())
            if hasattr(n, "torn"):
                data.attributes.new("torn", "FLOAT", "POINT").data.foreach_set("value", n.torn.astype(np.float32))
            data.polygons.foreach_set("material_index", n.mesh.m)
            data.update()
            data.set_sharp_from_angle(angle=math.radians(38))
        else:
            data = bpy.data.cameras.new(n.name) if n.name == "Camera" else None
        o = objs[n.name] = bpy.data.objects.new(n.name, data)
        scene.collection.objects.link(o)
        o.parent, o.rotation_mode = objs.get(n.parent), "YXZ"
        o.location, o.rotation_euler, o.scale = ([n.rest[c] for c in CHANNELS[k:k + 3]] for k in (0, 3, 6))
        o.visible_shadow = n.shadow
        if n.role == "label" and st.look == "real":  # words are seen by the camera only, not by a mirror
            o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
            o.visible_camera = not getattr(n, "unseen", False)
        o.color = (0, 0, 0, 1)  # not dimmed, not glowing, solid: Blender's own default is white
        if n.mesh is not None and getattr(st, "each", False) and any(st.paints[k]["matter"] for k in every[n.name]):
            reach = float(np.ptp(n.mesh.v, axis=0).max()) / 2  # its own size, and that against a body of layers, where it is largest
            o["grain"], o["deep"] = 1 / reach, reach / 0.825 * max(np.linalg.norm(st.world(n.name, i)[:3, :3], axis=0).max() for i in range(0, len(st.frames), 6))
            o["spot"] = [b / 8 for b in zlib.crc32(n.name.encode()).to_bytes(4, "big")[:3]]  # by its name: two pebbles are no copies, and each looks the same in every render
        if n.text:
            bpy.context.view_layer.update()
            data.size *= min(1.0, n.fit[1] / max(o.dimensions.x, 1e-9))
        if n.mesh is not None:
            if n.keys:
                o.shape_key_add(name="Basis")
                for k, v in n.keys.items():
                    b = o.shape_key_add(name=k)
                    b.value = 0.0  # Blender starts a new key at 1: a mouth nobody drives would stand open
                    b.slider_min = -1.0  # a wave needs a key that swings both ways
                    b.points.foreach_set("co", v.astype(np.float32).ravel())
            look.finish(o, line=n.line)
            if any(st.paints[k]["matter"] in LIFT and st.paints[k]["relief"] for k in n.paint):  # small faces for its relief, in the renderer only
                fine = o.modifiers.new("fine", "SUBSURF")
                fine.subdivision_type, fine.levels, fine.render_levels = "SIMPLE", 0, 3
        if n.role == "label" and n.name + ".text" in st.nodes:
            o["label"] = st.nodes[n.name + ".text"].text
    for name, p in st.paints.items():
        if p["lamp"] and not p["halo"]:
            lamp, body, others = p["lamp"]
            look.aim_lit(mats[name], p["base"], objs[lamp], objs[body], [(objs[k], r) for k, r in others])
    cam = objs["Camera"]
    scene.camera, cam.data.lens, cam.data.sensor_fit = cam, st.lens, "HORIZONTAL"
    cam.data.clip_start, cam.data.clip_end = 0.05, 400
    if st.focus and look.round:
        cam.data.dof.use_dof, cam.data.dof.focus_object, cam.data.dof.aperture_fstop = True, objs[st.focus], 0.45
    look.lights(st.key_from, **({"dark": getattr(st, "place_name", "") == "space"} if st.look == "real" else {}))
    for part, at, watts, colour in st.lamps if st.look == "real" else ():
        data = bpy.data.lights.new("Glow", "POINT")
        data.energy, data.color, data.shadow_soft_size = watts, rgb(colour)[:3], 0.12
        o = bpy.data.objects.new("Glow", data)
        scene.collection.objects.link(o)
        o.parent, o.location, o.visible_glossy = objs[part], at, False
    seconds, clocks = (st.frames - st.first) / st.fps, set()
    for n in st.nodes.values():
        for k, turn in enumerate(n.turns):
            objs[n.name][f"turn{k}"] = 0.0
            key_all(objs[n.name], f'["turn{k}"]', st.frames, spread.levels(st, n.name, turn))
        if not any(st.paints[k]["matter"] == "molten" for k in every[n.name]):
            continue
        if getattr(st, "each", False):
            key_all(objs[n.name], "color", st.frames, seconds, 2)
            clocks.add(n.name)
        elif (n.name, "x") not in st.channels:
            key_all(objs[n.name], "location", st.frames, n.rest["x"] + CLOCK * seconds, 0)  # tells the material the time
    if look.round and any(n.role == "label" for n in st.nodes.values()):
        # screen tracing would mirror the labels in every shiny surface behind them
        scene.eevee.ray_tracing_options.trace_max_roughness = 0.0
    r = scene.render
    (r.resolution_x, r.resolution_y), r.fps = st.size, st.fps
    scene.frame_start, scene.frame_end = st.first, st.last
    for name in {k for k, _ in st.channels}:
        o, glow = objs[name], None
        for c in [c for k, c in st.channels if k == name]:
            v = st.channels[name, c]
            if c in PATHS:
                key_all(o, PATHS[c][0], st.frames, v, PATHS[c][1])
            elif c in SHOWN:
                glow = True
            else:
                key_all(o.data.shape_keys.key_blocks[c[1:]], "value", st.frames, v)
        if glow:
            o["fades"] = True  # hidden while clear, but read_scene.py still measures it
            n = len(st.frames)
            dim, lit, gone = (st.channels.get((name, c), np.zeros(n)) for c in ("dim", "glow", "fade"))
            words = st.look == "real" and st.nodes[name].role == "label"  # they are there or not: a colour that changes makes each picture slow
            for k, v in enumerate((dim, lit, seconds if name in clocks else np.zeros(n), 1 - gone)) if not words else ():
                key_all(o, "color", st.frames, v, k)
            gone = gone > 0.995  # wholly clear parts still leave black marks, so take them out of the render
            for i in range(n):
                if i == 0 or gone[i] != gone[i - 1]:
                    for own in [o, *(o.children_recursive if st.nodes[name].role == "eye" else ())]:  # an eye is made of several objects
                        own.hide_render = bool(gone[i])
                        own.keyframe_insert("hide_render", frame=int(st.frames[i]))
            for own in o.children:
                if own.get("outline"):
                    raise RuntimeError(f"{name!r}: the ink outline cannot fade; use the round look, or line=0")
    return scene, objs


def prove(st, scene, objs):
    """Blender must hold every part where the checks saw it, or the checks judged another scene."""
    level = {}
    for i in sorted({0, len(st.frames) // 3, 2 * len(st.frames) // 3, len(st.frames) - 1}):
        scene.frame_set(int(st.frames[i]))
        dg = bpy.context.evaluated_depsgraph_get()
        for name, o in objs.items():
            if st.nodes[name].role == "eye":
                if any(x.hide_render != (st.value(name, "fade", i) > 0.995) for x in o.children_recursive):
                    raise RuntimeError(f"{name!r} does not come and go with its owner at frame {st.frames[i]}")
                continue
            gap = np.abs(np.array(o.evaluated_get(dg).matrix_world) - st.world(name, i)).max()
            for k in st.nodes[name].keys:
                gap = max(gap, abs(o.data.shape_keys.key_blocks[k].value - st.value(name, "#" + k, i)))
            for k, turn in enumerate(st.nodes[name].turns):
                if i not in level.setdefault((name, k), {}):
                    level[name, k] = dict(enumerate(spread.levels(st, name, turn)))
                gap = max(gap, abs(o[f"turn{k}"] - level[name, k][i]))
            if gap > 1e-3:
                raise RuntimeError(f"{name!r} is {gap:.4f} off the checked scene at frame {st.frames[i]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mute", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    st = load(os.path.abspath(a.scene), a.mute)
    scene, objs = build(st)
    prove(st, scene, objs)
    scene.frame_set(st.first)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out), compress=True)
    print(f"to_blender: {len(objs)} parts, {len(st.frames)} frames, same as checked -> {a.out}")


if __name__ == "__main__":
    main()

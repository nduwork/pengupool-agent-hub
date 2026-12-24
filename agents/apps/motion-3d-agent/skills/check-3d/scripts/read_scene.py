"""Sample a Blender scene for physics.py. Reads only: it saves nothing back to the scene.

Usage: <blender> -b -Y scene.blend --python-exit-code 3 -P read_scene.py -- checks.json samples.json
All rules live in physics.py; this file only measures.
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True  # the installed helper folder is read-only
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import meshes  # noqa: E402

MESHY = {"MESH", "CURVE", "SURFACE", "FONT", "META"}


def geometry(name, depsgraph):
    """World-space (verts, tris) of an object and everything parented under it."""
    root = bpy.data.objects.get(name)
    if root is None:
        raise RuntimeError(f"read_scene: no object named {name!r}")
    verts, tris, base = [], [], 0
    for obj in [root, *root.children_recursive]:
        if obj.type not in MESHY or obj.hide_render and not obj.get("fades"):
            continue
        if obj.get("outline"):  # a drawn line around its parent, not a solid
            if obj.parent is None or obj.data != obj.parent.data:
                raise RuntimeError(f"read_scene: {obj.name!r} is marked outline but does not share its parent's mesh")
            continue
        ev = obj.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        if mesh is None:
            continue
        mesh.calc_loop_triangles()
        v, t = np.empty(len(mesh.vertices) * 3), np.empty(len(mesh.loop_triangles) * 3, int)
        mesh.vertices.foreach_get("co", v)
        mesh.loop_triangles.foreach_get("vertices", t)
        m = np.array(ev.matrix_world)
        verts.append(np.einsum("ij,nj->ni", m[:3, :3], v.reshape(-1, 3)) + m[:3, 3])
        tris.append(t.reshape(-1, 3) + base)
        base += len(mesh.vertices)
        ev.to_mesh_clear()
    if not sum(map(len, tris)):
        raise RuntimeError(f"read_scene: {name!r} has no renderable surface")
    return np.concatenate(verts), np.concatenate(tris)


def pair(a, b, ga, gb):
    if (ga[0].max(axis=0) < gb[0].min(axis=0)).any() or (gb[0].max(axis=0) < ga[0].min(axis=0)).any():
        return {"a": a, "b": b, "crossings": 0, "inside": None}  # their boxes do not meet
    ga, gb = ([x.tolist() for x in g] for g in (ga, gb))
    crossings = len(BVHTree.FromPolygons(*ga).overlap(BVHTree.FromPolygons(*gb)))
    held = [] if crossings else [meshes.enclosed(ga, gb), meshes.enclosed(gb, ga)]
    return {"a": a, "b": b, "crossings": crossings,
            "inside": "closed" if "closed" in held else "open" if "open" in held else None}


def poses(depsgraph):
    """World matrix of every object and bone, and every shape key value."""
    pose, keys = {}, {}
    for obj in bpy.context.scene.objects:
        ev = obj.evaluated_get(depsgraph)
        pose[obj.name] = [x for row in ev.matrix_world for x in row]
        for bone in ev.pose.bones if ev.pose else ():
            pose[f"{obj.name}/{bone.name}"] = [x for row in ev.matrix_world @ bone.matrix for x in row]
        shape = getattr(ev.data, "shape_keys", None)
        for key in shape.key_blocks if shape else ():
            keys[f"{obj.name}#{key.name}"] = key.value
    return pose, keys


def main():
    checks_path, out_path = sys.argv[sys.argv.index("--") + 1:]
    if os.path.exists(out_path):
        os.remove(out_path)  # a failed read must not leave old samples to be judged
    with open(checks_path, encoding="utf-8") as f:
        checks = json.load(f)
    names, pairs, nests = check.needed(checks)
    measure = meshes.watcher(2 * checks["tolerance"]["metres"])
    scene, frames = bpy.context.scene, {}
    for f in range(checks["frames"][0], checks["frames"][1] + 1):
        scene.frame_set(f)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        shapes = {n: geometry(n, depsgraph) for n in sorted(names)}
        pose, keys = poses(depsgraph)
        frames[str(f)] = {
            "pose": pose, "keys": keys,
            "show": {o.name: 0.0 if o.hide_render else o.color[3] for o in scene.objects},
            "mesh": {n: {"low": float(vs[:, 2].min()), "centre": vs.mean(axis=0).tolist(),
                         "box": [vs.min(axis=0).tolist(), vs.max(axis=0).tolist()]}
                     for n, (vs, _) in shapes.items()},
            "held": [{"inner": a, "outer": b, **measure((a, b), shapes[a][0], pose[b], *shapes[b])} for a, b in nests],
            "pairs": [pair(a, b, shapes[a], shapes[b]) for a, b in pairs]}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"frames": frames, "labels": {o.name: o["label"] for o in scene.objects if "label" in o}}, f)
    print(f"read_scene: {len(frames)} frame(s) -> {out_path}")


main()

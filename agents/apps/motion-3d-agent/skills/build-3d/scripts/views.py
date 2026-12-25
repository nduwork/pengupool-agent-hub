"""Front, three-quarter, side and back stills of each subject, and one sheet with all of them.

Usage: <blender> -b -Y scene.blend --python-exit-code 3 -P views.py -- <out folder> Name [Name...]
           [--frame 1] [--front=-Y,+X] [--size 480]
Name is a subject's root object. Everything else is hidden except the lights, so a fault cannot hide
behind the set. Writes <name>-<view>.png and views.png: one row per subject. Saves nothing to the scene.
"""
import argparse
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

VIEWS = (("front", 0), ("three-quarter", 40), ("side", 90), ("back", 180))
SHOWN = {"MESH", "CURVE", "SURFACE", "FONT", "META"}
FRONTS = {"-Y": -90, "+X": 0, "+Y": 90, "-X": 180}

p = argparse.ArgumentParser(prog="views.py")
p.add_argument("out")
p.add_argument("subjects", nargs="+")
p.add_argument("--frame", type=int, default=1)
p.add_argument("--front", default="-Y", help="write --front=-Y for all subjects, or --front=-Y,+X for one each")
p.add_argument("--size", type=int, default=480)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
fronts = a.front.split(",")
if len(fronts) == 1:
    fronts *= len(a.subjects)
if len(fronts) != len(a.subjects) or set(fronts) - set(FRONTS):
    raise RuntimeError("views: give one front for all subjects, or one for each: " + " ".join(FRONTS))

scene = bpy.context.scene
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import use_gpu  # noqa: E402

use_gpu.use()
scene.frame_set(a.frame)
os.makedirs(a.out, exist_ok=True)
scene.render.resolution_x = scene.render.resolution_y = a.size
scene.render.resolution_percentage = 100
cam = bpy.data.objects.new("ViewsCamera", bpy.data.cameras.new("ViewsCamera"))
scene.collection.objects.link(cam)
cam.data.lens, scene.camera = 60, cam
for o in scene.objects:
    o.animation_data_clear()  # or a faded label switches itself on again at each render
shown = [o for o in scene.objects if o.type in SHOWN and not o.hide_render]
rows = []
for name, front in zip(a.subjects, fronts):
    root = bpy.data.objects.get(name)
    if root is None:
        raise RuntimeError(f"views: no object named {name!r}")
    family = {root, *root.children_recursive}
    mine = [o for o in shown if o in family]
    if not mine:
        raise RuntimeError(f"views: {name!r} has nothing to render")
    for o in shown:
        o.hide_render = o not in family
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.evaluated_get(dg).matrix_world @ Vector(c) for o in mine for c in o.evaluated_get(dg).bound_box]
    lo, hi = (Vector([f(q[k] for q in pts) for k in range(3)]) for f in (min, max))
    mid, size = (lo + hi) / 2, hi - lo
    reach = max(size.z, math.hypot(size.x, size.y)) / 2
    far = reach * 1.12 / math.tan(cam.data.angle / 2) + reach
    cam.data.clip_start, cam.data.clip_end = far / 100, far * 10
    yaw = root.matrix_world.to_euler().z  # the front turns with the subject
    row = []
    for view, off in VIEWS:
        t = math.radians(FRONTS[front] - off) + yaw
        cam.location = mid + Vector((math.cos(t), math.sin(t), 0.18)).normalized() * far
        cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(os.path.abspath(a.out), f"{name}-{view}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(a.size * a.size * 4, np.float32)
        img.pixels.foreach_get(px)
        row.append(px.reshape(a.size, a.size, 4))
    rows.insert(0, np.concatenate(row, 1))  # image rows run bottom to top
sheet = np.concatenate(rows, 0)
img = bpy.data.images.new("views", sheet.shape[1], sheet.shape[0])
img.pixels.foreach_set(sheet.ravel())
img.filepath_raw, img.file_format = os.path.join(os.path.abspath(a.out), "views.png"), "PNG"
img.save()
print(f"views: {len(a.subjects)} subject(s) -> {img.filepath_raw}")

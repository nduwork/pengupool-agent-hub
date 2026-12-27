"""Three looks: "round" (the default), "ink", and "real" with the materials of matter.py.

    look = Look("round", floor=0.0)       # once, before any material; sets the renderer and the world
    red = look.material("Red", "#E8483F")
    look.finish(obj, red, bevel=0.03)     # material, soft edges, and the ink line in the ink look
    look.lights()
    look.backdrop("#CFE9F5")
    cam = look.camera((0, -7, 1.5), (0, 0, 0.8), focus=hero)
    glide(cam, (0.4, -6.4, 1.5), (0, 0, 0.8), 1, 192)

Metres, Z up, camera looking roughly along +Y. "round": soft light, rounded edges, contact shadows,
a blurred distance. "ink": stepped colour and drawn outlines. "real": path-traced, one strong light, an edge of light from behind, dark surroundings.
"""
import math

import bpy
from mathutils import Vector

import matter
import spread


def rgb(colour, scale=1.0):
    """'#RRGGBB' as the linear RGBA that shader inputs take."""
    c = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) * scale for x in c] + [1.0]


def mix(a, b, t):
    """'#RRGGBB' part of the way from a to b."""
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02X}" for i in (1, 3, 5))


def _shade(colour):
    """The same hue, darker and a little cooler; mixing with grey or blue turns yellow to mud."""
    return "#" + "".join(f"{round(int(colour[i:i + 2], 16) * k):02X}" for i, k in ((1, 0.78), (3, 0.70), (5, 0.80)))


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (6 * x - 15) + 10)


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def _nodes(block):
    if not block.node_tree:
        block.use_nodes = True
    block.node_tree.nodes.clear()
    return block.node_tree


def _link(tree, *pairs):
    for a, b in pairs:
        tree.links.new(a, b)


class Look:
    def __init__(self, name="round", floor=0.0, scene=None):
        if name not in ("round", "ink", "real"):
            raise ValueError(f"no look named {name!r}: use 'round', 'ink' or 'real'")
        self.name, self.floor, self.scene, self._ink = name, floor, scene or bpy.context.scene, None
        self._grow = {}  # outline width -> node group
        s, e = self.scene, self.scene.eevee
        s.render.engine = "BLENDER_EEVEE"
        s.render.image_settings.file_format = "PNG"
        s.render.film_transparent = False
        # Both keep the palette's colours; the first rolls bright areas off instead of clipping them.
        s.view_settings.view_transform = "Khronos PBR Neutral" if self.round else "Standard"
        e.taa_render_samples = 64 if self.round else 32
        if self.round:
            e.use_raytracing = True  # brings ambient occlusion and bounced light
            e.use_fast_gi = True
            e.fast_gi_method = "GLOBAL_ILLUMINATION"
            e.fast_gi_distance = 0
            e.shadow_ray_count, e.shadow_step_count = 3, 8
        if name == "real":
            self._trace()

    @property
    def round(self):
        return self.name != "ink"

    def _trace(self):
        """Cycles, set for a film: about as fast as EEVEE, with real light. use_gpu.py finds the GPU for each render."""
        s, c = self.scene, self.scene.cycles
        s.render.engine, s.render.use_persistent_data = "CYCLES", True  # the scene stays in memory between two pictures
        s.view_settings.view_transform, s.view_settings.exposure = "ACES 1.3", 0.4  # very bright orange turns yellow, not pink
        c.samples, c.use_adaptive_sampling, c.use_animated_seed = 24, True, True  # new noise in each picture, or it stands like dirt on a lens
        c.use_denoising, c.denoising_use_gpu = True, True
        c.max_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 6, 12, 6
        g = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")  # what glows, glows a little past its edge
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        shot, bloom, out = (g.nodes.new(k) for k in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
        for key, value in (("Type", "Bloom"), ("Threshold", 1.45), ("Strength", 0.4), ("Size", 0.6)):  # the plates of the labels stay under it
            bloom.inputs[key].default_value = value
        _link(g, (shot.outputs[0], bloom.inputs[0]), (bloom.outputs[0], out.inputs[0]))
        s.compositing_node_group, s.render.compositor_device = g, "GPU"

    def matter(self, name, kind, colour, glow=0.0, file=None, relief=0.0, each=False, sticks=False):
        """A ready material. each: its grain fits the size of each part, see matter.fit."""
        m = bpy.data.materials.new(name)
        t = _nodes(m)
        surface, lift = matter.build(t, kind, rgb(colour), glow, file, relief)
        if each:
            matter.fit(t, sticks=sticks)
        out = t.nodes.new("ShaderNodeOutputMaterial")
        _link(t, (surface, out.inputs["Surface"]), *([(lift, out.inputs["Displacement"])] if lift else ()))
        m.displacement_method = "BOTH" if lift else "BUMP"
        m.cycles.emission_sampling = "NONE"  # it still glows; to sort all its faces as lamps costs 1 to 2 s a picture
        return m

    def turn(self, m, mesh, turns, colour, sticks=False):
        """Lay further looks over a material, each as far as it has spread. turns: [(what X.turn_into wrote down, its paint)]. Returns its colour now, for a light on it."""
        t = m.node_tree
        out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        now, tint = out.inputs[0].links[0].from_socket, matter._node(t, "CombineXYZ", dict(enumerate(rgb(colour)[:3]))).outputs[0]
        for k, (turn, p) in enumerate(turns):
            known = {n.name for n in t.nodes}
            if p["matter"]:
                new, _ = matter.build(t, p["matter"], rgb(p["base"]), p["glow"])
                matter.fit(t, known, sticks)
            else:
                new = self._smooth(t, p["base"], p["rough"], p["glow"])
            on = spread.nodes(t, mesh, turn, k)
            now = matter._node(t, "MixShader", {0: on, 1: now, 2: new}).outputs[0]
            tint = matter._node(t, "Mix", {0: on, 4: tint, 5: rgb(p["base"])[:3]}, data_type="VECTOR").outputs[1]
        _link(t, (now, out.inputs[0]))
        return tint

    def _smooth(self, t, colour, rough, glow):
        p = t.nodes.new("ShaderNodeBsdfPrincipled")
        for key, value in (("Base Color", rgb(colour)), ("Roughness", rough), ("Specular IOR Level", 0.35),
                           ("Sheen Weight", 0.12), ("Emission Color", rgb(colour)), ("Emission Strength", glow)):
            p.inputs[key].default_value = value
        return p.outputs[0]

    def material(self, name, colour, rough=0.45, glow=0.0, shade=None, light=None):
        """A surface in this look. glow adds its own light; shade and light override the ink steps."""
        m = bpy.data.materials.new(name)
        t = _nodes(m)
        out = t.nodes.new("ShaderNodeOutputMaterial")
        if self.round:
            _link(t, (self._smooth(t, colour, rough, glow), out.inputs[0]))
            return m
        d, s, r, e = (t.nodes.new(n) for n in ("ShaderNodeBsdfDiffuse", "ShaderNodeShaderToRGB",
                                              "ShaderNodeValToRGB", "ShaderNodeEmission"))
        d.inputs[0].default_value = (1, 1, 1, 1)
        base = rgb(colour)
        dark, bright = rgb(shade or _shade(colour)), rgb(light or mix(colour, "#FFFFFF", 0.22))
        # Short ramps between flat steps: a hard step turns shadow noise into ragged edges.
        ramp = r.color_ramp
        ramp.elements[0].position, ramp.elements[0].color = 0.33, dark
        ramp.elements[1].position, ramp.elements[1].color = 0.39, base
        for where, c in ((0.82, base), (0.86, bright)):
            ramp.elements.new(where).color = c
        _link(t, (d.outputs[0], s.inputs[0]), (s.outputs[0], r.inputs[0]), (r.outputs[0], e.inputs[0]),
              (e.outputs[0], out.inputs[0]))
        return m

    def flat(self, name, colour, strength=1.0):
        """One even colour that ignores the light: glints, a mouth's inside, a sky."""
        m = bpy.data.materials.new(name)
        t = _nodes(m)
        e, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        e.inputs[0].default_value, e.inputs[1].default_value = rgb(colour), strength
        _link(t, (e.outputs[0], out.inputs[0]))
        return m

    def lit(self, name, colour, rough=0.6):
        """A surface lit by one lamp of the scene. aim_lit() names the lamp once every object is there."""
        m = bpy.data.materials.new(name)
        t = _nodes(m)
        e, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        _link(t, (e.outputs[0], out.inputs[0]))
        return m

    def aim_lit(self, m, colour, lamp, body, blockers=(), rough=0.6):
        """Day and night from the true place of the lamp: this needs no lamp object, so nothing else in the scene is lit by it."""
        t = m.node_tree
        e = next(n for n in t.nodes if n.type == "EMISSION")

        def num(op, a, b=0.0, c=0.0):
            n = t.nodes.new("ShaderNodeMath")
            n.operation = op
            for k, v in enumerate((a, b, c)):
                if hasattr(v, "node"):
                    t.links.new(v, n.inputs[k])
                else:
                    n.inputs[k].default_value = v
            return n.outputs[0]

        def vec(op, a, b=None, scale=None):
            n = t.nodes.new("ShaderNodeVectorMath")
            n.operation = op
            for k, v in enumerate((a, b)):
                if v is not None:
                    t.links.new(v, n.inputs[k])
            if scale is not None:
                t.links.new(scale, n.inputs["Scale"])
            return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

        def soft(x, lo, hi, a=0.0, b=1.0):
            n = t.nodes.new("ShaderNodeMapRange")
            n.interpolation_type = "SMOOTHSTEP"
            t.links.new(x, n.inputs[0])
            for k, v in enumerate((lo, hi, a, b)):
                n.inputs[k + 1].default_value = v
            return n.outputs[0]

        def seen_from(obj):  # this point of the surface, measured from the middle of a part
            n = t.nodes.new("ShaderNodeTexCoord")
            n.object = obj
            return n.outputs["Object"]
        zero = t.nodes.new("ShaderNodeCombineXYZ").outputs[0]
        to_lamp = vec("NORMALIZE", vec("SUBTRACT", zero, seen_from(lamp)))
        normal = t.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
        side = vec("DOT_PRODUCT", vec("NORMALIZE", seen_from(body)), to_lamp)
        face = vec("DOT_PRODUCT", normal, to_lamp)
        day = soft(side, -0.10, 0.20)
        for other, radius in blockers:
            away = vec("SUBTRACT", zero, seen_from(other))
            along = vec("DOT_PRODUCT", away, to_lamp)
            miss = vec("LENGTH", vec("SUBTRACT", away, vec("SCALE", to_lamp, scale=along)))
            shade = num("MULTIPLY", soft(miss, radius * 0.75, radius * 1.15, 1.0, 0.0), num("GREATER_THAN", along, 0.0))
            day = num("MULTIPLY", day, num("SUBTRACT", 1.0, shade))
        bright = num("MULTIPLY", day, soft(face, -0.35, 1.0, 0.45, 1.05))
        base = rgb(colour)
        night = [0.10 * c + n for c, n in zip(base, (0.004, 0.007, 0.022))] + [1.0]
        x = t.nodes.new("ShaderNodeMix")
        x.data_type = "RGBA"
        x.clamp_factor = False
        colours = [s for s in x.inputs if s.type == "RGBA"]
        colours[0].default_value, colours[1].default_value = night, base
        t.links.new(bright, x.inputs[0])
        t.links.new(next(s for s in x.outputs if s.type == "RGBA"), e.inputs[0])

    def halo(self, name, colour, strength, fade=None, end=1):
        """A glow on a ball around a lamp: strongest in the middle, nothing at the rim, from every side. It only adds light.
        fade "X", end 1: it dies away towards that end of its own box, for a beam."""
        m = self.flat(name, colour, 1.0)
        m.surface_render_method = "BLENDED"  # the other way is grainy
        t = m.node_tree
        e, out = (next(n for n in t.nodes if n.type == k) for k in ("EMISSION", "OUTPUT_MATERIAL"))
        edge, turn, curve, much, clear, add = (t.nodes.new(n) for n in ("ShaderNodeLayerWeight", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader"))
        edge.inputs["Blend"].default_value = 0.5
        turn.operation, turn.inputs[0].default_value = "SUBTRACT", 1.0
        curve.operation, curve.inputs[1].default_value = "POWER", 1.6 if fade else 3.2
        much.operation, much.inputs[1].default_value = "MULTIPLY", strength
        _link(t, (edge.outputs["Facing"], turn.inputs[1]), (turn.outputs[0], curve.inputs[0]), (curve.outputs[0], much.inputs[0]))
        power = much.outputs[0]
        if fade:
            box, split, ramp, both = (t.nodes.new(n) for n in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeMath"))
            both.operation, ramp.interpolation_type = "MULTIPLY", "SMOOTHSTEP"
            ramp.inputs[3].default_value, ramp.inputs[4].default_value = (1.0, 0.0) if end > 0 else (0.0, 1.0)
            _link(t, (box.outputs["Generated"], split.inputs[0]), (split.outputs["XYZ".index(fade)], ramp.inputs[0]), (ramp.outputs[0], both.inputs[0]), (power, both.inputs[1]))
            power = both.outputs[0]
        _link(t, (power, e.inputs[1]), (e.outputs[0], add.inputs[0]), (clear.outputs[0], add.inputs[1]), (add.outputs[0], out.inputs[0]))
        return m

    def shade(self, name, colour, much=0.72):
        """A soft place behind words, on a flat block: strongest in the middle, nothing at its edges."""
        m = self.flat(name, colour)
        t = m.node_tree
        e, out = (next(n for n in t.nodes if n.type == k) for k in ("EMISSION", "OUTPUT_MATERIAL"))
        split, clear, mix = (t.nodes.new(n) for n in ("ShaderNodeSeparateXYZ", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        _link(t, (t.nodes.new("ShaderNodeTexCoord").outputs["Generated"], split.inputs[0]))
        power = much
        for k in (0, 1):  # 0 at both ends, and flat in the middle
            away, ramp, both = (t.nodes.new(n) for n in ("ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath"))
            away.operation, away.inputs[1].default_value = "PINGPONG", 0.5
            ramp.interpolation_type, both.operation = "SMOOTHERSTEP", "MULTIPLY"
            ramp.inputs[2].default_value = (0.24, 0.42)[k]
            _link(t, (split.outputs[k], away.inputs[0]), (away.outputs[0], ramp.inputs[0]), (ramp.outputs[0], both.inputs[0]))
            if hasattr(power, "node"):
                _link(t, (power, both.inputs[1]))
            else:
                both.inputs[1].default_value = power
            power = both.outputs[0]
        _link(t, (power, mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (e.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0]))
        return m

    def finish(self, obj, material=None, bevel=0.0, line=0.012):
        """Material, smooth shading, rounded edges, and in the ink look the outline (line=0: none)."""
        if material:
            obj.data.materials.clear()
            obj.data.materials.append(material)
        for p in obj.data.polygons:
            p.use_smooth = True
        if bevel:
            b = obj.modifiers.new("round", "BEVEL")
            b.width, b.segments, b.limit_method, b.harden_normals = bevel, 5, "ANGLE", True
        if line and not self.round:
            self._outline(obj, line)
        return obj

    def _outline(self, obj, width):
        """A grown copy that shows only its back faces. It shares the mesh and carries 'outline', so
        the motion check skips it. It stops at the floor, or the line vanishes where things stand."""
        if self._ink is None:
            m = self.flat("Ink", "#2B2440")
            t = m.node_tree
            e = next(n for n in t.nodes if n.type == "EMISSION")
            out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
            g, x, clear = (t.nodes.new(n) for n in ("ShaderNodeNewGeometry", "ShaderNodeMixShader",
                                                   "ShaderNodeBsdfTransparent"))
            _link(t, (g.outputs["Backfacing"], x.inputs[0]), (clear.outputs[0], x.inputs[1]),
                  (e.outputs[0], x.inputs[2]), (x.outputs[0], out.inputs[0]))
            self._ink = m
        shell = bpy.data.objects.new(obj.name + ".ink", obj.data)
        obj.users_collection[0].objects.link(shell)
        shell.parent, shell["outline"], shell.visible_shadow = obj, True, False
        for b in obj.modifiers:
            c = shell.modifiers.new(b.name, b.type)
            if b.type == "BEVEL":
                c.width, c.segments, c.limit_method, c.harden_normals = b.width, b.segments, b.limit_method, True
        grow = shell.modifiers.new("grow", "NODES")
        if width not in self._grow:
            self._grow[width] = self._grow_group(width)
        grow.node_group = self._grow[width]
        for slot in shell.material_slots:
            slot.link, slot.material = "OBJECT", self._ink

    def _grow_group(self, width):
        """Move each point out along its normal, then lift it to the floor if it went below."""
        g = bpy.data.node_groups.new("InkGrow", "GeometryNodeTree")
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        n = g.nodes.new
        gin, out, put = n("NodeGroupInput"), n("NodeGroupOutput"), n("GeometryNodeSetPosition")
        pos, normal, me, info = (n("GeometryNodeInputPosition"), n("GeometryNodeInputNormal"),
                                 n("GeometryNodeSelfObject"), n("GeometryNodeObjectInfo"))
        info.transform_space = "ORIGINAL"
        scale, add, up, down, back = (n("ShaderNodeVectorMath"), n("ShaderNodeVectorMath"),
                                      n("FunctionNodeTransformPoint"), n("FunctionNodeTransformPoint"),
                                      n("FunctionNodeInvertMatrix"))
        scale.operation, scale.inputs["Scale"].default_value = "SCALE", width
        split, high, join = n("ShaderNodeSeparateXYZ"), n("ShaderNodeMath"), n("ShaderNodeCombineXYZ")
        high.operation, high.inputs[1].default_value = "MAXIMUM", self.floor + 0.0015
        _link(g, (normal.outputs[0], scale.inputs[0]), (pos.outputs[0], add.inputs[0]), (scale.outputs[0], add.inputs[1]), (me.outputs[0], info.inputs[0]),
              (add.outputs[0], up.inputs[0]), (info.outputs["Transform"], up.inputs[1]),
              (up.outputs[0], split.inputs[0]), (split.outputs[0], join.inputs[0]), (split.outputs[1], join.inputs[1]),
              (split.outputs[2], high.inputs[0]), (high.outputs[0], join.inputs[2]),
              (info.outputs["Transform"], back.inputs[0]), (join.outputs[0], down.inputs[0]),
              (back.outputs[0], down.inputs[1]), (gin.outputs["Geometry"], put.inputs["Geometry"]),
              (down.outputs[0], put.inputs["Position"]), (put.outputs[0], out.inputs[0]))
        return g

    def lights(self, key_from=(-4, -5, 6), sky="#DCEBFF", dark=False):
        """Warm key from the front, cool fill, rim from behind. Suns, so the size of the set is free."""
        x, y, z = key_from
        if self.name == "real":
            rig = (("Key", (x * 1.2, y, z * 0.75), 4.2, "#FFF1DE", 1.5 if dark else 6, True), ("Rim", (-x * 1.2, -y * 0.5, z * 0.4), 2.6 if dark else 10.0, "#7FA8FF" if dark else "#C4D4FF", 6, True))
            if dark:  # the side away from the strong light stays readable
                rig += (("Fill", (-x, y, -z * 0.35), 0.45, "#A9C2FF", 40, True),)
            ambient, sky = (0.05, "#5A78C8") if dark else (0.3, "#C9D6F2")
        elif self.round:
            rig = (("Key", key_from, 3.8, "#FFE6C4", 11, True), ("Fill", (-x, y, z * 0.5), 0.75, "#CFE0FF", 60, False),
                   ("Rim", (-x * 0.8, -y, z * 0.8), 1.9, "#FFF3E0", 10, True))
            ambient = 0.42
        else:
            rig, ambient, sky = (("Key", key_from, 2.4, "#FFFFFF", 2.5, True),), 0.2, "#FFFFFF"
        for name, where, power, colour, soft, shadow in rig:
            data = bpy.data.lights.new(name, "SUN")
            data.energy, data.color, data.angle = power, rgb(colour)[:3], math.radians(soft)
            data.use_shadow = shadow
            data.shadow_maximum_resolution = 0.002
            data.shadow_filter_radius = 1.5
            obj = bpy.data.objects.new(name, data)
            self.scene.collection.objects.link(obj)
            obj.location = where
            aim(obj, (0, 0, 0))
            floor = bpy.data.objects.get("Backdrop")
            if self.name == "real" and name == "Rim" and floor:  # it draws an edge on the thing, and no second shadow on the floor
                all_but = bpy.data.collections.new("RimSkips")
                all_but.objects.link(floor)
                all_but.collection_objects[0].light_linking.link_state = "EXCLUDE"
                obj.light_linking.receiver_collection = all_but
        world = bpy.data.worlds.new("Sky")
        self.scene.world = world
        t = _nodes(world)
        b, out = t.nodes.new("ShaderNodeBackground"), t.nodes.new("ShaderNodeOutputWorld")
        b.inputs[0].default_value, b.inputs[1].default_value = rgb(sky), ambient
        _link(t, (b.outputs[0], out.inputs[0]))
        if self.name == "real" and not dark:  # two tall white panels that only mirrors see: metal without them is black
            side = t.nodes.new("ShaderNodeSeparateXYZ")
            ramp, only = t.nodes.new("ShaderNodeValToRGB"), t.nodes.new("ShaderNodeMix")
            stops = ((0.0, 0.25), (0.12, 0.25), (0.2, 3.0), (0.38, 3.0), (0.46, 0.3), (0.8, 0.3), (0.86, 1.8), (0.93, 1.8), (1.0, 0.25))  # from the left to the right, and how bright
            while len(ramp.color_ramp.elements) < len(stops):
                ramp.color_ramp.elements.new(0.5)
            for e, (at, v) in zip(ramp.color_ramp.elements, stops):
                e.position, e.color = at, (v, v, v, 1)
            only.inputs[2].default_value = ambient
            half = t.nodes.new("ShaderNodeMath")
            half.operation, half.inputs[1].default_value, half.inputs[2].default_value = "MULTIPLY_ADD", 0.5, 0.5
            _link(t, (t.nodes.new("ShaderNodeTexCoord").outputs["Generated"], side.inputs[0]), (side.outputs[0], half.inputs[0]), (half.outputs[0], ramp.inputs[0]),
                  (t.nodes.new("ShaderNodeLightPath").outputs["Is Glossy Ray"], only.inputs[0]), (ramp.outputs[0], only.inputs[3]), (only.outputs[0], b.inputs[1]))

    def backdrop(self, colour, wall=None, front=-14.0, back=9.0, half=26.0, height=14.0, bend=5.0, pool=False):
        """Floor that curves up into a wall, so there is no hard horizon line. wall: a second colour that
        the floor blends into on the curve. pool: brighter behind the middle of the picture and dark at its edges, wherever the camera stands."""
        row = [(front, self.floor), (back - bend, self.floor)]
        row += [(back - bend + bend * math.sin(a), self.floor + bend * (1 - math.cos(a)))
                for a in (math.tau / 4 * k / 24 for k in range(1, 25))] + [(back, self.floor + height)]
        verts = [(x, y, z) for y, z in row for x in (-half, half)]
        me = bpy.data.meshes.new("Backdrop")
        me.from_pydata(verts, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(row) - 1)])
        obj = bpy.data.objects.new("Backdrop", me)
        self.scene.collection.objects.link(obj)
        obj = self.finish(obj, self.material("Backdrop", colour, rough=0.9), line=0)
        if wall:
            obj.data.materials.append(self.material("BackdropWall", wall, rough=0.9))
            self._blend(obj, colour, wall, bend)
        if pool:
            obj.visible_shadow = obj.visible_glossy = False  # it would stand before the light from behind, and before the bright panels that metal mirrors
            t = obj.data.materials[0].node_tree
            p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
            at, off, ramp, dim = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange", "VectorMath"))
            off.operation, off.inputs[1].default_value = "DISTANCE", (0.5, 0.52, 0)
            ramp.interpolation_type, dim.operation = "SMOOTHSTEP", "SCALE"
            for k, v in enumerate((0.0, 0.62, 1.7, 0.3)):
                ramp.inputs[k + 1].default_value = v
            base = p.inputs["Base Color"]
            if base.is_linked:
                t.links.new(base.links[0].from_socket, dim.inputs[0])
            else:
                dim.inputs[0].default_value = base.default_value[:3]
            _link(t, (at.outputs["Window"], off.inputs[0]), (off.outputs["Value"], ramp.inputs[0]), (ramp.outputs[0], dim.inputs["Scale"]), (dim.outputs[0], base))
        return obj

    def _blend(self, obj, colour, wall, bend):
        """Paint floor to wall by height: a colour ramp in the round look, one step in the ink look."""
        if not self.round:
            for p in obj.data.polygons:
                p.material_index = int(p.center.z > self.floor + bend * 0.03)
            return
        t = obj.data.materials[0].node_tree
        g, xyz, ramp = (t.nodes.new(n) for n in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ",
                                                 "ShaderNodeMapRange"))
        ramp.interpolation_type = "SMOOTHSTEP"
        for key, value in ((1, self.floor + bend * 0.004), (2, self.floor + bend * 0.12)):
            ramp.inputs[key].default_value = value
        blend = t.nodes.new("ShaderNodeValToRGB")
        blend.color_ramp.elements[0].color, blend.color_ramp.elements[1].color = rgb(colour), rgb(wall)
        p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
        _link(t, (g.outputs["Position"], xyz.inputs[0]), (xyz.outputs[2], ramp.inputs[0]),
              (ramp.outputs[0], blend.inputs[0]), (blend.outputs[0], p.inputs["Base Color"]))

    def camera(self, where, target, lens=50, focus=None, blur=1.0, name="Camera"):
        """The scene camera. In the round look, focus (an object) stays sharp and the distance softens;
        blur 0 turns that off. Focus on the subject: a blurred subject is a defect."""
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        self.scene.collection.objects.link(cam)
        cam.location, cam.data.lens = where, lens
        aim(cam, target)
        if self.round and focus and blur > 0:
            cam.data.dof.use_dof, cam.data.dof.focus_object = True, focus
            cam.data.dof.aperture_fstop = 0.45 / blur
        self.scene.camera = cam
        return cam


def glide(cam, to, target, first, last, start_target=None):
    """One slow, eased camera move from where the camera is; keys every frame."""
    start = Vector(cam.location)
    a, b = Vector(start_target or target), Vector(target)
    cam.rotation_mode = "QUATERNION"
    for f in range(first, last + 1):
        k = ease((f - first) / max(1, last - first))
        cam.location = start.lerp(Vector(to), k)
        cam.rotation_quaternion = (a.lerp(b, k) - cam.location).to_track_quat("-Z", "Y")
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)

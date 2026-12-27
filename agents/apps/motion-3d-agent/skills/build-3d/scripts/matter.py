"""Ready materials for the look "real", made of nodes only: nothing is downloaded.

    build(tree, "rock", rgba)        # -> what goes into the output node

Patterns lie in the axes of the part, whose body reaches about 1 from its middle, as in templates.layered.
Relief is made by the renderer: the mesh stays the one that the checks judged.
"""
import math

DEFAULT = {"rock": "#8A5A44", "paste": "#4A4A4E", "gel": "#9FB4C4", "molten": "#FF8A1E", "water": "#7FC4EA", "metal": "#C9CDD3"}  # every name, and its colour when none is given
LIFT = {"rock": 0.1, "paste": 0.022}  # about how far it stands out of its cut face; rock a tenth more at single points. Only the renderer sees it
CLOCK = 5e-6  # metres a second: the unseen shift of a part that tells its material the time; so small that to_blender.prove() holds it for the same place through the longest shot. To change a material in every picture is slow
# ponytail: a molten part that itself moves sideways would stream wildly; give it a clock of its own when a template needs that


def _node(t, kind, inputs=None, **more):
    n = t.nodes.new("ShaderNode" + kind)
    for k, v in more.items():
        setattr(n, k, v)
    for k, v in (inputs or {}).items():
        if hasattr(v, "is_output"):
            t.links.new(v, n.inputs[k])
        else:
            n.inputs[k].default_value = v
    return n


def _math(t, op, a, b=0.0, c=0.0):
    return _node(t, "Math", {0: a, 1: b, 2: c}, operation=op).outputs[0]


def _ramp(t, value, stops):
    """stops: [(where, linear RGBA or one number)]"""
    n = _node(t, "ValToRGB", {0: value})
    while len(n.color_ramp.elements) < len(stops):
        n.color_ramp.elements.new(0.5)
    for e, (at, c) in zip(n.color_ramp.elements, stops):
        e.position, e.color = at, c if hasattr(c, "__len__") else (c, c, c, 1)
    return n.outputs[0]


def _tone(rgba, k, warm=0.0):
    """The same colour, k times as bright; warm > 0 leans it to yellow, < 0 to red."""
    r, g, b, _ = rgba
    return (min(1, r * k), min(1, g * k * (1 + warm)), min(1, b * k * (1 - abs(warm) / 2)), 1)


def _heat(rgba, k):
    """This glow, k = -1 as good as out, 0 as given, 1 at its brightest: yellow, not pink."""
    r, g, b, _ = rgba
    return (r * (1 + 0.45 * k), g + (0.62 * r - g) * k, b * (1 - k) + 0.10 * k * r, 1) if k > 0 else (r * (1 + 0.55 * k), g * (1 + 0.85 * k), b * (1 + 0.9 * k), 1)


def _bent(t, scale, amount):
    """The axes of the part, pushed about by noise, so that no pattern looks regular."""
    at = _node(t, "TexCoord").outputs["Object"]
    n = _node(t, "TexNoise", {"Vector": at, "Scale": scale, "Detail": 4.0}).outputs["Color"]
    off = _node(t, "VectorMath", {0: n, 1: (0.5, 0.5, 0.5)}, operation="SUBTRACT").outputs[0]
    off = _node(t, "VectorMath", {0: off, "Scale": amount}, operation="SCALE").outputs[0]
    return _node(t, "VectorMath", {0: at, 1: off}, operation="ADD").outputs[0]


def _noise(t, at, scale, detail=8.0, rough=0.55, **more):
    return _node(t, "TexNoise", {"Vector": at, "Scale": scale, "Detail": detail, "Roughness": rough, **more})


def _chips(t, at, scale):
    """Flat faces that lean every way, as where stone has split: -> (their height, about -0.7 .. 0.7, one number 0 .. 1 for each face)."""
    n = _node(t, "TexVoronoi", {"Vector": at, "Scale": scale, "Randomness": 1.0})
    off = _node(t, "VectorMath", {0: at, 1: n.outputs["Position"]}, operation="SUBTRACT").outputs[0]
    lean = _node(t, "VectorMath", {0: n.outputs["Color"], 1: (0.5, 0.5, 0.5)}, operation="SUBTRACT").outputs[0]
    return (_math(t, "MULTIPLY", _node(t, "VectorMath", {0: off, 1: lean}, operation="DOT_PRODUCT").outputs["Value"], 2.0 * scale),
            _node(t, "SeparateColor", {0: n.outputs["Color"]}).outputs[0])


def rock(t, rgba, glow):
    """Broken stone: flat faces and sharp chips, a few cracks, and grains for a close view."""
    w = _bent(t, 7.0, 0.05)  # so that no edge is a straight line
    (big, face), (small, chip) = _chips(t, w, 3.0), _chips(t, _bent(t, 16.0, 0.02), 9.0)
    at = _node(t, "TexCoord").outputs["Object"]
    lumps, fine = _noise(t, at, 6.0, 9.0, 0.62).outputs[0], _noise(t, at, 85.0, 5.0, 0.7).outputs[0]
    edge = _node(t, "TexVoronoi", {"Vector": _bent(t, 4.0, 0.16), "Scale": 1.3, "Randomness": 1.0}, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    whole = _math(t, "MINIMUM", _math(t, "MULTIPLY_ADD", edge, 90.0, _ramp(t, _noise(t, at, 2.2, 1.0).outputs[0], [(0.36, 0.0), (0.44, 1.0)])), 1.0)  # 0 in a crack; cracks run out
    high = _math(t, "MULTIPLY_ADD", big, 0.45, _math(t, "MULTIPLY_ADD", small, 0.2, _math(t, "MULTIPLY_ADD", lumps, 0.7, 0.08)))
    tone = _math(t, "MULTIPLY_ADD", face, 0.06, _math(t, "MULTIPLY_ADD", chip, 0.05, _math(t, "MULTIPLY_ADD", fine, 0.75, _math(t, "MULTIPLY_ADD", lumps, 0.55, _math(t, "MULTIPLY_ADD", whole, 0.3, -0.48)))))
    skin = _ramp(t, tone, [(0.1, _tone(rgba, 0.25, -0.1)), (0.38, _tone(rgba, 0.72)), (0.55, rgba), (0.8, _tone(rgba, 1.5, 0.05))])
    return dict(colour=skin, rough=0.88, bump=(_math(t, "MULTIPLY_ADD", fine, 0.05, _math(t, "MULTIPLY_ADD", whole, 0.1, high)), 0.16), lift=(_math(t, "MINIMUM", _math(t, "MAXIMUM", _math(t, "MULTIPLY_ADD", lumps, 2.2, -0.55), 0.0), 1.1), LIFT["rock"]),
                glow=(skin, glow))  # only the lumps are lifted: the edge of a crack or of a face would show the steps of the mesh


def paste(t, rgba, glow):
    """Packed powder or sand: matte and even, with small dents, and single grains for a close view."""
    at = _bent(t, 5.0, 0.05)
    dents = _noise(t, at, 7.0, 5.0, 0.5).outputs[0]
    n = _node(t, "TexVoronoi", {"Vector": _node(t, "TexCoord").outputs["Object"], "Scale": 210.0, "Randomness": 1.0})
    round_, one = _math(t, "SUBTRACT", 1.0, _math(t, "POWER", n.outputs["Distance"], 2.0)), _node(t, "SeparateColor", {0: n.outputs["Color"]}).outputs[0]
    skin = _ramp(t, _math(t, "MULTIPLY_ADD", dents, 0.5, _math(t, "MULTIPLY_ADD", one, 0.34, _math(t, "MULTIPLY", round_, 0.1))), [(0.3, _tone(rgba, 0.62)), (0.52, rgba), (0.72, _tone(rgba, 1.35))])
    return dict(colour=skin, rough=0.95, bump=(round_, 0.0027), lift=(dents, LIFT["paste"]), glow=(skin, glow))


def gel(t, rgba, glow):
    """Soft and wet: light goes a little way in, the skin shines, and specks float in it."""
    at = _bent(t, 2.0, 0.15)
    soft = _noise(t, at, 3.4, 2.0, 0.4).outputs[0]
    speck = _node(t, "TexVoronoi", {"Vector": at, "Scale": 70.0, "Randomness": 1.0}).outputs["Distance"]
    skin = _ramp(t, _math(t, "MULTIPLY_ADD", speck, 0.7, _math(t, "MULTIPLY", soft, 0.35)), [(0.15, _tone(rgba, 0.6)), (0.32, _tone(rgba, 0.85)), (0.6, rgba)])
    return dict(colour=skin, rough=0.25, bump=(soft, 0.35), wet=0.35, glow=(skin, glow))


def water(t, rgba, glow):
    """Clear and wet: what lies behind shows through its middle, its rim is stronger, and the light shines on it."""
    ripple = _noise(t, _node(t, "TexCoord").outputs["Object"], 2.5, 2.0, 0.4).outputs[0]
    return dict(colour=rgba, rough=0.04, bump=(ripple, 0.04), wet=0.0, clear=0.3, glow=(rgba, glow))


def molten(t, rgba, glow):
    """Liquid that shines by its own heat and streams slowly."""
    x = _node(t, "SeparateXYZ", {0: _node(t, "ObjectInfo").outputs["Location"]}).outputs[0]
    time = _math(t, "MULTIPLY", x, 1 / CLOCK)
    w = _bent(t, 2.6, 0.55)
    stream = _node(t, "TexNoise", {"Vector": w, "W": _math(t, "MULTIPLY", time, 0.10), "Scale": 3.2, "Detail": 5.0, "Roughness": 0.5, "Distortion": 1.1}, noise_dimensions="4D")
    wave = _node(t, "TexWave", {"Vector": w, "Scale": 2.4, "Distortion": 7.0, "Detail": 4.0, "Detail Scale": 1.6, "Phase Offset": _math(t, "MULTIPLY", time, 0.55)})
    heat = _math(t, "MULTIPLY_ADD", stream.outputs[0], 0.62, _math(t, "MULTIPLY", wave.outputs["Fac"], 0.38))
    light = _ramp(t, heat, [(0.34, _heat(rgba, -1.0)), (0.48, _heat(rgba, -0.65)), (0.62, _heat(rgba, 0.0)), (0.84, _heat(rgba, 0.7))])
    power = _math(t, "MULTIPLY_ADD", _math(t, "POWER", heat, 3.4), 2.4, 0.1)  # dark red streams, so that a white-hot thing beside it stands out
    return dict(colour=light, metal=0.9, rough=0.22, bump=(heat, 0.03), glow=(light, _math(t, "MULTIPLY", power, 1 + glow)))


def metal(t, rgba, glow):
    """Metal: faint grains, fine scratches; hot, its grains show. glow: how hot it is, 0 cold .. 1 white-hot."""
    at = _node(t, "TexCoord").outputs["Object"]
    if glow:  # hot: calm and even, a little redder where it turns away, so that a ball looks round; a fine rough skin, no grains
        soft, fine = _noise(t, at, 7.0, 5.0, 0.55).outputs[0], _noise(t, at, 55.0, 6.0, 0.7).outputs[0]
        skin = _math(t, "MULTIPLY_ADD", soft, 0.6, _math(t, "MULTIPLY", fine, 0.4))
        turned = _node(t, "LayerWeight", {"Blend": 0.5}).outputs["Facing"]
        heat = _math(t, "MULTIPLY_ADD", skin, 1.3, _math(t, "MULTIPLY_ADD", turned, -2.1, 0.42))
        light = _ramp(t, heat, [(0.0, _heat(rgba, -0.6)), (0.4, _heat(rgba, -0.2)), (0.7, rgba), (1.0, _tone(rgba, 1.0, 0.3))])
        return dict(colour=light, metal=0.4, rough=0.65, bump=(skin, 0.03), glow=(light, _math(t, "MULTIPLY", _math(t, "MULTIPLY_ADD", _math(t, "POWER", _math(t, "MAXIMUM", heat, 0.0), 2.0), 2.6, 0.4), glow)))
    grain = _node(t, "TexVoronoi", {"Vector": _bent(t, 5.0, 0.03), "Scale": 19.0})
    one = _node(t, "SeparateColor", {0: grain.outputs["Color"]}).outputs[0]
    fine = _noise(t, at, 60.0, 4.0).outputs[0]
    skin = _ramp(t, one, [(0.0, _tone(rgba, 0.93)), (1.0, rgba)])
    return dict(colour=skin, metal=1.0, rough=_math(t, "MULTIPLY_ADD", fine, 0.2, 0.18), bump=(fine, 0.0002),
                glow=(rgba, _math(t, "MULTIPLY", _math(t, "MULTIPLY_ADD", one, 0.9, 0.5), glow)))


def picture(t, file):
    """A map of a globe, such as earth.png: twice as wide as high, longitude 0 to the front, the north on top."""
    import bpy
    way = _node(t, "VectorRotate", {"Vector": _node(t, "TexCoord").outputs["Object"], "Angle": math.radians(90)}, rotation_type="Z_AXIS").outputs[0]
    way = _node(t, "VectorMath", {0: way, 1: (1, -1, 1)}, operation="MULTIPLY").outputs[0]
    c = _node(t, "TexEnvironment", {0: way}, image=bpy.data.images.load(file), interpolation="Cubic").outputs[0]
    high = _math(t, "MULTIPLY_ADD", _noise(t, _node(t, "TexCoord").outputs["Object"], 24.0).outputs[0], 0.3, _node(t, "RGBToBW", {0: c}).outputs[0])
    return dict(colour=c, rough=0.62, bump=(high, 0.006), glow=(c, 0.0))


def fit(t, known=(), sticks=False):
    """For parts of any size, which may move: each object says by itself how fine its pattern is ("grain"), how deep its bumps are ("deep"), which piece of it it shows ("spot") and, as the
    blue of its colour, what the time is. So a pebble and a boulder both look like rock, and molten rock that moves does not flicker.
    known: names of nodes to leave alone. sticks: the pattern lies on the skin of a part that changes its shape, and not in space."""
    own = lambda name: _node(t, "Attribute", attribute_type="OBJECT", attribute_name=name).outputs["Fac"]  # noqa: E731
    for n in [n for n in t.nodes if n.name not in known]:
        if n.type == "TEX_COORD":
            ends = [k.to_socket for k in n.outputs["Object"].links]
            at = _node(t, "Attribute", attribute_name="rest").outputs["Vector"] if sticks else n.outputs["Object"]
            near = _node(t, "VectorMath", {0: at, "Scale": own("grain")}, operation="SCALE").outputs[0]
            near = _node(t, "VectorMath", {0: near, 1: _node(t, "Attribute", attribute_type="OBJECT", attribute_name="spot").outputs["Vector"]}, operation="ADD").outputs[0]
            for end in ends:
                t.links.new(near, end)
        elif n.type == "BUMP":
            t.links.new(_math(t, "MULTIPLY", own("deep"), n.inputs["Distance"].default_value), n.inputs["Distance"])
        elif n.type == "BSDF_PRINCIPLED":
            t.links.new(_math(t, "MULTIPLY", own("deep"), n.inputs["Subsurface Scale"].default_value), n.inputs["Subsurface Scale"])
        elif n.type == "OBJECT_INFO":
            for k in list(n.outputs["Location"].links):  # molten(): the way of an unmoved part tells the time
                clock = k.to_node.outputs[0].links[0].to_node
                t.links.new(_node(t, "SeparateColor", {0: n.outputs["Color"]}).outputs[2], clock.inputs[0])
                clock.inputs[1].default_value = 1.0
                t.links.remove(k)


def build(t, kind, rgba, glow=0.0, file=None, relief=0.0):
    """The nodes of a material. Returns what goes into the output node: (surface, displacement or None)."""
    m = picture(t, file) if kind == "picture" else {"rock": rock, "paste": paste, "gel": gel, "water": water, "molten": molten, "metal": metal}[kind](t, tuple(rgba), glow)
    light, power = m["glow"]
    p = _node(t, "BsdfPrincipled", {"Base Color": m["colour"], "Metallic": m.get("metal", 0.0), "Roughness": m["rough"], "Specular IOR Level": 0.4,
                                    "Normal": _node(t, "Bump", {"Strength": 1.0, "Distance": m["bump"][1], "Height": m["bump"][0]}).outputs[0],
                                    "Emission Color": light, "Emission Strength": power,
                                    **({"Coat Weight": 1.0, "Coat Roughness": 0.06, "Subsurface Weight": m["wet"], "Subsurface Scale": 0.05} if "wet" in m else {})})
    lift = "lift" in m and relief and _node(t, "Displacement", {"Height": _math(t, "MULTIPLY", m["lift"][0], _node(t, "Attribute", attribute_name="torn").outputs["Fac"]), "Midlevel": 0.0, "Scale": m["lift"][1] * relief}).outputs[0]
    if "clear" in m:  # how solid it is where it faces us; a real bend of the light would need many more samples
        rim = _math(t, "POWER", _node(t, "LayerWeight", {"Blend": 0.5}).outputs["Facing"], 2.5)
        shine = _node(t, "BsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": m["rough"]}).outputs[0]
        body = _node(t, "MixShader", {0: _math(t, "MULTIPLY_ADD", rim, 0.6, m["clear"]), 1: _node(t, "BsdfTransparent").outputs[0], 2: p.outputs[0]}).outputs[0]
        return _node(t, "MixShader", {0: _math(t, "MULTIPLY_ADD", rim, 0.3, 0.06), 1: body, 2: shine}).outputs[0], None
    return p.outputs[0], lift or None

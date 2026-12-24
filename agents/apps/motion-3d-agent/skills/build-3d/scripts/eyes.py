"""Eyes for any character: a ball, a pupil that slides over it, and a lid that turns over it.

    eye = Eye(look, "EyeL", parent=head, at=(-.16, -.42, 1.0), size=(.10, .08, .13), lid=skin)
    eye.pose(frame, look=(x, z), blink=0..1)     # look: -1..1 to the character's left/right and up/down

Every part only turns about the eye's centre, so the lash cannot leave the lid and the pupil cannot
leave the eye. The eye faces -Y before its parent turns it. Give turn and tilt (radians) the slope of
the head there, and keep the middle size small, or the eye bulges in the side view.
"""
import math

import bpy


def _cap(radius, angle, rings=16, n=48, inner=0.0):
    """Part of a sphere about -Y, from inner to angle degrees off the axis."""
    verts, faces = [], []
    for k in range(rings + 1):
        a = math.radians(inner + (angle - inner) * k / rings)
        for i in range(n):
            b = math.tau * i / n
            verts.append((radius * math.sin(a) * math.cos(b), -radius * math.cos(a), radius * math.sin(a) * math.sin(b)))
    for k in range(rings):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    return verts, faces


def _lash(radius, thick, spread=78, n=40, m=10):
    """A tapered tube along the lower rim of the shut lid."""
    verts, faces = [], []
    for i in range(n + 1):
        a = math.radians(-90 - spread + 2 * spread * i / n)
        r = thick * math.sin(math.tau / 2 * i / n) ** 0.6 + 1e-5
        for j in range(m):
            b = math.tau * j / m
            d = radius + r * math.cos(b)
            verts.append((d * math.cos(a), r * math.sin(b), d * math.sin(a)))
    for i in range(n):
        for j in range(m):
            k = (j + 1) % m
            faces.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
    return verts, faces


class Eye:
    OPEN, SHUT = -158, -52  # degrees the lid turns about X
    LOW, HIGH = 170, 123  # the lower lid rises to meet it; both hinge at the eye's corners, so no white shows

    def __init__(self, look, name, parent, at, size, lid, white=None, dark=None, glint=None, pupil=34, turn=0.0, tilt=0.0):
        self.name = name
        white = white or look.material(name + "White", "#FFFFFF", rough=0.25)
        dark = dark or look.material(name + "Dark", "#241F3A", rough=0.15)
        lash = look.flat(name + "Lash", "#241F3A")  # unlit: a glossy lash shows a light line when shut
        glint = glint or look.flat(name + "Glint", "#FFFFFF")
        self.root = self._empty(name, parent, at)
        self.root.scale, self.root.rotation_euler = size, (-tilt, 0, turn)
        self.gaze, self.lids = self._empty(name + "Gaze", self.root), self._empty(name + "Lids", self.root)
        for part, shape, mat, holder in (("Ball", _cap(1.0, 180), white, self.root),
                                         ("Pupil", _cap(1.018, pupil), dark, self.gaze),
                                         ("Lid", _cap(1.075, 90), lid, self.lids),
                                         ("Lash", _lash(1.075, 0.05), lash, self.lids)):
            self._mesh(look, name + part, shape, mat, holder)
        self.lower = self._mesh(look, name + "Lower", _cap(1.07, 90), lid, self.root)
        g = self._mesh(look, name + "Glint", _cap(1.035, 9), glint, self.gaze)
        g.rotation_euler = (math.radians(-14), 0, math.radians(12))

    @staticmethod
    def _empty(name, parent, at=(0, 0, 0)):
        o = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(o)
        o.parent, o.location = parent, at
        return o

    @staticmethod
    def _mesh(look, name, shape, mat, parent):
        me = bpy.data.meshes.new(name)
        me.from_pydata(shape[0], [], shape[1])
        me.update()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = parent
        return look.finish(o, mat, line=0)

    def pose(self, frame, look=(0.0, 0.0), blink=0.0):
        x, z = (max(-1.0, min(1.0, v)) for v in look)
        shut = max(0.0, min(1.0, blink))
        self.gaze.rotation_euler = (math.radians(-22 * z), 0, math.radians(26 * x))
        self.lids.rotation_euler.x = math.radians(self.OPEN + (self.SHUT - self.OPEN) * shut)
        self.lower.rotation_euler.x = math.radians(self.LOW + (self.HIGH - self.LOW) * shut)
        for o in (self.gaze, self.lids, self.lower):
            o.keyframe_insert("rotation_euler", frame=frame)

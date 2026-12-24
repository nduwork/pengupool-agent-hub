# Look

`scripts/looks.py` sets the renderer, materials, light, backdrop and camera for any subject. Put the
scripts folder on `sys.path` in `build_scene.py` and use it instead of setting these by hand.

| Preset | Use |
| --- | --- |
| `round` | The default. Soft shading, rounded edges, warm key, cool fill, rim light, soft contact shadows, a softly blurred distance |
| `ink` | Only when the brief asks for a flat, drawn look: stepped colour and outlines |

```python
from looks import Look, glide
from eyes import Eye
look = Look("round", floor=0.0)
skin = look.material("Skin", "#2FB7A8")
look.finish(body, skin)                      # smooth, and outlined in the ink look
look.finish(box, wood, bevel=0.03)           # every hard edge gets a bevel
look.lights()
look.backdrop("#F2D9A6", wall="#8CCDEA")     # floor colour, then wall or sky colour
cam = look.camera((0, -7, 1.9), (0, 0, 0.8), focus=body)
glide(cam, (0.5, -6, 1.9), (0.3, 0, 0.8), 1, 168)
eye = Eye(look, "EyeL", head, at=(-.16, -.42, 1.0), size=(.10, .05, .13), lid=skin,
          turn=-.36, tilt=.24)               # the slope of the head there
eye.pose(frame, look=(0.5, 0.1), blink=0.0)
```

1. Create `Look` before any material.
2. Focus on the main subject. A blurred subject is a defect; a second subject must stand at about the
   same distance or `blur` must go down.
3. Give the set real depth: something near, the subject, and something far.
4. Turn shadows off (`visible_shadow`) for clouds and anything else meant to be far away. Their
   shadows land on the backdrop.
5. One slow camera move per shot, with `glide`. No cut to hide a fault.
6. `Eye` has a real lid. Never squash an eye to blink it. Match `turn` and `tilt` to the head, or the
   eye bulges in the side view.
7. Keep brows short and level, with the inner end a little higher. Slanted brows and a side glance
   read as smug.
8. Check a still with every eye open, half shut and shut, and one at each end of the camera move.
9. Show an encyclopedia object's true order and proportions. When a part is enlarged to be visible,
   say so in the report and the video's description.

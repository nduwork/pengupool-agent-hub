# Look

`scripts/looks.py` sets the renderer, materials, light, backdrop and camera for any subject. With a
`scene.py`, `to_blender.py` calls it for you: choose the preset with `Stage(look="round")`, and only the
rules below matter. In a hand-written `build_scene.py`, put the scripts folder on `sys.path` and call it
as shown.

| Preset | Use |
| --- | --- |
| `round` | The default. Soft shading, rounded edges, warm key, cool fill, rim light, soft contact shadows, a softly blurred distance |
| `real` | Real materials, one strong light, an edge of light from behind, slower to render. For `space` and `studio` only for now: the other places throw their colour on the materials, and the check warns. Words stand open, without a plate. Between two cuts the camera moves slowly in and to the right by itself: add no move of your own. The templates `layers`, `exploded`, `process`, `mechanism` and `sizes` turn it on when a part has a material of `matter.py`; do not set it by hand |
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

1. By hand: create `Look` before any material.
2. Focus on the main subject. A blurred subject is a defect; a second subject must stand at about the
   same distance or `blur` must go down.
3. Give the set real depth: something near, the subject, and something far.
4. Turn shadows off (`visible_shadow`) for clouds and anything else meant to be far away. Their
   shadows land on the backdrop.
5. One slow camera move per shot, with `glide`, or `st.camera` and `X.zoom` in a `scene.py`. No cut to hide a fault.
6. `Eye` has a real lid. Never squash an eye to blink it. Match `turn` and `tilt` to the head, or the
   eye bulges in the side view.
7. Keep brows short and level, with the inner end a little higher. Slanted brows and a side glance
   read as smug.
8. Check a still with every eye open, half shut and shut, and one at each end of the camera move.
9. Show an encyclopedia object's true order and proportions. When a part is enlarged to be visible,
   say so in the report and the video's description.
10. Labels hang just in front of the lens, so lens blur would soften them: leave `focus` out in a shot
    with labels, and get depth from size, overlap and paler far things instead.
11. Look straight at the back wall, or the horizon slants. To see a subject from the side, turn the
    subject; to add life, slide the camera and its aim together.
12. Calm water, glass and polish mirror bright things and labels as odd spots. Keep them at `rough` 0.5
    or more unless the mirror image is wanted.
    The materials of the look `real`, and when to use which: the table in [templates.md](templates.md).
13. Give inner parts and cut faces strong, plain colours and the surroundings quiet ones, so the eye
    goes to what is explained.

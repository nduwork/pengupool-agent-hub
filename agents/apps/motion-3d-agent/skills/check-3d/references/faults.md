# Faults: how to spot and fix them

"Exact" may block. "Hint" only warns. Rules 1-9 and 11-15 come from `check.py`, 10 and 16-21 from `build-3d`'s
`preflight.py`, 22-26 from `frames.py`, 27 from `sources.py` of `plan-3d`, 28 from `preflight.py`. "Eye" means a question about the sheets.
Each printed fault has its own `cause:` and `change:` lines; this table is the overview.

## Shape and parts

| Fault | Found by | Fix |
| --- | --- | --- |
| Hole, fold or inside-out part; dark patches | 16, exact | Rebuild with `shapes.py`; reverse the faces |
| Part floating beside its body | 17, exact if boxes are apart, else hint | Move it in until it overlaps by a few centimetres |
| One side unlike the other | 18, hint | Build the left and mirror it; ignore if meant |
| Surfaces flicker against each other | 19, hint | Set one 2 mm proud, or remove the hidden one |
| Part slides off its carrier | 7, exact | Parent it |
| Seam or dent where limbs join | Eye: four views | One smooth `union` before `skin`; larger blend |
| Flat, empty or unfinished side | Eye: four views | Finish it, whether or not the shot shows it |

## Face

| Fault | Found by | Fix |
| --- | --- | --- |
| Patch dips under the curved face half way through a move | `shapes.patch` raises it; eye: still at half | A larger `lift`, a smaller patch |
| Brows vanish under a hat, mouth covers the belly | Eye: a still at each control's extreme | Smaller range; move the neighbour |
| Tongue or teeth show through a shut mouth | Eye: every control at 0 | Shrink it to a `dot` when shut |
| Pupil or glint leaves the eye | Eye: look -1 and +1 | Use `Eye`; less travel |
| Blink squashes the eye, or the lash leaves the lid | Eye: blink half shut and shut | Use `Eye`: lid and lash turn together |
| Body moves with the voice | 6, exact | Drive only face patches, with `st.talk` |
| Label comes before or after its word | Eye: play it with sound | Star the word in `lines.json` and take its frame from `voice.json` |
| Mouth never opens, or is late | Eye: a still at the loudest frame; play it with sound | Raise `span`; move the curve one or two frames earlier |

## Motion and physics

| Fault | Found by | Fix |
| --- | --- | --- |
| Floats above or sinks into its support | 1, exact | Set the height from its lowest point |
| Nothing holds it up | 1, exact; 10, hint, when no rule names it | Give it a support, or declare why not |
| Hangs in the air in a throw or fall | 1 and 4, exact | `motion.fall`, `motion.hop` |
| Foot slides or sinks | 11, exact | `motion.gait`: feet are planted, the body passes over |
| Knee or elbow bends backwards | 12, exact | Swap the bend direction; bring the target nearer |
| Wheel slips or spins the wrong way | 2, exact | `motion.roll` |
| Moves sideways or backwards | 3, exact | Turn it along its path with `motion.along` |
| Passes through something | 8 and 9, exact | Move the path; or list the pair in `may_touch` |
| Carried thing drifts in the hand | 7 with `frames`, exact | `st.carry` |
| Squash changes the volume | 13, exact | `motion.keep_volume` |
| Jumps in one frame | 14, hint | Look for a wrapped angle or two keys on one frame |
| Stiff start, stop or turn | Eye: strips | `motion.track`, `motion.act`; let hair, tails and ears follow late |
| Everything moves in step | Eye: strips | Offset by a few frames |

## Change of shape or look

| Fault | Found by | Fix |
| --- | --- | --- |
| Gets larger where scene.py says smaller, or turns inside out | 28, exact | Correct `X.reshape`; let no other motion change its size |
| Collapses or folds on the way to its new shape | 28, hint; exact when it is inside out | Turn it with `st.spin` or `st.move`; or two smaller changes, one after the other |
| New look covers another share than scene.py says | 28, exact | Take other changes of its size out of that step; if it stays, stop and report |
| Change too small, too quick, or old and new look alike | 28, hint | More of it, more time, another colour |

## Picture

| Fault | Found by | Fix |
| --- | --- | --- |
| Subject cut off, tiny, or the camera inside it | 20, exact; size is a hint | `st.fit` |
| Horizon slants by more than 1 degree, or the picture leans | 20, hint | Rule 11 of `build-3d`'s `references/look.md`; set the camera only with `st.camera` or `X.zoom` |
| Shadow or part of a thing enters before the thing should | Eye: first frame | Start further out: a shadow counts as in the picture |
| Label off the safe area, touching another, pale, tiny, too short, over the subject, or pointing at something hidden | 21, exact or hint | Move it, shorten it, show it longer |
| Scene washed out or one flat colour | Eye: first still | Check dim and glow are 0; use `looks.py`'s light |
| Ink line cut off at the floor | Eye: feet and wheels, ink look | Pass the floor height to `Look` |
| Shadow edge stepped or busy | Eye: shadows, moving | Softer key light, or fewer small parts casting shadows |
| Invisible part leaves black marks | Eye: a still during each fade | Hide it once wholly clear; `to_blender.py` does |
| Missing, cut-off or odd-sized frame | 22, exact | Render that frame again |
| Blank frame | 23, exact | Check the camera, the range and the light |
| Dark spot under a sun, lamp or label that casts no shadow | Eye: shiny surfaces | It is a mirror image: a rougher surface. `to_blender.py` keeps labels out |
| A light, symbol, arrow or bead casts a shadow | 19, hint | Leave `shadow` unset in `st.add`; it decides |
| Arrow starts or ends beside what it describes, or crosses it | 20, hint | Give `ends`; show it before the thing moves along it |
| Magenta, burnt out or black areas | 24, hint | Missing image or shader; lower the light |
| Frozen frames | 25, hint | Expected in a hold: accept it and name the hold |
| One frame flashes | 26, hint | Look for flicker (19) or a part with one bad key |

## Truth

| Fault | Found by | Fix |
| --- | --- | --- |
| Wrong count, order, size, direction, rate or sequence | 15, exact | Fix the scene, not the fact |
| Label's marker hides a tiny part | 21, hint | Move the camera closer, or point beside it |
| Label points at the wrong part, or says another number than its fact | 21, hint | Fix the label; or name the part in the fact |
| Subject at the wrong size, or squashed | 15 with `ratio`, exact; 20 with `tall`, hint; 10 when neither is given | Fix the scale; for a round thing use `"size": "all"` |
| Inner part pokes out of the outer one | 15 with `inside`, exact | Move or shrink it |
| Label covers scenery that is itself the subject | 21, hint, when a fact or `in_frame` names it | Move the label |
| Page does not say what the row quotes, or its number | 27, hint | Another page, or no claim |
| Claim without a source, or a label no fact covers | 15 and 27, exact | Open a source, or drop the claim |
| Simplified without saying so | 15, exact when marked; else eye | Add the note, and a label if not to scale |

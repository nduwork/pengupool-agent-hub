#!/usr/bin/env python3
"""Say in plain words what a fault means and the exact change to try.

Usage: advice.py --selftest      (physics.report and frames.report add these lines to every fault)
The selftest reads the other scripts and fails when one of them can print a fault or an error that has no row here.
"""
import ast
import difflib
import glob
import inspect
import itertools
import linecache
import os
import re
import sys

ADD = 'st.add("{what}", ...)'
SEE = "Look at this frame. "

# (rule number, pattern in the measured text, likely cause, change to try). First match wins.
# {what} the thing, {a} and {b} its two halves in "a and b", {frame}, and the pattern's named groups.
FAULTS = [
    (1, r"^\+(?P<n>[\d.]+) m from (?P<on>.+)", "It floats {n} m above what should hold it up ({on}).",
     "scene.py: take {n} off the z of {what} on this frame: at=(x, y, z) in " + ADD + ', or z= in st.move("{what}", ...). If it is meant to be in the air then, give those frames their own entry in "support" in checks.json, such as {{"object": "{what}", "on": "jumps", "frames": [first, last]}}.'),
    (1, r"^-(?P<n>[\d.]+) m from (?P<on>.+)", "It sinks {n} m into what should hold it up ({on}).",
     "scene.py: add {n} to the z of {what} on this frame: at=(x, y, z) in " + ADD + ', or z= in st.move("{what}", ...).'),
    (1, r"not over (?P<on>.+)", "It is beside {on}, not on top of it.",
     'scene.py: move the x and y of {what} until its middle is above {on}. Or, if something else holds it up, write that name as "on" in "support" in checks.json.'),
    (1, r"tolerance of", '"tolerance" is more than a tenth of the height of {what}, so a gap would not be seen.',
     'checks.json: set "tolerance": {{"metres": 0.003, "degrees": 1.0}}, or smaller. Never raise it to make a rule pass.'),
    (1, r"falling curve", '"support" says it is thrown, but its height does not follow gravity.',
     'scene.py: z, landing = fall(st.frames, st.fps, f0, drop) and st.move("{what}", z=ground + z); for a throw upwards, hop(st.frames, f0, f1, height). Both are in motion.py.'),
    (1, r"nothing declared", 'From this frame on, no entry in "support" covers {what}.',
     'checks.json: add {{"object": "{what}", "on": <height or name>, "frames": [{frame}, <last frame>]}} to "support".'),
    (2, r"", "The wheel turns more or less than the distance it travels.",
     'scene.py: st.move("{what}", ry=roll(st.path("{what}"), yaw, radius)), with roll from motion.py, after the vehicle has its motion. "radius" in "wheels" in checks.json is the same number as in the wheel\'s shape.'),
    (3, r"", "The vehicle slides sideways or backwards.",
     'scene.py: at, yaw, climb = along(points, drive(st.frames, f0, f1, distance)) from motion.py, then st.move("{what}", x=at[:, 0], y=at[:, 1], rz=yaw). If it really reverses, list the frames as "reversing": [[first, last]] in "vehicles" in checks.json.'),
    (4, r"did not fall", "It stops, waits or rises during the frames declared as a fall.",
     'scene.py: z, landing = fall(st.frames, st.fps, f0, drop) and st.move("{what}", z=ground + z). checks.json: "frames" in "falling" is [f0, landing].'),
    (4, r"from where it lands", "It lands at another height or on another frame than declared, or passes below the ground first.",
     'checks.json: "frames" in "falling" ends on the landing frame that fall() returned, and "lands_at" is the height of its lowest point there. If those are right, correct z of {what} in scene.py by the number printed.'),
    (5, r"", "The liquid stands still or runs the wrong way on this frame.",
     'scene.py: give {what} a steady motion along "direction" with st.move or X.flow. If it flows only for a while, add "frames": [first, last] to its entry in "liquid" in checks.json.'),
    (6, r"", "The voice moves something that is not the face.",
     'scene.py: use the mouth curve only in st.talk([("<face patch>", "<key>")], curve). Take it out of every st.move, st.key and st.camera that touches {what}. If {what} is a face control, add it to "talking" in checks.json.'),
    (7, r"", "{a} drifts away from {b}, which should carry it.",
     'scene.py: st.add("{a}", ..., parent="{b}") for something fixed; st.carry("{a}", "{b}", f0, f1) for something picked up. checks.json: "frames" in "attached" covers only the time it is held.'),
    (8, r"", "{a} and {b} pass through each other.",
     'scene.py: move one of them away on this frame by its size there. If they are meant to touch, add ["{a}", "{b}"] to "may_touch" in checks.json.'),
    (9, r"", "One of {a} and {b} is wholly inside the other.",
     'scene.py: move it out. If it belongs inside, add ["{a}", "{b}"] to "may_touch" in checks.json.'),
    (10, r"holds it up", 'No list in checks.json says what holds {what} up, so nobody checks whether it floats.',
     'checks.json: add {{"object": "{what}", "on": 0.0}} to "support": "on" is the height or the name of what is under it, or one of flies, swims, floats, space, jumps.'),
    (10, r"whole does not name it", "{what} is made of several parts, and one could hang loose without being seen.",
     'checks.json: add {{"object": "{what}"}} to "whole". If its parts really move apart, add {{"object": "{what}", "apart": "<why>"}} instead.'),
    (10, r"how big", "Nothing says how big {what} should be, so a wrong size would pass.",
     'checks.json: add "tall": <its planned height in metres> to {what} in "in_frame".'),
    (11, r"under the ground", "The foot goes through the ground.",
     'scene.py: take the height of {what} from gait(...)["feet"][leg][1] in motion.py, and add the distance from the pivot of the foot down to its sole.'),
    (11, r"slides", "The foot moves while it stands on the ground.",
     'scene.py: use gait(...) from motion.py: x of {what} from ["feet"][leg][0], x of the body from ["body"]. Do not add any other motion to the foot.'),
    (11, r"needs", "Too few feet are on the ground for this gait.",
     'scene.py: use gait(...) with duty=0.62 for a walk. checks.json: "gait" is "run" if all feet may leave the ground, "stand" if none may.'),
    (12, r"joint opens", "{a} and {b} should stay together at one point, but come apart. Compare the two sizes of the gap. The same: a point in JOINTS is wrong. Not the same: the motion is wrong.",
     'scene.py: for a wrong point, correct it in JOINTS, in the numbers of its own mesh. For a wrong motion, correct the st.move of {a} or {b}, so that both points are at one place in every step.'),
    (12, r"bent", "The joint bends further than it can, or backwards.",
     'scene.py: turn the sign of the angle of {what}, or bring what it reaches for nearer. checks.json: "degrees" in "joints" is [lowest, highest] about its own axis; rest is 0.'),
    (12, r"off its hinge", "The joint also turns about another axis than its own.",
     'scene.py: drive only one of rx, ry, rz of {what}, the one named as "axis" in "joints". For a shoulder or a hip, add "hinge": false there.'),
    (13, r"", "It grows or shrinks when it is squashed.",
     'scene.py: z = squash(st.frames, <hit frame>); w = keep_volume(z); st.move("{what}", sx=w, sy=w, sz=z). Both are in motion.py.'),
    (14, r"", "It moves much further in this one frame than in the frames beside it.",
     'scene.py: look in the st.move calls of {what} for two keys on one frame, or an angle that goes from 359 back to 0 degrees (use np.unwrap). If it is meant to blink from place to place, add "{what}" to "may_jump" in checks.json.'),
    (15, r"its words say", "The caption or the spoken line names one event, and the picture shows another. Two events in EVENTS may be in each other's place.",
     'scene.py: look at EVENTS and at the caption of this step in STEPS, and make them name the same event. If the line speaks of both on purpose, say so when you answer this warning.'),
    (15, r"does not say what was changed", 'The fact is marked as changed, but "note" is missing.',
     'checks.json: add "note": "<what differs from the real thing>" to fact {what}.'),
    (15, r"no label on the screen", "The viewer is not told that this is not to scale.",
     'scene.py: X.label(st, "Note", "Not to scale", (0.85, 0.07)). checks.json: "labels": ["Note"] in fact {what}.'),
    (15, r"the word 'scale'", 'The labels of this fact do not contain the word "scale".',
     'scene.py: put "not to scale" in the text of one of the labels that fact {what} lists.'),
    (15, r"^label .* is not in the scene", 'The fact lists a label that scene.py does not make.',
     'checks.json: "labels" in fact {what} holds the first name given to X.label(st, "<name>", ...). Correct the spelling, or make the label.'),
    (15, r"a note says what differs", "A row that only notes a difference from life cannot also be true to life.",
     'facts.json: write "shown": "simplified" or "not to scale" in that row, or give it a source and take "check": "note" out.'),
    (15, r"^the caption .* says .* times", "The caption compares two sizes, and the numbers in the fact sheet say something else.",
     'Correct the words, the same way in the scene and in the fact: "almost three", "about half", "more than twice". If the caption means another comparison, accept the warning and say which.'),
    (15, r"no exact check", "A number cannot decide this fact, so somebody must compare the picture with the source.",
     'Open the source of fact {what} and compare it with the still. When they agree, accept this warning and say what you compared.'),
    (15, r"^(?P<n>\d+) of (?P<p>.+), should be (?P<m>.+)", "{n} matching parts can be seen, not {m}.",
     'scene.py: make exactly {m} visible parts whose names match {p}. If they are shown only for a while, add "frames": [first, last] to the check of fact {what}. Change "equals" only if the source says so.'),
    (15, r"does not come after", "The order in the scene is not the order in the fact.",
     'scene.py: move the parts into the order of "names" in fact {what}. If the order holds only for a while, add "frames": [first, last] to its check.'),
    (15, r"along [XYZ], should be", "It has the wrong size along that side.",
     'scene.py: change the size of the first thing in "of" along that side, in its shape or with sx, sy, sz, until it is "equals" times the second.'),
    (15, r"squashed", "Its longest side is right, but another side is not: it may be flattened.",
     'checks.json: add "size": "all" to the check of fact {what} if both have the same shape, or "size": "X", "Y" or "Z" for the side that counts.'),
    (15, r"turns .* times as fast", "The two turn at the wrong speeds, or in the wrong directions.",
     'scene.py: multiply the turning speed of the second thing in "of" by "equals" of fact {what} and use that for the first. A negative "equals" means opposite directions.'),
    (15, r"times .*, should be", "The size or distance is wrong compared with the other thing. If it is right on some frames only, a part that moves, such as a spinning blade, changes the size.",
     'scene.py: if a part of it moves, hold that part still while the sizes are compared. If not, change the size (or the distance) of the first thing in "of" until it is "equals" times the second. X.to_scale gives sizes from true ones.'),
    (15, r"does not move", "It stands still during the frames of the fact.",
     'scene.py: give it motion with st.move in those frames, or correct "frames" in the check of fact {what}.'),
    (15, r"moves the wrong way", "In those frames it goes in another direction than the fact says: its path is wrong, or it goes that way in another step.",
     'First the timing: scene.py, does it move in the step that the check names? Correct st.during(<step>, from, to), or "step" in the check. Only when the step is right, turn its motion round. In "way", +X is right, +Y is away from the camera, +Z is up.'),
    (15, r"the wrong way or not at all", "In those frames it turns the other way or does not turn: the angle is wrong, or it turns in another step.",
     'First the timing: scene.py, does it turn in the step that the check names? Then the direction: change the sign of its angle (rz for the upright axis). "sense": 1 is counter-clockwise seen from the tip of "about".'),
    (15, r"^(?P<o>.+) reaches (?P<n>.+) degrees", "{o} is not at that place while the line speaks about it: it comes too late or leaves too early.",
     "EVENTS first: does this event belong to the step whose caption speaks of it? Without EVENTS, in scene.py: turn or move {o} so that it gets there before the middle of that step, and stays there until the step ends."),
    (15, r"never changes", "One thing in the sequence never moves or appears.",
     'scene.py: give it motion with st.move or let it appear with X.appear. If a larger thing carries it, add "on": "<that thing>" to the check of fact {what}.'),
    (15, r"starts at frame", "It starts too early.",
     'scene.py: start its motion later than the one before it in "names" of fact {what}.'),
    (15, r"^.+ (crosses|does not cross) ", "A part is on the wrong side of the line, or does not reach it.",
     'scene.py: move the part until it crosses the middle of "at" when "equals" is true, or stays clear of it when false.'),
    (15, r"is outside|is not inside", "The inner thing sticks out of the outer one.",
     'scene.py: make the inner thing smaller or move it to the middle of the outer one. For an open container such as a cup, add "opening": true to the check of fact {what}.'),
    (15, r"does not end where it began", "The cycle does not close.",
     "scene.py: give its motion the same value on the last frame as on the first, for example as the last key of track()."),
    (15, r"belongs to no fact", "A label says something that no fact backs up.",
     'checks.json: add "{what}" to "labels" of the fact it states. If it is only a name or a title, add "{what}" to "plain_labels".'),
    (16, r"pinched", "The surface touches itself along a sharp rim.",
     "scene.py: use a wider k in S.union or S.cut, or a smaller cell in S.skin, for {what}."),
    (16, r"one or three faces", "The surface has a hole, or a face too many.",
     "scene.py: build {what} with S.skin, S.lathe, S.tube, S.block, S.ball, S.prism or S.strip: they are always closed. For S.lathe the radius is 0 at both ends. For S.skin the box lo..hi is larger than the shape."),
    (16, r"inside out|opposite ways", "Faces of the surface point the wrong way.",
     "scene.py: list the profile of S.lathe from bottom to top. Do not write faces by hand."),
    (16, r"crushed", "Some faces have no area.", "scene.py: remove repeated points from the outline or path of {what}."),
    (16, r"scale of zero", "A scale of 0 or below turns it inside out.",
     'scene.py: keep sx, sy, sz of {what} at 0.02 or more, and hide it with X.appear(st, "{what}", f0, f1).'),
    (17, r"", "{a} does not touch the rest of {b}.",
     'scene.py: move {a} towards the part beside it until they overlap by 0.02 m. If the parts are apart on purpose, add "frames": [first, last] or "apart": "<why>" to {b} in "whole" in checks.json.'),
    (18, r"", "The left and the right part are not mirror images.",
     'scene.py: use the same shape for "{what}.L" and "{what}.R", at the same place with the sign of x turned. If they differ on purpose, accept the warning and say why.'),
    (19, r"share a flat plane", "Two surfaces lie in the same place and will flicker.",
     "scene.py: move one of {a} and {b} by 0.002 m, so that it stands clear of the other."),
    (19, r"casts a shadow", "Something that shines, or is only a symbol, throws a shadow.",
     "scene.py: take shadow=True out of " + ADD + "."),
    (20, r"no camera", "scene.py never sets a camera.",
     'scene.py: before the labels, add at, aim = st.fit(["<main subject>"]) and st.camera(at, aim).'),
    (20, r"m tall, planned", 'Its height in the scene is not the "tall" in checks.json.',
     "scene.py: change the size of the shape until the height is as planned. Change \"tall\" only if the plan was wrong."),
    (20, r"reaches the camera", "It comes too close to the camera, or goes behind it.",
     'scene.py: at, aim = st.fit(["{what}"], margin=0.12), then st.camera(at, aim). st.fit looks at the whole shot.'),
    (20, r"^spans", "Part of it leaves the picture: 0.00 is the left or bottom edge, 1.00 the right or top one.",
     'scene.py: add "{what}" to the names in st.fit([...]) and use a larger margin, such as 0.15. If it should leave the picture, add "frames": [first, last] to its entry in "in_frame" in checks.json.'),
    (20, r"^only", "It is very small in the picture.",
     'scene.py: name fewer things in st.fit([...]) or use a smaller margin, so that the camera comes closer.'),
    (20, r"tilted sideways", "The camera leans.", "scene.py: set the camera only with st.camera or X.zoom, never with st.move(\"Camera\", ...)."),
    (20, r"horizon slants", "The camera looks at the back wall from an angle.",
     'scene.py: use side=-90 in st.fit, and turn the subject instead: st.move("<subject>", rz=...).'),
    (20, r"^shows before (?P<o>.+?) does", "An arrow, a bead or an eye is in the picture before the thing it hangs on.",
     'scene.py: hide it until then: give X.wind, X.flow or X.wire f0=<the frame on which {o} comes>, or call X.appear(st, "{what}", <that frame>) as the last line about it. If it must come first, such as vapour before its cloud, say so when you answer this warning.'),
    (20, r"never shown", "The arrow is hidden during the whole shot.", 'scene.py: correct f0 and f1 in X.arrow(st, "{what}", ...).'),
    (20, r"no start and end", "Nothing says what the arrow leaves and reaches.",
     'scene.py: add ends=("<from>", "<to>") to X.arrow(st, "{what}", ...).'),
    (20, r"^its .+ m from", "The arrow starts or ends too far from the thing it names.",
     'scene.py: move the first or last point of X.arrow(st, "{what}", points, ...) next to that thing.'),
    (20, r"drawn across", "The arrow covers the thing it describes.",
     'scene.py: move the middle points of X.arrow(st, "{what}", points, ...) beside or above it.'),
    (20, r"camera is inside", "The camera is inside this thing.",
     'scene.py: set the camera with st.fit, or move {what} out of the line between camera and subject.'),
    (20, r"stray part", "Most of it is hidden behind the subject, and the end that shows looks like a loose piece.",
     "scene.py: move {what} clear of the subject, or make it so wide that it leaves the picture on both sides."),
    (20, r"^is behind (?P<o>.+) while its step", "The step names a place that nobody can see then: it is on the far side of {o}.",
     'EVENTS: give that step an event of this place on our side, such as {{5: ("{what}", "morning")}} or "night". Or name another part in STEPS.'),
    (20, r"but its event is by", "The place stands on the wrong side of the edge between day and night.",
     "PLACES: a place near a pole has no real day or night when the axis leans; take a latitude between -60 and 60."),
    (20, r"tumbles", "The wheel does not turn about its own axis.",
     'scene.py: use st.spin("{what}", turns) and no rx, ry or rz. Its mesh must lie the right way: S.lathe(profile, axis="Y") faces the camera.'),
    (20, r"real materials are ready", "This place throws its own colour on the materials, such as green from the lawn on metal.",
     "scene.py: write PLACE = \"studio\", or \"space\" for a thing in space. To keep the place, write plain colours in PARTS."),
    (20, r"nothing but the camera", "Nothing of the subject moves while this line is spoken, so the picture explains nothing new.",
     "scene.py: let a part move, or beads or an arrow run, in this step. Or join this line with the one before it. Or lines.json: write \"changes\": \"nothing\" when that is meant. Only molten material flows here? This check sees shapes, not the pattern on them: accept it."),
    (21, r"^its line runs across (?P<o>.+) on the way to (?P<p>.+)", "The line of the label lies over {o}, so it is not clear which part it names.",
     'scene.py: move place=(across, up) of X.label(st, "{what}", ...) to the side where {p} is, or right beside it.'),
    (21, r"is half see-through", "While a card fades, the renderer draws it as grey grain, and nobody can read it.",
     'scene.py: do not move "fade" of a label. Show and hide it with f0 and f1 of X.label(st, "{what}", ...).'),
    (21, r"never shown", "The label is hidden during the whole shot.", 'scene.py: correct f0 and f1 in X.label(st, "{what}", ...).'),
    (21, r"safe area", "The label is too close to the edge of the picture.",
     'scene.py: move place=(across, up) of X.label(st, "{what}", ...) towards (0.5, 0.5), or shorten its text.'),
    (21, r"letters are", "The letters are too small to read on a phone.", 'scene.py: height=0.05 in X.label(st, "{what}", ...), with a shorter text.'),
    (21, r"contrast", "The letters are too pale for the plate behind them.",
     'scene.py: leave plate and ink out of X.label(st, "{what}", ...); the default is readable.'),
    (21, r"its words need", "The label is gone before a viewer can read it.",
     'scene.py: move f0 earlier or f1 later in X.label(st, "{what}", ...), or use fewer words.'),
    (21, r"^covers part of (?P<o>.+)", "The label hides part of {o}.",
     'scene.py: move place=(across, up) of X.label(st, "{what}", ...) to an empty side of the picture.'),
    (21, r"^its marker hides (?P<o>.+), which", "{o} is so small that the dot of the label covers it.",
     "scene.py: bring the camera closer with X.zoom, or use a point beside {o}."),
    (21, r"^its dot lies beside (?P<o>.+), not", "The line of the label ends in the air beside {o}.",
     'scene.py: give X.label(st, "{what}", ...) a point that lies on the surface of the part, on the side that faces the camera.'),
    (21, r"outside the picture", "The label points at something that is not in the picture then.",
     'scene.py: show the label only while the thing is visible (f0, f1 of X.label(st, "{what}", ...)), or make the camera hold it with st.fit.'),
    (21, r"^covers the spot", "The label lies on top of the spot it points at.",
     'scene.py: move place=(across, up) of X.label(st, "{what}", ...) at least 0.15 away from the thing.'),
    (21, r"but (?P<o>.+) hides that spot", "{o} is in front of the spot the label points at.",
     'scene.py: use a point on the side of the part that faces the camera, such as point=(0, -<half its depth>, 0), in X.label(st, "{what}", ...).'),
    (21, r"does not check", "The label points at one thing and its fact is about another.",
     'scene.py: give X.label(st, "{what}", ...) the part that the fact names. Or list the label under the right fact in checks.json.'),
    (21, r"a number its fact", "The label shows a number that its fact does not contain.",
     'scene.py: correct the number in the text of label {what}. Or, if the source says so, correct the claim in checks.json.'),
    (21, r"overlap or touch", "Two labels lie on each other.",
     "scene.py: move place=(across, up) of one of them by 0.12 or more, or show them one after the other with f0 and f1."),
    (22, r"", "The render of this frame did not finish.", "Render again: only missing or broken frames are made."),
    (23, r"", "The whole picture is one colour.",
     "scene.py: the camera may be inside something, or everything may be hidden. Set the camera with st.fit and look at f0 and f1 of X.appear on this frame."),
    (24, r"magenta", "Bright pink: a colour is missing, or the scene itself uses this pink.", "scene.py: give every part a paint made with st.paint. If the pink is meant, accept the warning."),
    (24, r"burnt out", "Large areas are pure white.", "scene.py: use a darker colour than #FFFFFF for large parts and a lower glow in st.paint."),
    (24, r"black", "Large areas are pure black.", "scene.py: use a lighter colour for the large dark parts, and look whether something stands in front of the camera."),
    (25, r"", "The picture stands still.", "If this is a planned pause, accept the warning and name the pause. If not, scene.py: give the subject a small motion with sway(st.frames, st.fps)."),
    (26, r"", "Something flashes for one frame.",
     SEE + "scene.py: look for a key on this one frame in track(), X.appear or st.move, and for two surfaces in the same place."),
    (28, r"on the way to its new shape|folds over itself", "Each point of {what} goes straight from its old place to its new one. The two shapes lie so differently that the part collapses on the way, or it lies folded at the end.", "scene.py: for a turn use st.move or st.spin, not X.reshape. For a large change of shape, make two or three smaller ones, one after the other."),
    (28, r"inside out", "The new shape is turned over.", "scene.py: in X.reshape, move the surface of {what} less far, or give a mesh from the same S. call."),
    (28, r"is said to get", "Another motion works against the new shape, such as a size in st.move.", "scene.py: let only X.reshape change the size of {what} in this step, or correct the word in that call."),
    (28, r"its new look covers", "The share in the picture is not the share that was asked for.", "scene.py: take other changes of the size of {what} out of this step."),
    (28, r"nearly alike", "Nobody can see the new look spread.", "scene.py: give X.turn_into for {what} a colour that is clearly lighter, darker or of another kind, or a ready material."),
    (28, r"too little to see", "The change is there, but it is too small to notice.", "scene.py: let X.reshape move the surface of {what} further, or let X.turn_into cover a larger share. If the source says that it is small, accept the warning."),
    (28, r"too quick to follow", "The change is over before a viewer sees it.", "scene.py: give X.reshape or X.turn_into of {what} more of its step, such as a=0.1, b=0.9."),
]

# In a template the camera, the labels and checks.json are made by code, so another change is needed there: (rule, pattern, change)
WORDS = "Shorten its words, the same way in STEPS and in \"words\" in facts.json"
# A FAIL that no marked part can repair ends the work; a warning never does: {stop} below becomes one or the other
STOP, ACCEPT = "If that does not help, stop and report this fault.", "If the picture is still clear, accept the warning and say why."
IN_TEMPLATE = [
    (14, r"", "scene.py: give the move of {what} more time, such as st.during(2, 0.1, 0.9), or a shorter way. {stop}"),
    (15, r"squashed", 'facts.json: write "size": "X", "Y" or "Z" for the side that counts into the "check" of that row, or "all" if both have the same shape. {stop}'),
    (15, r"belongs to no fact", 'facts.json: add its words to "words" of the row that proves them. A title that claims nothing gets its own row: {{"words": "<the title>", "check": "plain"}}.'),
    (17, r"", 'scene.py: move {a} towards the part beside it until they overlap. If it hangs in the air, flies or falls in life, add "{a}" to FREE, if the template has it. {stop}'),
    (20, r"^spans", "scene.py: a part named in CLOSE, or in STEPS while the camera is close, leaves the picture: move it less, or name fewer parts there. "
     "Without CLOSE, make the parts that reach out farthest smaller. {stop}"),
    (20, r"m tall, planned", "none if it is meant to grow, such as a lift: accept the warning and say so. If a part flies away from the rest, move it less in scene.py."),
    (20, r"^only", "scene.py: if a part moves far away from the rest, move it less. {stop}"),
    (20, r"^shows before", "scene.py: make it inside the build function of its thing, with that thing as parent, and set no fade on it yourself."),
    (20, r"^its .+ m from|drawn across|no start and end|never shown", "scene.py: in ARROWS, name two other parts, or another step."),
    (21, r"its words need", WORDS + ', or give that step more time in lines.json: more spoken words, or a larger "after". Then run voice again.'),
    (21, r"does not check", 'facts.json: write the name of the part that the label points at in "part" of that row, or name it in "check".'),
    (21, r"a number its fact", 'Correct the number in STEPS and in "words". If the source gives this number, add it to "claim" of that row.'),
    (21, r"outside the picture|hides that spot|never shown", "scene.py: in STEPS, name the part in a step in which it can be seen, or move what hides it."),
    (21, r"its marker hides", 'scene.py: {nearer}, or make {o} larger. {stop}'),
    (21, r"its dot lies", "scene.py: in STEPS, name a larger part that {o} belongs to, or make {o} wider on the side that faces the camera. {stop}"),
    (21, r"its line runs across", "scene.py: in STEPS, name {p} in another step, or move {o} out of the way. {stop}"),
    (21, r"contrast|letters are|safe area|covers|overlap or touch", WORDS + ", or name the part in another step. {stop}"),
    (28, r"its new look covers", "scene.py: take other changes of the size of {what} out of this step. {stop}"),
    (23, r"", "scene.py: see whether everything is hidden on this frame: look at every fade in the marked parts."),
]
BY_HAND = r"X\.label|X\.arrow|X\.zoom|st\.fit|st\.camera|checks\.json"  # what no marked part of a template holds

# (pattern in an error's text, likely cause, change to try)
ERRORS = [
    (r"skin: the shape sticks out", "The box lo..hi of S.skin is smaller than the shape.", "Make lo smaller and hi larger by 0.1 on every side."),
    (r"skin: nothing inside", "S.skin found no surface.", "Put the box lo..hi around the shape, or use a cell a tenth as large as its thinnest part."),
    (r"(reshape|turn_into): |only carries other parts|are shares of the step|is still changing when this change begins", "X.reshape or X.turn_into cannot do what this call asks.", "scene.py, ACTIONS: correct that call as the message says. Examples: changes.md of build-3d."),
    (r"colour must look like", "This is no colour.", 'scene.py: write a colour such as "#E8483F", or a ready material such as "rock".'),
    (r"^X\.wire", "A wire needs a path.", "scene.py: give X.wire(st, name, parent, points, radius) at least two points, such as [(0, 0, 0), (0, 0, 2)]."),
    (r"^prism: the outline crosses", "The corners of a flat plate are not in order.", "scene.py: list the corners of S.prism once, in order round the edge, and do not go back over a line."),
    (r"tube: the arrow head", "The path is shorter than its arrow head.", "Use a longer path or a smaller radius."),
    (r"patch: shape", "The patch reaches past the edge of the body.", "Make its oval smaller, or move its centre away from the edge."),
    (r"patch: cannot clear", "The patch cannot lie on the surface without cutting into it.", "Make the patch smaller, or give a larger lift, such as lift=0.02."),
    (r"no look named|look is 'ink'", "The look has a name that does not exist.", 'Write look="round" in Stage(...).'),
    (r"ink outline cannot fade", "The ink look cannot fade a part that has an outline.", "Add line=0 to the st.add of that part."),
    (r"off the checked scene|does not come and go with its owner", "Blender placed a part elsewhere than the check saw it. This is a fault of the helper, not of your scene.", "Do not work around it. Stop and report this message."),
    (r"along: the path", "The move is longer than its path.", "Use a longer path, or a shorter distance in drive(...)."),
    (r"gait: needs frames", "The walk is not finished when the shot ends.", "Use a higher speed or a shorter distance in gait(...), or a longer shot."),
    (r"16-bit PCM", "The voice file has a format this script cannot read.", "Give the file to `movie.py voice <movie> --file <voice> --times <words.json>`: it converts the voice."),
    (r"is not in the scene", "checks.json names something that scene.py does not make.", "Write the name exactly as in st.add, capital letters and dots included."),
    (r"but the scene has", "checks.json and scene.py have different frame ranges.", 'Make "frames" in checks.json equal to the first two numbers of Stage(first, last, ...).'),
    (r"two parts are named", "The same name is used twice in st.add.", "Give each part its own name, such as Leaf.1 and Leaf.2."),
    (r"no parent", "The parent does not exist yet.", "Add the parent with st.add before its parts, spelled the same."),
    (r"no paint", "The paint does not exist yet.", 'Call st.paint("<name>", "#RRGGBB") before the st.add that uses it, spelled the same.'),
    (r"paint slot", "The shape has more colour slots than paints were given.", "Give st.add a list of paints, one for each slot used in S.join."),
    (r"no channel", "st.move got a name that is not a motion.", "Use x, y, z, rx, ry, rz, sx, sy, sz, fade, dim or glow."),
    (r"not a number", "A motion holds an empty or infinite value.", "Look for a division by zero in the line."),
    (r"no shape key", "The part has no key with that name.", "Give st.add keys={...} with that name, from S.patch."),
    (r"only move a face patch", "The voice may move only the face.", "Give the mouth its own part: st.add(..., patch=True, keys=keys), and name it in st.talk."),
    (r"must be loose", "st.carry needs a thing without a parent.", "Take parent= out of the st.add of that thing."),
    (r"to_scale", "The sizes differ too much for one picture.", "Show them in two steps with X.zoom, or mark the fact as not to scale."),
    (r"wider than the picture", "The text of the label is too long for one line.", "Use fewer words, or break it with \\n."),
    (r"behind the camera", "The label points at a spot behind the camera.", "Set the camera with st.fit before the labels, and show the label only while the part is in the picture."),
    (r"build\(mute\)", "scene.py does not define build(mute), or does not return the stage.", "Write def build(mute=False): and end it with return st."),
    (r"views: give one front", "The fronts do not match the subjects.", "Give one of -Y, +X, +Y, -X for all, or one for each."),
    (r"views: .*no object|read_scene: no object", "Blender has no object with that name.", "Write the name exactly as in st.add."),
    (r"has nothing to render|no renderable surface", "The named thing is an empty pivot without parts.", "Name a part that has a shape, or put parts under it with parent=."),
    (r"^P\.(gears?|pulley|chain)|by itself: take out your", "A ready wheel or chain got a value it cannot use.", "scene.py: make the one change that the message gives."),
    (r"\bCLOSE: ", "The marked line CLOSE is not written as the template expects.", "scene.py: correct CLOSE as the message shows, or write CLOSE = None."),
    (r"\bmaterial: ", "PARTS names a material or a picture that is not there, or writes it another way.", "PARTS: correct it as the message shows, or write a colour such as \"#E8483F\"."),
    (r"\bVIEWS: ", "The marked line VIEWS is not written as the template expects.", "scene.py: correct VIEWS as the message shows, or write VIEWS = None."),
    (r"shows? the whole again with", "This wide picture is too short for its labels.", "lines.json: give that line more seconds or more words, or show one layer there: in VIEWS, \"close\" or \"inside\" in place of \"wide\"."),
    (r"marked outline", "A hand-made outline is not a copy of its part.", "Make the outline a child that shares the mesh of its parent."),
    (r"FREE names", "FREE still names parts of the example.", "FREE: name your own parts that hang in the air, fly or fall, or write FREE = []."),
    (r"turning: give 2 to 6", "The template needs one Sun and one to five other bodies.", 'BODIES: keep one row with the look "sun" and at most six rows. Leave out what the lines do not speak about.'),
    (r"turning: the look of", "The look does not exist.", 'BODIES: write "sun", "earth", "moon" or a colour in quotes, such as "#D2603A".'),
    (r"turning: .* goes round", "It goes round something that has no row.", "BODIES: write the name of another row, spelled the same, as the fourth value."),
    (r"turning: .* would hit", "The two bodies would touch.", "BODIES: make the last number of that row, its distance, larger, or the radii smaller."),
    (r"turning: the place", "A place needs a planet or moon to stand on.", "PLACES: write the name of a planet or moon of BODIES as the second value."),
    (r"turning: .* neither goes round", "A body stands alone in space.", "BODIES: give that row two more values: the name of what it goes round, and the distance."),
    (r"turning: (EVENTS|SEEN)", "The template cannot time the motion to this.", "Correct what the message names in the marked part. templates.md of build-3d lists the events."),
    (r"turning: STEPS", "The step names something that the picture does not have.", "STEPS: use one of the names in the message, or None."),
    (r"there is no kind", "parts.py does not know this animal.", 'scene.py: use one of the kinds that the message names, as kind="..." or as the name of the part. For another animal, take the nearest one and change coat= and pattern=, or build it with S.union and S.skin.'),
    (r"needs its own id", "A fact has no id, or two facts share one.", 'Give every fact its own "id".'),
    (r"facts: .* is missing", "The fact is not complete.", "Add the missing key: references/facts.md of check-3d shows a whole fact."),
    (r"shown is one of", '"shown" has a value that does not exist.', 'Use "true", "simplified" or "not to scale".'),
    (r"both checked and not to scale", "The fact says the size is wrong and asks to check it.", 'Make the size right and "shown": "true", or use "check": "look".'),
    (r"no check kind", "The kind of check does not exist.", "Use one of count, order, ratio, inside, crosses, moves, turns, orbits, reaches, rate, sequence, returns."),
    (r"two supports", "Two entries in \"support\" cover the same frame.", 'Give each its own "frames": [first, last], with no frame in both.'),
    (r"hangs in the air", '"hangs" needs a reason.', 'Name what holds it up as "on", or add "why": "<reason>".'),
    (r"is not walk, run or stand", "The gait does not exist.", 'Use "walk", "run" or "stand".'),
    (r"needs an axis X, Y or Z", "The joint entry is not complete.", 'Write "axis": "Y", "degrees": [0, 140] with the lower number first.'),
    (r"zero-length direction|zero scale", "A direction is [0, 0, 0], or a thing has the scale 0.", "Give the direction one number that is not 0, and keep every scale at 0.02 or more."),
    (r"bad axis", "The axis has a name that does not exist.", "Use +X, -X, +Y, -Y, +Z or -Z."),
    (r"samples: .*was not measured|samples: no |samples: frame|muted scene has different", "The measured scene is not the one in checks.json.",
     "Correct the name in checks.json, or, if parts are made only without mute, make the same parts with mute and without."),
    (r"bad frames", "The frames of an entry lie outside the shot, or are too few.", "Use [first, last] inside the shot. A motion needs at least 2 frames; thrown needs 4."),
    (r"frames end before", "The last frame is before the first.", 'Write "frames": [first, last].'),
    (r"tolerances must be", "A tolerance is 0 or negative.", 'Write "tolerance": {"metres": 0.003, "degrees": 1.0}.'),
    (r"needs a declared vehicle", "The wheel belongs to no vehicle, or has no radius.", 'List the vehicle in "vehicles" and give "radius" in metres.'),
    (r"does not lie across", "The axle does not point sideways.", 'Use the axis of the wheel that points to the side of the vehicle, usually "Y".'),
    (r"pass --muted", "Someone talks, but there is no scene without the voice.", "Use `movie.py check`: it makes both."),
    (r"face control", '"talking" names something that is not in the scene.', 'Write "<part>#<key>" with the names used in st.talk.'),
    (r"names a pair not in solids", '"may_touch" names something that is not in "solids".', 'Add both names to "solids", or remove the pair.'),
    (r"the sandbox does not hold", "The sandbox let something through that it must block.", "Do not run any scene. Stop and report this message."),
    (r"is off the edge of the body", "A part of the face lies outside the body.", "Give face(...) a height z where the body is wide enough, a smaller scale, or a smaller apart."),
    (r"came out silent", "The system voice made no sound.", "Give voice_draft.py --voice a voice that this machine has: `say -v '?'` lists them."),
    (r"starred twice", "The same word has *stars* in two places in lines.json, so its time is not clear.", "Star it once, or star a longer phrase in one of the two places."),
    (r"unknown key", "A key is misspelt or does not belong to this kind of check.", "Use only the keys that references/facts.md of check-3d lists for this kind."),
    (r"needs the key|needs one of", "The check of this fact is not complete.", "Add the key: references/facts.md of check-3d says what it means."),
    (r"^checks: .* missing", "checks.json is not complete.", "Add the key. Write [] when there is nothing to check: that is a decision."),
    (r"could not convert string", "Words stand where numbers belong: two values may be swapped.", "Compare the order of the values with the form below."),
    (r"^make_checks: ", "The template cannot use what the marked parts or facts.json say.",
     "Make the one change that the message names, in a marked part of scene.py, in that row of facts.json or in lines.json."),
    (r"stopped with exit", "Blender itself stopped. That is hardly ever a mistake in your files.",
     "Give the same command once more. If it stops again, change nothing: stop and report this message with the log."),
    (r"could not decode", "A frame is damaged.", "Render again: broken frames are made anew."),
]


def pick(rows, *key):
    for row in rows:
        if len(key) == 1 or row[0] == key[0]:
            m = re.search(row[-3], key[-1])
            if m:
                return row, m
    return None, None


def origin(rule, what, checks):
    """Which line of facts.json or part of scene.py makes the thing that has the fault, when make_checks.py wrote that down."""
    parts = (checks or {}).get("parts", {})
    names = [what or "", *re.split(r" on | of | and | size$| facing$", what or "")]
    facts = [e.get("from") for e in (checks or {}).get("facts", []) if rule.startswith("15") and e.get("id") == what]
    return next((x for x in facts + [parts.get(n) for n in names] if x), None)


def lines(rule, what, frame, measured, checks=None, level="FAIL"):
    """The lines under a fault: cause, where, change. rule: '1 support'. Only a FAIL may say "stop and report"."""
    warn = level == "WARN"
    row, m = pick(FAULTS, int(rule.split()[0]), measured)
    if row is None:
        return ["  cause:  not known", "  change: " + (ACCEPT if warn else "stop and report this message.")]
    a, _, b = re.sub(r" (on|of|and) ", "\0", what or "", count=1).partition("\0")
    say = {**m.groupdict(), "what": what or "it", "a": a, "b": b or a, "frame": frame, "stop": ACCEPT if warn else STOP}
    say["nearer"] = "in VIEWS, let that step show it \"close\" or \"inside\"" if (checks or {}).get("cuts", {}).get("frames") else f"move the camera in on {say.get('o')}, with CLOSE = (step, [\"{say.get('o')}\"]) if the template has it"
    cause, change, where = row[2].format(**say), row[3].format(**say), origin(rule, what, checks)
    if where == "template" and not warn:
        return [f"  cause:  {cause}", "  where:  made by the template itself, not by you", "  change: nothing. Stop and report this fault: it is a mistake in the helper."]
    if (checks or {}).get("parts"):
        own = next((c for r, p, c in IN_TEMPLATE if r == row[0] and re.search(p, measured)), None)
        change = own.format(**say) if own else "the template sets this by itself. " + (ACCEPT if warn else "Stop and report this fault.") if where == "template" or re.search(BY_HAND, change) else change.replace("st.add(", "st.part(")
    where = "made by the template itself, not by you" if where == "template" else where
    return [f"  cause:  {cause}"] + [f"  where:  {where}"] * bool(where) + [f"  change: {change}"]


def error(text, where=""):
    """Three lines for an error message."""
    row, _ = pick(ERRORS, text)
    cause, change = row[1:] if row else ("Not a known mistake.", "Read the message and correct the line it names. If it names no line of yours, stop and report it.")
    return [f"BAD INPUT {where}{text}", f"  cause:  {cause}", f"  change: {change}"]


def near(name, names):
    """' Did you mean ...?' or nothing."""
    close = difflib.get_close_matches(str(name), [str(n) for n in names], 3, 0.5)
    return " Did you mean " + " or ".join(close) + "?" if close else ""


def calls(source):
    """How to call each library function that a piece of scene.py uses."""
    out = []
    owners = {"st": getattr(sys.modules.get("stage"), "Stage", None), "S": sys.modules.get("shapes"), "X": sys.modules.get("explain"), "P": sys.modules.get("parts"), "": sys.modules.get("motion")}
    for owner, name in re.findall(r"(?:\b(st|S|X|P)\.)?\b(\w+)\(", source):
        fn = getattr(owners[owner], name, None) or (name == "Stage" and owners["st"])
        if fn and callable(fn):
            text = re.sub(r"\bself, ", "", f"{owner + '.' if owner else ''}{name}{inspect.signature(fn)}")
            out += [text] * (text not in out)
    return out


def scene_error(exc, path):
    """Plain words for any exception that scene.py raised."""
    if isinstance(exc, SyntaxError):
        return [f"BAD INPUT scene.py line {exc.lineno}: {exc.msg}: {(exc.text or '').strip()}", "  cause:  Python cannot read this line.",
                "  change: look in this line and the one above it for a missing bracket, comma, colon or quote."]
    line, tb = None, exc.__traceback__
    while tb:
        if os.path.abspath(tb.tb_frame.f_code.co_filename) == os.path.abspath(path):
            line = tb.tb_lineno
        tb = tb.tb_next
    if line is None:
        return error(f"{type(exc).__name__}: {exc}", "scene.py: ")
    code = linecache.getline(path, line).strip()
    with open(path, encoding="utf-8") as f:
        source = f.read()
    around = [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.stmt) and n.lineno <= line <= n.end_lineno]
    whole = ast.get_source_segment(source, max(around, key=lambda n: n.lineno)) or code
    whole = code if len(whole) > 600 else whole
    head = f"BAD INPUT scene.py line {line}: {type(exc).__name__}: {exc}"
    known, _ = pick(ERRORS, str(exc))
    cause, change = "Python stopped at this line.", "correct this line."
    if known and not isinstance(exc, KeyError):
        cause, change = known[1:]
    elif isinstance(exc, KeyError):
        cause, change = f"Nothing is named {exc} yet.", "write the name exactly as in the st.part(...) that makes it, and make the part before you move it."
    elif isinstance(exc, NameError):
        cause = f"{exc.name!r} is not defined." + near(exc.name, [f"M.{n}" for n, v in vars(sys.modules.get("motion", sys)).items() if inspect.isfunction(v)])
        change = "correct the spelling, or write its owner in front: st., S. for shapes, X. for explain, M. for motion, np. for numbers. Do not add an import. `movie.py calls` lists every call."
    elif isinstance(exc, AttributeError):
        cause, change = f"There is no {exc.name!r} here.{near(exc.name, dir(exc.obj))}", "use a name from the list that `movie.py calls` prints."
    elif isinstance(exc, TypeError):
        cause, change = "The call has missing, extra or misplaced values.", "compare the call with the form below."
    elif isinstance(exc, ImportError):
        cause, change = "This module is not there.", "use only numpy, math, and the library modules stage, shapes, motion and explain."
    elif isinstance(exc, OSError):
        cause, change = "The file is not there.", "put the file beside scene.py and build its path from pathlib.Path(__file__).parent."
    elif "ambiguous" in str(exc):
        cause, change = "A list stands where one number belongs: two values may be swapped.", "compare the order of the values with the form below."
    elif isinstance(exc, (ValueError, IndexError)):
        cause, change = "A list has the wrong length.", "give one number, or exactly one value per frame: compute it from st.frames."
    return [head, f"  line:   {code}", f"  cause:  {cause}", f"  change: {change}"] + [f"  call:   {c}" for c in calls(whole)]


# --- selftest ---
def texts(node):
    """A message in the source, with 7 in place of every value."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.JoinedStr):
        return ["".join(t) for t in itertools.product(*[[p.value] if isinstance(p, ast.Constant) else texts(p.value) or ["7"] for p in node.values])]
    if isinstance(node, ast.IfExp):
        return texts(node.body) + texts(node.orelse)
    if isinstance(node, ast.BinOp):
        return [a + b for a in texts(node.left) for b in texts(node.right) or ["7"]]
    return []


def selftest():
    here = os.path.dirname(os.path.abspath(__file__))
    faults = errors = 0
    for path in sorted(glob.glob(os.path.join(glob.escape(here), "*.py")) + glob.glob(os.path.join(glob.escape(here), "..", "..", "build-3d", "scripts", "*.py"))):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith(("selftest", "moving"))]:
            fn.body = []
        for n in ast.walk(tree):
            place = f"{os.path.basename(path)}:{getattr(n, 'lineno', 0)}"
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "bad" and n.args:
                if len(n.args) == 1 and path.endswith("sheet.py"):  # it raises: make_checks.py prints it
                    assert all(pick(ERRORS, "make_checks: " + t)[0] for t in texts(n.args[0])), place
                    continue
                rule, said = ("15 facts", n.args[0]) if path.endswith("facts.py") else (n.args[0].value, n.args[3])
                for t in texts(said):
                    # a signed number prints its sign
                    for t in ({t} if t[0] != "7" or " m from " not in t else {"+" + t, "-" + t}):
                        assert "not known" not in "".join(lines(rule, "Hat of Head", 1, t)), f"{place}: no advice for {rule}: {t!r}"
                        faults += 1
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "append" and n.args and isinstance(n.args[0], ast.Tuple):
                e = n.args[0].elts
                if e and isinstance(e[0], ast.Constant) and e[0].value in ("FAIL", "WARN"):
                    for t in texts(e[-1]) or ["missing"]:
                        t = [t] if "%" not in t and t != "7 7" else ["7% burnt out", "7% black"]
                        for u in t:
                            assert "not known" not in "".join(lines(e[1].value, "Hat of Head", 1, u)), f"{place}: no advice for {e[1].value}: {u!r}"
                            faults += 1
            if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and n.exc.args and getattr(n.exc.func, "id", "") in ("BadInput", "ValueError", "RuntimeError"):
                for t in texts(n.exc.args[0]):
                    if os.path.basename(path) in ("shot.py", "sheet.py", "templates.py", "make_checks.py"):  # only make_checks.py prints these
                        t = "make_checks: " + t
                    assert pick(ERRORS, t)[0], f"{place}: no advice for the error {t!r}"
                    errors += 1
    made = {"parts": {"it": "scene.py, STEPS"}}
    for number, pattern, _, change in FAULTS:  # an author of a template is never sent to a line that may not be changed
        if re.search(BY_HAND, change):
            measured = re.sub(r"\(\?P<o>.+?\)|\|.*|[\^$]", "", pattern).replace(".+", "x").replace("\\", "")
            assert not re.search(BY_HAND, lines(f"{number} x", "it", 1, measured, made)[-1]), (number, pattern)
    for number, pattern, *_ in FAULTS + IN_TEMPLATE:  # a warning never ends the work, whoever made the part and whatever it says
        said = re.sub(r"\(\?P<\w>.+?\)|\\d|\\", "7", pattern.split("|")[0]).replace(".+", "x").strip("^$")
        for checks in (None, made, {"parts": {"it": "template"}}):
            text = lines(f"{number} x", "it", 1, said, checks, "WARN")[-1]
            assert not re.search("report", text, re.I), (number, pattern, text)
    for _, _, change in ERRORS:  # one wording for the one thing that ends the work: build-3d tells the author to look for it
        assert not re.search("report", change, re.I) or re.search("stop and report", change, re.I), change
    assert faults > 80 and errors > 40, (faults, errors)
    assert "0.1200" in lines("1 support", "Cup", 3, "+0.1200 m from Table")[1]
    made = {"parts": {"Cup": "scene.py, PARTS", "Tray": "template"}, "facts": [{"id": "x", "from": "facts.json, row 3"}]}
    assert "scene.py, PARTS" in lines("8 passing through", "Cup and Pot", 1, "3 crossing faces", made)[1]
    assert "facts.json, row 3" in lines("15 facts", "x", 1, "Cup does not move", made)[1]
    small = "its marker hides Core, which is that small: move closer"
    assert "CLOSE" in lines("21 labels", "L8.Core", 1, small, made)[-1] and "CLOSE" not in lines("21 labels", "L8.Core", 1, small, {**made, "cuts": {"frames": [9]}})[-1]
    assert "VIEWS" in error("make_checks: VIEWS: write a list")[1]
    assert "Stop and report" in lines("1 support", "Tray", 1, "+0.1 m from 0", made)[2]
    print(f"advice selftest: all {faults} faults and {errors} errors that the scripts can print have a cause and a change")
    return 0


if __name__ == "__main__":
    sys.exit(selftest())

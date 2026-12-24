---
name: explain-3d
description: Chooses and builds the way 3D shows an idea - cutaway, exploded view, process, flow, scale, zoom, labels - with every claim listed and sourced. Use for encyclopedia, how-it-works and concept videos.
triggers:
  - explain how it works
  - encyclopedia video
  - cutaway
  - show the inside
---

# Explain an idea in 3D

The thing being explained must be right. A presenter beside it may be as cartoonish as you like.

1. **One idea per shot.** Write it as one sentence. If it needs "and", make two shots.
2. **List the facts first.** Every count, order, direction, size, rate and sequence that the picture
   or a label claims becomes a fact with a source, in the shot's `checks.json`:
   `check-3d`'s `references/facts.md`. Open the source; do not work from memory. A picture claims
   things that nobody says aloud: how many parts, which one is on top, which way it turns.
3. **Mark what is not true to life.** For each fact: `true`, `simplified` with a note, or
   `not to scale` with a note and a label on the screen that says so. Enlarging one part of a whole
   is "not to scale". Leaving parts out, even colours and slower motion are "simplified".
4. **Pick the technique** in [references/techniques.md](references/techniques.md). One main technique
   per shot, at most one helper beside it.
5. **Build it** with `build-3d`: the calls are in its `references/library.md`. Start from the nearest
   worked example and change it:
   - `examples/lock-cutaway/`: a mechanism, cut open, in three captioned steps
   - `examples/water-cycle/`: a process that ends where it began
   - `examples/earth-presenter/`: a character talks beside the thing, and each label arrives with its word
6. **Pace it.** Show the whole before the part. Move one thing at a time, hold still at each step,
   and give a label the time its words need. Pause the camera while something small and important moves.
7. **Point.** Dim everything but the subject, or point with a label. Never leave the viewer to find it.
   The label appears when the voice says the word, next to the part it names.
8. **Leave out** whatever does not serve the sentence of step 1: moving scenery, a second motion, music
   cues tied to nothing.

## Check

Run the preflight command of `build-3d`'s `references/stack.md`: it judges labels, framing and
every fact before a frame is rendered. Then ask someone who does not know the subject to watch the
stills without sound and say what they learned. If it is not the sentence of step 1, change the
technique, not the caption.

## Verdict

- **PASS**: every claim is a fact with an opened source, every departure from life is marked,
  preflight shows no FAIL, and the silent viewer names the idea. Go on with `build-3d`'s stills.
- **FAIL**: name the claim without a source, the fact the scene breaks, or what the viewer
  misunderstood. A source you cannot find means the claim leaves the picture.

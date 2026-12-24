# A subject no example covers

Do this on paper before writing code. It takes the subject from "a thing" to parts, motion and checks.

1. **Collect.** Find the real thing's proportions, part count and way of moving in a source you open.
   Write each as a fact (`check-3d`'s `references/facts.md`) if the viewer will take it as true.
2. **Silhouette.** Name the two or three big shapes that make it recognisable in plain black. If the
   silhouette does not say what it is, detail will not save it. Exaggerate what is typical, for a
   character only: never for a thing being explained.
3. **Split by movement, not by anatomy.** What moves apart is a separate part; what moves together is
   one part.

| It | Build as |
| --- | --- |
| Bends smoothly (belly, neck of a blob) | One `skin`; move it whole, or give it a shape key |
| Swings from a point (arm, wing, door, hammer) | Its own part, pivot at the hinge, its end buried in the body |
| Bends in the middle (leg, crane arm) | Two parts, the second a child of the first |
| Turns (wheel, gear, planet) | Its own part, origin on the axis, with a visible mark so the turn shows |
| Slides (piston, drawer) | Its own part, one channel |
| Waves (tail, fish, flag, rope) | A chain of 4 to 8 parts, each later than the one before |
| Flows (water, blood, traffic, current) | `explain.flow` |
| Grows, melts, changes shape | Scale for size; a shape key for form |
| Fades between states | Two parts and `explain.appear` |
| Smoke, cloth, splashing water | Not covered: symbols, or ask the owner before a simulation |

4. **Root.** One empty at ground level under the middle. It carries the travel. Feet hang from the root,
   and the swaying body from a pivot at the hips, so the sway cannot drag the feet.
5. **Contacts.** For every frame range ask: what touches what, and what holds it up? Write the answers in
   `checks.json` before animating: `support`, `feet`, `attached`, `joints`, `soft`, `solids`.
   Something in the air, in water or in space says so. "It just looks right" is not a support.
6. **Drive motion from its cause.** Distance drives wheels and steps. Phase drives wings, fins and tails.
   Contact drives squash. Time alone drives only idle sway, blinks and clocks.
7. **Weight.** Heavy things start and stop slowly and hardly bounce; light things are quick and overshoot.
   A small thing falls through its own height much faster than a big one.
8. **Four views, then one movement at a time**, with preflight after each.

## Which kind of space

- **Air**: something must beat, glide, float or have been thrown. Bank into turns; bob gently.
- **Water**: slow starts, long glides, nothing drops fast. Bubbles rise. Bluer and paler with distance.
- **Space**: no floor, no sound, no drag: what turns keeps turning. One hard light. Declare `space`.
- **Indoors**: two walls and a floor are enough; leave the camera's side open. Near things frame the view.
- **Tiny or huge**: put one thing of known size in the picture.

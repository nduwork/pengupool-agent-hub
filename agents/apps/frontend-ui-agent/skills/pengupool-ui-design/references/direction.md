# Visual direction and planning a screen

DESIGN.md already fixes the palette, type and components. Use this to make the choices it leaves
open on purpose, not by habit, and to keep a new screen from drifting into generic output.

## Start from the subject

PenguPool's world is terminals, agent sessions, teams, branches and diffs. Distinct choices come
from that vocabulary: a status that reads like a process state, a log that reads like a log, a map
that reads like an ownership chart. Before designing, name in one line who uses the screen, what it
is for and the real data it shows. Design with that data, never placeholder text.

## Plan, check, then build

For a new screen or a visual change, write a plan of a few lines before any code:

- **Tokens:** which existing DESIGN.md tokens it uses, and any new one it needs, with the reason.
- **Type:** which roles appear (body, mono identifiers, `SectionTitle`) and the one place, if any,
  where type carries emphasis.
- **Layout:** one sentence plus an ASCII wireframe; say what is aligned to what. Compare two
  wireframes when the layout is not obvious.
- **The one thing:** the single element the screen should be remembered by.

Then check the plan: would it come out the same for any other developer tool? If a part would, it
is a default, not a choice. Change that part and say what changed and why. Build only after that.

## Defaults that read as generated

Each is fine where DESIGN.md asks for it; elsewhere, treat it as a reflex to question:

- Identical rounded cards with the same soft grey shadow, one radius on everything, gradient washes.
- A tracked-out ALL-CAPS label over every heading. Uppercase here is only `SectionTitle`, the
  map's `LEAD` chip and `UNGROUPED`.
- One word in a heading picked out in another colour, weight or italic.
- Labels above content that only repeat what the content already says.
- Numbered markers (01 / 02 / 03) on content that is not a real sequence.
- `→` tacked onto button and link text.
- Middle-dot meta strings (`A · B · C`) beyond the map card's `harness · ctx% · repo`.
- Warm cream with a terracotta accent, or near-black with one acid-green accent: neither is ours.

Borders, dividers, numbering and labels are information. Add one only when it tells the user
something about the content.

## Restraint

- Spend boldness in one place per screen and keep the rest quiet.
- Before calling a screen done, remove one decoration and see if anything was lost.
- Prose blocks (help text, empty states, docs panels) stay under about 80 characters per line.
- Motion nobody triggered is for drawing attention only, at most one moment per screen. Motion
  that answers an action (open, expand, confirm) is welcome when it shows what changed.
- Take screenshots while building and critique them against the plan, not only at the end.
- With Tailwind, resolve clashing classes with `cn()` (tailwind-merge), never `!important` or
  extra specificity.

## Copy

- Name things the way the user thinks of them, not how the system is built: "helper agent", not
  "skill repository"; "approval", not "pending proposal row".
- Describe what a thing does; don't sell it. Clear beats clever.
- Errors state what happened and how to fix it, without apology. An empty screen invites the
  first action.
- Each piece of text does one job. Cut filler.

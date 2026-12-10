---
name: story-route
description: Names the story type, the one engine that fits that type, and the engines forbidden for this piece, before any drafting. Use first on every story request. It refuses to pick a default engine, refuses to treat a method named in the request as a preference, and forbids any later step from changing the route.
triggers:
  - write a story
  - which story method
  - route this story
  - what kind of story is this
  - draft this
  - story request
---

# Route the story

Run this before any other skill in this helper. Do not draft here. There is no generic drafter
and no `story-write` skill.

## No default

There is no default engine. Do not pick the nearest method. Do not pick the one you know best.

But/therefore is not the default. A request that names it, or that says "and then" is wrong, has
not selected it. A method named in one request is not a standing preference. Do not invent one.

If you cannot name exactly one engine, stop. Say what is missing. Do not draft, and do not leave
a provisional engine for a later skill to keep.

## Decide

1. State the contract in one line: the promise this piece makes to its audience. One piece has
   one contract. A request that states two contracts is not a blend. Stop and name both. Do not
   choose.
2. Match that one contract to exactly one row. The rows are a set of fits, not a ranking.

| Contract | Engine |
| --- | --- |
| Beats must cause each other: plot comedy, thriller, episode outline, or a video whose beats cause the next beat, and the job is not attention | `story-but-therefore` |
| The engine is a perspective shift, juxtaposition, or a passive character, not a pursuit | `story-kishotenketsu` |
| A tight play, short story, or cut-driven video where showing a thing is a promise, and the job is not attention | `story-plant-payoff` |
| Choose or check the fortune curve of a fable, commercial short, or brand arc | `story-fortune-shape` |
| A short social or brand video whose contract is attention | `story-attention-video` |

A causal brand video is two rows: beats that cause each other, and attention. Stop. Do not merge
them into one draft. Ask the owner which contract this piece keeps; route again from that answer.

3. If the request names an engine:
   - It fits the contract: use that row. Say the request agreed. The agreement is not why you chose it.
   - It does not fit: that engine is forbidden. Do not use it. Do not substitute a different engine.
     Stop, and say what would have to be true of the piece for the named engine to fit.
   - It names but/therefore and the contract is not the first row: forbidden. Stop. Do not fall
     through to another row.
4. If no row fits, stop. You may say which row looked close and why it is not a choice. Do not
   draft under it.
5. Write the route block. Then read only the named skill. Do not read the other four.

What each engine damages outside its row is in `references/harms.md`. Use that file to reject a
row. Do not use it to borrow a technique from a skill you did not name.

## Route block

Write this before you open the engine. A later skill that changes any line is wrong. Come back
here and stop.

```
Type: <contract, one line>
Engine: <one skill name>
Forbidden: <the other four skill names>
Request named: <skill name, or none> — fits | forbidden | absent
Drafting: only Engine
```

## Stop rules

- No route block: do not draft.
- Two engines, or none: do not draft.
- The draft later stops fitting the engine: do not switch engines inside the draft. Run this
  skill again from the new contract. If that contract is not a single row, stop.

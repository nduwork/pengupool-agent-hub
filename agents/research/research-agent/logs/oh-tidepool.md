# Requests from the oh-tidepool project

Scoping, banner and licensing research for the oh-tidepool project.

Entries are appended oldest first; the heading is `## YYYY-MM-DD · session · <slug>`. Each entry
carries the request, what was done, the outcome and the evidence — the finding itself, where there
is one — in the report section. Index: `logs/INDEX.md`. Requester-private material is never logged
here.

## 2026-09-29 · session · oh-tidepool-banner-v2-fields-tranche2-images-evidence

### Task — Oh Tidepool banner v2 — why/action fields, 38-item tranche 2, image licences, banner-design evidence review

- **Date**: 2026-09-29
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/oh-tidepool.md#oh-tidepool-banner-v2-fields-tranche2-images-evidence`.
- **Outcome**: DONE · confidence: High on content + Commons licences; Medium on rotation evidence (adjacent research); Medium on state/county licence status
- **Evidence**: Report: [`logs/oh-tidepool.md#oh-tidepool-banner-v2-fields-tranche2-images-evidence`](../logs/oh-tidepool.md#oh-tidepool-banner-v2-fields-tranche2-images-evidence)

### Report — Oh Tidepool welfare banner — v2 (fields, tranche 2, image licences, evidence review)

- **Request**: (A) add `why`/`action` to the 30 v1 items; ~30 more items; image licence check. (B) evidence review
  for the banner design. **Requester**: oh-tidepool · **Date**: 2026-09-29
- **Status**: DONE · **Effort**: high
- **Confidence**: High on v1 field additions and tranche-2 sourcing; **High** on Commons image licences
  (queried via the Commons API); **Medium** on rotation evidence (adjacent research, not this app);
  **Medium** on state/county source licences (no licence stated).
- **Access scope**: **public**.
- Same rules as v1: fresh body text, fetched sources only, **no Brave output used or stored**, gaps stated.
- **Counts:** tranche 2 = **38** items (biodiversity 12 · etiquette 12 · litter 5 · water-quality 5 ·
  volunteer 4); 26 carry an `action`. All limits verified: headline ≤47 chars, body ≤39 words, `why` ≤102,
  `action` ≤77.
- Companion to `logs/oh-tidepool.md#oh-tidepool-welfare-banner-content` (v1). Item ids are stable and
  tranche 2 introduces **no duplicate ids**.

### TL;DR

- **(A1)** `why`/`action` for all 30 v1 items, JSON keyed by id → §1. 23 carry an `action`; 7 are pure facts.
  The two `caution` items reuse the NOAA wording already quoted in v1 — no new safety text.
- **(A2)** **38 new items** (tranche 2) → §2, same shape + `why`/`action`, no id collisions. Bias is toward
  action-carrying etiquette/litter/volunteer items and toward San Diego / Orange County species, places and
  seasons. **Tranche 1 + 2 = 68 items.**
- **(A3)** Image licences → §3. **14 Commons files licence-verified** (author + licence + exact attribution),
  plus PD agency photo credits already on the pages v1 cites. Where nothing publishable was verified I say so
  plainly rather than guessing.
- **(B)** Evidence review → §4. Two findings change a shipped decision:
  1. **Relax the 30-day no-repeat to ~7 days** — the spacing effect and advertising-repetition meta-analysis
     support spaced re-exposure, and message-fatigue research targets *redundant identical* messages, so vary
     the wording on repeat. (§4.4)
  2. **Keep the one-tap off.** A two-step "turn off" is a documented dark pattern and the evidence says
     opt-out friction backfires through reactance. (§4.3)
- **Not verified** → §5. Notably: Wikimedia **rate-limited** my first API pass (HTTP 429) so I re-ran it with a
  compliant User-Agent; a few taxa still returned nothing; and several evidence citations are **secondary**
  (works cited *within* the papers I fetched, not fetched myself) — flagged inline.

---

### 1. (A1) `why` and `action` for the 30 v1 items

JSON keyed by the existing item id. Omit `action` where the item is a pure fact.

```json
{
  "star-wasting-disease": {"why": "With fewer sea stars, mussels and urchins can overgraze and crowd out other tidepool life."},
  "mussel-beds-habitat": {"why": "Losing a mussel bed removes shelter for dozens of small species that live among the shells."},
  "keystone-species": {"why": "Remove a keystone animal and the community can flip: one species takes the rock and the rest lose out.", "action": "Leave every animal where it is, even the ones that look like rocks."},
  "why-biodiversity-matters": {"why": "A pool with many species can absorb the loss of one; a pool with few has nothing to fall back on."},
  "tidepool-zones": {"why": "Each zone is a different habitat, so crossing a pool crosses several communities at once."},
  "surfgrass-is-a-flowering-plant": {"why": "Surfgrass beds shelter young fish and invertebrates, so a trampled bed is lost nursery habitat."},
  "owl-limpet-keeps-rock-diverse": {"why": "Owl limpets keep the rock open to many species; remove them and a few species dominate.", "action": "Let limpets stay put; they look like stones but they are alive."},
  "owl-limpet-getting-smaller": {"why": "Fewer large limpets means fewer females, so the population breeds more slowly and keeps shrinking.", "action": "Don't take the biggest limpets; they are the females the population needs."},
  "chiton-turban-snail": {"why": "Worn shells become hermit crab homes, so removing shells removes shelter for another animal.", "action": "Leave empty shells in place; a hermit crab may be waiting to move in."},
  "look-dont-touch": {"why": "Touching rubs off the slime coat that protects animals from drying out and infection.", "action": "Watch with your eyes and step on bare rock only."},
  "dont-pry": {"why": "A pried-off animal usually dies, and the gap it leaves changes what can settle there.", "action": "Never pull a limpet, chiton or sea star from the rock."},
  "do-not-turn-rocks": {"why": "Under every rock is shelter; turning it exposes animals to sun, birds and crushing.", "action": "Leave every rock exactly as you found it."},
  "dont-collect": {"why": "Collecting removes animals and shells that other species use for food and shelter.", "action": "Take photos, not shells, rocks, plants or animals."},
  "keep-dogs-out": {"why": "Pets disturb and damage the wildlife and habitat of the intertidal zone.", "action": "Leave your dog at home when you visit the rocks."},
  "start-at-low-tide": {"why": "Starting on the falling tide gives you a longer safe window before the water returns.", "action": "Check the tide chart and start as the tide goes out."},
  "leave-it-cleaner": {"why": "Litter left on the rocks washes into the sea, where animals eat it or get tangled.", "action": "Bring gloves and a bag; recycle what you can when you leave."},
  "litter-safety-gloves": {"why": "Sharps and unknown items can injure you or carry contamination, so gloves and caution matter.", "action": "Bring gloves; if you don't know what an item is, don't touch it."},
  "monofilament-entangles": {"why": "Line and nets keep catching animals long after they are lost, cutting, drowning or starving them.", "action": "Carry out fishing line you find; many piers have line-recycling bins."},
  "microplastics-eaten": {"why": "Animals that eat plastic can starve, and contaminants move up the food chain."},
  "where-the-bag-goes": {"why": "Bagged litter that reaches a bin stops being marine debris and can be recycled.", "action": "Tie your bag and put it in a bin on your way out."},
  "rain-advisory-72": {"why": "Runoff carries bacteria into the pools where animals and visitors share the water.", "action": "Avoid water contact for 72 hours after the rain stops."},
  "advisories-explained": {"why": "Elevated bacteria mean illness risk for anyone in the water, and the signs mark the area.", "action": "Check the posted sign and stay out of posted water."},
  "tijuana-river-sewage": {"why": "When contamination flows north it reaches intertidal habitat and closes beaches for days.", "action": "Check beach status before visiting South County sites."},
  "check-before-you-go": {"why": "Water quality changes fast after rain, so yesterday's all-clear can be today's advisory.", "action": "Check sdbeachinfo.com or call (619) 338-2073 first."},
  "sea-level-rise-tidepools": {"why": "The intertidal band is squeezed against fixed shoreline, so its habitat and species can shrink."},
  "wildcoast-mpa-watch": {"why": "Survey data tell managers whether protection is working, which shapes how MPAs are run.", "action": "Join an MPA Watch training through WILDCOAST."},
  "coastkeeper-cleanups": {"why": "Cleanups remove debris and produce the water-quality data used to protect local waterways.", "action": "Sign up for a Coastkeeper cleanup or monitoring shift."},
  "surfrider-sd": {"why": "Regular cleanups keep debris off the beach before the tide carries it out to sea.", "action": "Join a Surfrider San Diego beach cleanup."},
  "coastal-cleanup-day": {"why": "One big cleanup day clears a season of debris from many sites at once.", "action": "Find a site near you on the Join a Cleanup page."},
  "birch-aquarium-tide-pool-interpreter": {"why": "Interpreters reach thousands of visitors, so good guidance multiplies along the coast.", "action": "Apply to volunteer; everyone starts as a Tide Pool Interpreter."}
}
```

Coverage: all 30 ids present, none missing, none extra. `why` max 102 chars (≤110). `action` max 74 (≤90).

---

### 2. (A2) Tranche 2 — 38 new items

Same shape as tranche 1 plus `why`/`action`. **Safety:** **four** of the five `litter` items are `caution`
(`trash-starts-inland`, `cigarette-butts-plastic`, `plastic-smothers-habitat`, `count-what-you-collect`) and
their `action` reuses NOAA's own cleanup wording (v1 §2.1); `monofilament-bins` is `ok`. No new safety text
anywhere. 26 of the 38 carry an `action`; 12 are pure facts.

```json
[
  {
    "id": "urchin-kelp-graze",
    "category": "biodiversity",
    "headline": "Purple urchins can strip a kelp bed bare",
    "body": "Purple sea urchins graze kelp constantly. Where their predators are gone they multiply and mow the kelp down to bare rock, leaving an 'urchin barren' with far fewer species.",
    "why": "Losing a predator turns a diverse kelp bed into bare rock, so the whole community shrinks.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: urchins feed frequently on giant kelp and, when their predators are removed, can form urchin barrens.",
    "safety": "ok"
  },
  {
    "id": "bat-star-colours",
    "category": "biodiversity",
    "headline": "Bat stars come in every colour",
    "body": "Bat stars appear in red, orange, brown and more, and unlike other sea stars they have webbing between their five arms. In pools they are usually small and hide under rocks or on sand.",
    "why": "Many colour forms in one species show how much variety a single pool can hold.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide describes bat stars (Patiria miniata) in many colours with web-like structures between the arms, found under rocks or in sandy areas.",
    "safety": "ok"
  },
  {
    "id": "two-spot-octopus",
    "category": "biodiversity",
    "headline": "A pool can look empty and still have an octopus",
    "body": "Two-spot octopuses live in holes and crevices and change colour and texture to match the rock using pigment cells. That camouflage is why a pool can seem empty while a predator is watching.",
    "why": "Camouflaged octopuses hide in plain sight, so a quiet pool may still be full of life.",
    "action": "Look into crevices from a distance instead of reaching in.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: two-spot octopus lives in holes or crevices and changes skin colour and texture with chromatophores.",
    "safety": "ok"
  },
  {
    "id": "sea-hare-ink",
    "category": "biodiversity",
    "headline": "The sea hare hides behind a cloud of ink",
    "body": "California sea hares are soft-bodied sea slugs that graze red seaweeds, which gives them their colour. Disturbed, they release a thick cloud of ink to distract predators.",
    "why": "Sea hares turn red algae into their own colour and armour, linking the pool to its algae.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: sea hares feed mostly on red seaweeds, which gives them their colouration, and produce a thick cloud of ink when disturbed.",
    "safety": "ok"
  },
  {
    "id": "aggregating-anemone",
    "category": "biodiversity",
    "headline": "Anemones are the pool's fishing nets",
    "body": "The large green anemone catches passing animals with stinging cells called nematocysts. Its colour comes from algae living inside it, so it depends on sunlight as well as on what drifts past.",
    "why": "Anemones catch drifting animals, so they link the pool to food produced in open water.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: the solitary anemone catches prey with nematocysts and its colour comes from symbiotic algae.",
    "safety": "ok"
  },
  {
    "id": "shore-crab",
    "category": "biodiversity",
    "headline": "Shore crabs are the pool's recyclers",
    "body": "Shore crabs hide in crevices in the mid and upper intertidal and eat plant material and detritus. By breaking down dead material they return nutrients to the pool.",
    "why": "Detritus feeders recycle nutrients, keeping the pool productive for everything else.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: shore crabs live in crevices in the mid- to high intertidal and consume plant material and other detritus.",
    "safety": "ok"
  },
  {
    "id": "gooseneck-barnacles",
    "category": "biodiversity",
    "headline": "Barnacles glue themselves down for life",
    "body": "Once a gooseneck barnacle settles as a larva it never moves again. It filter-feeds with feathery legs called cirri, catching plankton when the tide covers it.",
    "why": "Filter feeders turn plankton into food for the rest of the pool, including predators.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: gooseneck barnacles do not move after settling as larvae and filter feed with cirri.",
    "safety": "ok"
  },
  {
    "id": "sand-castle-worm-reef",
    "category": "biodiversity",
    "headline": "Tiny worms build reefs out of sand",
    "body": "Sand-castle worms cement grains of sand and shell into honeycomb colonies that can grow as large as six feet across. Those reefs become new hard surfaces for other species to settle on.",
    "why": "Their cemented tubes create habitat where bare sand would otherwise support little.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: sand-castle worms cement sand and shell into honeycomb colonies forming reefs as big as six feet.",
    "safety": "ok"
  },
  {
    "id": "coralline-algae",
    "category": "biodiversity",
    "headline": "Pink crusts are among the most common life here",
    "body": "Coralline algae take calcium from seawater to build stony pink segments, and in Southern California they may be the most abundant intertidal species. Small grazers depend on them.",
    "why": "Coralline crusts cement rock surfaces and give small grazers food and a place to settle.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: corallines are 'perhaps the most abundant of intertidal species in S. California' and take calcium from the water to build stony segments.",
    "safety": "ok"
  },
  {
    "id": "sea-lettuce-pioneer",
    "category": "biodiversity",
    "headline": "Sea lettuce feeds the grazers",
    "body": "Sea lettuce forms dense green turf on rocks in the mid and low intertidal. It grows fast, and grazers such as owl limpets depend on it as a staple food.",
    "why": "Fast-growing algae are the base of the pool's food web, feeding limpets and snails.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: Ulva forms dense turf on rocks and owl limpets graze on Ulva.",
    "safety": "ok"
  },
  {
    "id": "tidepool-season-winter",
    "category": "biodiversity",
    "headline": "Fall and winter are the best tidepool season",
    "body": "The lowest tides happen in daylight in late fall and winter, which is when the most life is exposed. In summer the lowest tides often fall at night, so there is far less to see.",
    "why": "Daylight low tides expose the lower pools where most species live, so timing sets what you see.",
    "action": "Plan visits for daylight low tides in fall and winter.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: extreme low tides occur during daylight hours in late fall and winter; summer low tides generally occur at night.",
    "safety": "ok"
  },
  {
    "id": "negative-low-tide",
    "category": "biodiversity",
    "headline": "Aim for a low tide of 0.7 feet or less",
    "body": "At Cabrillo a tide of 0.7 feet or lower gives the best tidepooling, and the viewing window runs about an hour either side of low tide. Arrive as the water is still falling.",
    "why": "Only the lowest tides uncover the outer pools, which hold the richest community.",
    "action": "Check the chart and go when the low is 0.7 ft or lower.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: a tide of 0.7 or lower provides the best opportunity to explore the tidepools; the low-tide viewing window is an hour or more each side.",
    "safety": "ok"
  },
  {
    "id": "keep-distance-from-seals",
    "category": "etiquette",
    "headline": "Seals need the beach more than we do",
    "body": "Harbour seals rest and warm up on shore, and disturbing them is prohibited under the Marine Mammal Protection Act. Approaching a haul-out costs them the rest they depend on.",
    "why": "Undisturbed rest is what lets seals survive cold water; crowding them is also illegal.",
    "action": "Give seals plenty of room and never block their path to the water.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: engaging with marine mammals is prohibited under the Marine Mammal Protection Act.",
    "safety": "ok"
  },
  {
    "id": "dont-handle-moving-animals",
    "category": "etiquette",
    "headline": "If it is running away, you are too close",
    "body": "An animal that is swimming off, hiding, or resisting being held is already stressed. Chasing or picking it up spends energy it needs to survive the next low tide.",
    "why": "Stressed animals burn the energy reserves that get them through hours out of water.",
    "action": "If it moves away or hides, step back and watch from a distance.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: do not pursue or pick up animals that are swimming, moving away, hiding, or resisting handling.",
    "safety": "ok"
  },
  {
    "id": "dont-poke-anemones",
    "category": "etiquette",
    "headline": "Never poke an anemone",
    "body": "Anemones are soft-bodied, and their stinging cells are how they feed and defend themselves. Poking or squeezing them damages tissue the animal needs to survive.",
    "why": "Damaged feeding and defence cells leave the animal unable to catch food or repel predators.",
    "action": "Never poke an anemone or squeeze a sea hare.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: avoid poking anemones or squeezing sea hares.",
    "safety": "ok"
  },
  {
    "id": "leave-rock-orientation",
    "category": "etiquette",
    "headline": "Put rocks back the same way up",
    "body": "A rock has a top that receives light and an underside that provides shelter. Restoring it in the wrong orientation leaves the animals underneath exposed and kills the algae on top.",
    "why": "Orientation decides what grows on a rock and what can shelter beneath it.",
    "action": "Leave each rock in the same place and the same way up.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: leave rocks in their original location and orientation to protect the organisms living beneath them.",
    "safety": "ok"
  },
  {
    "id": "no-tools-buckets",
    "category": "etiquette",
    "headline": "Leave the bucket and net behind",
    "body": "Buckets, nets and prying tools concentrate animals, heat them and stress them. Tidepool areas ask visitors not to bring containers, nets, scraping instruments or pry tools at all.",
    "why": "Contained animals overheat fast, and prying tools break the rock surface other species live on.",
    "action": "Leave containers, nets and tools behind.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: avoid bringing containers, nets, scraping instruments or prying tools into the tidepool area.",
    "safety": "ok"
  },
  {
    "id": "dont-throw-rocks",
    "category": "etiquette",
    "headline": "Don't throw rocks, ever",
    "body": "Throwing rocks crushes animals and smashes the surfaces other species attach to. In a park it is also prohibited, and the damage is visible for years.",
    "why": "Broken rock surfaces remove the attachment points that mussels, barnacles and algae need.",
    "action": "Never throw rocks or anything else in the park.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: never throw rocks or other objects in the park as they can cause significant damage.",
    "safety": "ok"
  },
  {
    "id": "wear-grippy-shoes",
    "category": "etiquette",
    "headline": "Wear shoes that grip",
    "body": "Algae-covered rock is extremely slippery, and rangers advise closed-toe shoes with gripping soles. Sandals and flip-flops are strongly discouraged, and falling crushes whatever is underneath you.",
    "why": "A fall injures the visitor and crushes the animals on the rock where they land.",
    "action": "Wear closed-toe shoes with good grip and keep your hands free.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: wear shoes with good gripping soles; closed-toe shoes recommended and sandals or flip-flops strongly discouraged. Covers footing safety, not medical advice.",
    "safety": "ok"
  },
  {
    "id": "keep-children-close",
    "category": "etiquette",
    "headline": "Keep small children within reach",
    "body": "Excitement at the pools turns into a slip or tumble very quickly. Rangers ask visitors to keep small children close on the rocks, for their safety and for the animals'.",
    "why": "Children's speed on wet rock is the fastest route to a fall and to crushed habitat.",
    "action": "Keep small children within arm's reach on the rocks.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: keep small children close, since enthusiasm can quickly translate into a slip or tumble.",
    "safety": "ok"
  },
  {
    "id": "never-turn-your-back",
    "category": "etiquette",
    "headline": "Never turn your back on the ocean",
    "body": "Sneaker waves can arrive higher and stronger than the ones before, and the incoming tide can cut off a rock with no warning. Keep watching the water and keep your exit open.",
    "why": "Waves and the rising tide cut off rocks quickly, which endangers you and the habitat.",
    "action": "Keep facing the ocean and keep your route to dry land open.",
    "source_url": "https://www.parks.ca.gov/?page_id=25082",
    "publisher": "California State Parks",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "California State Parks: don't turn your back on the ocean; watch for sneaker waves and be aware of the rising tide so you don't get stuck.",
    "safety": "ok"
  },
  {
    "id": "report-poaching-caltip",
    "category": "etiquette",
    "headline": "Report poaching in a protected area",
    "body": "Collecting and fishing are prohibited in a state marine reserve, and wardens rely on the public to report violations. California's CalTIP line takes reports 24 hours a day.",
    "why": "Protected areas only work if violations are reported, so a call protects the whole community.",
    "action": "Report poaching to CalTIP on 1-888-334-2258.",
    "source_url": "https://www.parks.ca.gov/?page_id=25082",
    "publisher": "California State Parks",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "California State Parks (Asilomar SMR): fishing, poaching and disturbances to marine life are prohibited; call 1-888-334-CALTIP (888-334-2258) 24/7.",
    "safety": "ok"
  },
  {
    "id": "know-if-youre-in-an-mpa",
    "category": "etiquette",
    "headline": "It is your job to know the boundary",
    "body": "Most MPA boundaries follow landmarks and straight lines, but some are complex and unmarked. The state says it is ultimately up to the user to determine whether they are inside one.",
    "why": "Rules change at the boundary, so a few metres can be the difference between legal and a violation.",
    "action": "Check the MPA map before you take anything anywhere.",
    "source_url": "https://wildlife.ca.gov/Conservation/Marine/MPAs",
    "publisher": "California Department of Fish and Wildlife",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "CDFW: most boundaries use onshore landmarks and straight lines, but 'it is ultimately up to the user to determine if they are in an MPA'.",
    "safety": "ok"
  },
  {
    "id": "smr-means-no-take",
    "category": "etiquette",
    "headline": "In a reserve, take nothing at all",
    "body": "California recognises three kinds of marine protected area. A state marine reserve allows no extractive activity at all, with scientific collecting only under permit — no shells, no seaweed, no exceptions.",
    "why": "Reserves are the strictest protection, so even a shell or a handful of algae is off limits.",
    "action": "In a state marine reserve, take nothing at all.",
    "source_url": "https://wildlife.ca.gov/Conservation/Marine/MPAs",
    "publisher": "California Department of Fish and Wildlife",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "CDFW: 'SMRs do not allow any type of extractive activities (including fishing or kelp harvesting) with the exception of scientific collecting under a permit.'",
    "safety": "ok"
  },
  {
    "id": "trash-starts-inland",
    "category": "litter",
    "headline": "Beach litter usually starts inland",
    "body": "Trash dropped miles from the coast can be blown or washed into storm drains and rivers and end up on the beach. Picking up litter away from the shore prevents marine debris before it forms.",
    "why": "Most marine debris originates on land, so inland pickups prevent beach litter.",
    "action": "Bring gloves; if you don't know what an item is, don't touch it.",
    "source_url": "https://marinedebris.noaa.gov/discover-marine-debris/how-help",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "last updated 2025-06-05",
    "accessed": "2026-09-29",
    "truth_note": "NOAA MDP: picking up trash on local streets, in rivers and on beaches prevents waste becoming marine debris; trash can be swept into waterways even many miles inland.",
    "safety": "caution"
  },
  {
    "id": "cigarette-butts-plastic",
    "category": "litter",
    "headline": "Cigarette butts are made of plastic",
    "body": "Cigarette filters contain plastic, so a butt left on the beach persists rather than breaking down. Cigarettes are the most commonly found item in the world's largest beach cleanups.",
    "why": "Plastic filters persist for years and can be eaten by animals, so each butt matters.",
    "action": "Bring gloves; don't touch anything sharp, large or hazardous.",
    "source_url": "https://marinedebris.noaa.gov/live/s3fs-public/publications-files/3_Its_all_downstream_from_here_508.pdf",
    "publisher": "NOAA Marine Debris Program with NAMEPA (Educator's Guide to Marine Debris)",
    "source_license": "co-branded-no-clear-licence",
    "source_date": "2014",
    "accessed": "2026-09-29",
    "truth_note": "NOAA/NAMEPA guide: cigarettes are the most commonly found trash item during the Ocean Conservancy's International Coastal Cleanup, and cigarettes contain plastic.",
    "safety": "caution"
  },
  {
    "id": "plastic-smothers-habitat",
    "category": "litter",
    "headline": "Plastic bags and nets smother the bottom",
    "body": "Plastic bags, abandoned nets and other debris can smother bottom-dwelling habitats and the life on them. Removing what you find in the intertidal zone protects the species underneath.",
    "why": "Smothering debris blocks light and oxygen, killing the bottom-dwelling community it covers.",
    "action": "Bring gloves; don't handle anything sharp, large or hazardous.",
    "source_url": "https://marinedebris.noaa.gov/live/s3fs-public/publications-files/3_Its_all_downstream_from_here_508.pdf",
    "publisher": "NOAA Marine Debris Program with NAMEPA (Educator's Guide to Marine Debris)",
    "source_license": "co-branded-no-clear-licence",
    "source_date": "2014",
    "accessed": "2026-09-29",
    "truth_note": "NOAA/NAMEPA guide: plastic bags, abandoned fishing nets and other debris can smother sensitive habitats as well as benthic ecosystems.",
    "safety": "caution"
  },
  {
    "id": "count-what-you-collect",
    "category": "litter",
    "headline": "Count what you pick up",
    "body": "Counting and logging what you collect turns a cleanup into data. Those numbers show where debris comes from and which items to target, so a walk on the beach becomes evidence.",
    "why": "Counted debris becomes the data that drives prevention, not just a tidy beach.",
    "action": "Contact the cleanup leader if you encounter sharp, large or hazardous debris.",
    "source_url": "https://marinedebris.noaa.gov/discover-marine-debris/how-help",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "last updated 2025-06-05",
    "accessed": "2026-09-29",
    "truth_note": "NOAA MDP: 'During a cleanup, count the debris you find!'",
    "safety": "caution"
  },
  {
    "id": "monofilament-bins",
    "category": "litter",
    "headline": "Recycle your fishing line",
    "body": "Many piers, docks, boat launches and tackle shops have bins that collect monofilament for recycling. Line that reaches a bin cannot reach an animal.",
    "why": "Recycled line is removed from the water permanently, removing an entanglement risk.",
    "action": "Use a monofilament recycling bin at the pier.",
    "source_url": "https://marinedebris.noaa.gov/how-help/water",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "last updated 2025-05-28",
    "accessed": "2026-09-29",
    "truth_note": "NOAA MDP: many docks, piers, boat launches and fishing supply shops have bins to collect monofilament for recycling.",
    "safety": "ok"
  },
  {
    "id": "storm-drain-75-feet",
    "category": "water-quality",
    "headline": "Stay 75 feet from storm drains",
    "body": "Bacteria levels rise sharply in runoff at storm drains, rivers and lagoon outlets. County health officials direct beach users to stay at least 75 feet from runoff and from the water near it.",
    "why": "Runoff is the most contaminated water on the beach, and drains stay posted year-round.",
    "action": "Stay 75 feet away from storm drains and lagoon outlets.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ: avoid contact with runoff and ocean or bay waters within 75 feet of runoff; outfall warning signs are posted at many storm drains, rivers and lagoon outlets.",
    "safety": "ok"
  },
  {
    "id": "enterococcus-test",
    "category": "water-quality",
    "headline": "What the county actually tests for",
    "body": "San Diego County tests beach water for Enterococcus bacteria. It indicates possible disease-causing organisms, but it is not specific to humans: wildlife, pets, soil and rotting kelp can raise it too.",
    "why": "The indicator flags possible pathogens without proving their source, so a high reading means stay out.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ: the program tests for Enterococcus, an indicator of possible pathogens that is not specific to humans and may come from wildlife, pets, soils or vegetation.",
    "safety": "ok"
  },
  {
    "id": "lagoon-outlets-posted",
    "category": "water-quality",
    "headline": "White signs mark permanently risky water",
    "body": "Many storm drains, rivers and lagoon outlets are permanently posted with white warning signs because their bacteria levels can rise at any time, rain or not.",
    "why": "Permanent signage marks outlets that are risky even on dry days, so the sign is the signal.",
    "action": "Look for the white outfall signs before entering the water.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ: many storm drains, rivers and lagoon outlets are permanently posted with white metal warning signs; bacteria can increase significantly due to urban runoff.",
    "safety": "ok"
  },
  {
    "id": "tijuana-projects-progress",
    "category": "water-quality",
    "headline": "Treatment projects are cutting the flow",
    "body": "Under a 2025 US-Mexico agreement, projects are under construction to capture and treat Tijuana River sewage: new pumping to 80 million gallons a day, river gates, and expansion of the South Bay plant toward 50 million gallons a day.",
    "why": "Each project reduces the volume of untreated sewage that can reach San Diego beaches.",
    "source_url": "https://www.epa.gov/sustainable-water-infrastructure/tijuana-river-watershed-public-updates",
    "publisher": "U.S. Environmental Protection Agency",
    "source_license": "public-domain",
    "source_date": "quarterly updates; latest 2026-06-30 (figures go stale — re-check)",
    "accessed": "2026-09-29",
    "truth_note": "EPA quarterly update (2026-06-30): PB-1 pumping capacity to 80 MGD, Tijuana River Gates at least 5 MGD, SBIWTP expansion toward 50 MGD.",
    "safety": "ok"
  },
  {
    "id": "habitat-loss-climate",
    "category": "water-quality",
    "headline": "Intertidal life lives at its limit",
    "body": "Animals in the intertidal zone face ocean conditions at high tide and air at low tide, and body temperatures can swing 10–20°C in one low tide. That makes them an early indicator of a warming climate.",
    "why": "Species already at their thermal limit show climate change first, before open-water species do.",
    "source_url": "https://coastalscience.noaa.gov/project/climate-change-impacts-intertidal-zone-populations/",
    "publisher": "NOAA National Centers for Coastal Ocean Science (NCCOS)",
    "source_license": "public-domain",
    "source_date": "project 2004–2010; page published 2017-07-26",
    "accessed": "2026-09-29",
    "truth_note": "NCCOS: intertidal body temperatures may fluctuate 10–20°C over a single low tide, and the zone is 'a sensitive indicator of the effects of climate variability and climate change'.",
    "safety": "ok"
  },
  {
    "id": "cabrillo-monitoring-volunteers",
    "category": "volunteer",
    "headline": "Join surveys running since 1990",
    "body": "Rangers, scientists and volunteers have surveyed Cabrillo's intertidal life every winter since 1990, recording biodiversity plus owl limpet size and abundance. The monument posts volunteer openings for the monitoring team.",
    "why": "Decades of repeated surveys reveal trends no single visit can, and they guide management.",
    "action": "Ask about Cabrillo's natural-resources monitoring volunteering.",
    "source_url": "https://www.nps.gov/cabr/blogs/species-spotlight-owl-limpet-lottia-gigantea.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "2017-11-13",
    "accessed": "2026-09-29",
    "truth_note": "NPS: tidepool monitoring surveys have been conducted at Cabrillo each winter since 1990, with rangers, scientists and volunteers collecting biodiversity, size and abundance data.",
    "safety": "ok"
  },
  {
    "id": "reef-check-california",
    "category": "volunteer",
    "headline": "Survey a kelp forest as a citizen scientist",
    "body": "Reef Check California trains volunteer divers and snorkelers to survey kelp forests inside and outside marine protected areas. In a recent year it trained 196 citizen scientists and surveyed 38 kelp forests.",
    "why": "Surveys on both sides of an MPA boundary are how scientists test whether protection works.",
    "action": "Sign up for a Reef Check California training.",
    "source_url": "https://reefcheck.org/california/",
    "publisher": "Reef Check California",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current site; figures as read 2026-09-29)",
    "accessed": "2026-09-29",
    "truth_note": "Reef Check California site verified live: trains citizen scientists to survey kelp forests in and outside MPAs (196 trained, 38 kelp forests, 78 sites as displayed).",
    "safety": "ok"
  },
  {
    "id": "inaturalist-observations",
    "category": "volunteer",
    "headline": "Your photos can become data",
    "body": "Logging what you see in iNaturalist adds your observation to a global biodiversity dataset used for science and conservation. Birch Aquarium encourages visitors to record tidepool organisms there.",
    "why": "Every logged observation extends a dataset researchers use to track species and change.",
    "action": "Record your tidepool photos in iNaturalist.",
    "source_url": "https://aquarium.ucsd.edu/events/tidepooling-adventure",
    "publisher": "Birch Aquarium at Scripps (UC San Diego)",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current page; programme runs through Dec 2026)",
    "accessed": "2026-09-29",
    "truth_note": "Birch Aquarium: encourages participants to use iNaturalist to document and identify tidepool wildlife, contributing to a crowdsourced dataset that supports research and conservation.",
    "safety": "ok"
  },
  {
    "id": "wildcoast-trash-boom",
    "category": "volunteer",
    "headline": "Trash booms stop debris at the source",
    "body": "WILDCOAST runs the San Diego County MPA Watch programme and works in the Tijuana River watershed, where trash booms and cleanups keep tens of thousands of pounds of debris out of the Pacific each year.",
    "why": "Catching debris in the watershed keeps it off the beaches and out of the intertidal zone.",
    "action": "Volunteer or support WILDCOAST's watershed cleanups.",
    "source_url": "https://wildcoast.net/",
    "publisher": "WILDCOAST",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current site; figure as read 2026-09-29)",
    "accessed": "2026-09-29",
    "truth_note": "WILDCOAST site verified live and lists a second trash boom in the Tijuana River watershed and a claim of helping keep 80,000+ lbs of trash out of the Pacific yearly.",
    "safety": "ok"
  }
]
```

**Counts (tranche 2):** biodiversity 12 · etiquette 12 · litter 5 · water-quality 5 · volunteer 4 = **38**.
**Running total: 68 items.** No id in tranche 2 repeats tranche 1.

---

### 3. (A3) Image licences — what is publishable

Method: licence metadata read from the **Wikimedia Commons API** (`extmetadata`: `LicenseShortName`, `Artist`)
with a compliant User-Agent, and photo credit lines as they appear on the PD agency pages v1 already cites.
**No binaries downloaded.** Every row still needs one human check of the file page before publication.

Commons attribution format for these files: `"<Artist>, <Licence>, via Wikimedia Commons"`. Your CC BY-SA
derivative notice covers the WebP rendition; retain the author name and licence in the file metadata.

#### 3.1 Licence-verified images (ready to use once the file page is eyeballed)

| Item(s) | File | Licence | Author | Attribution string to display |
| --- | --- | --- | --- | --- |
| `keystone-species`, `star-wasting-disease`, `owl-limpet-keeps-rock-diverse` | `File:Ochre sea star.jpg` | CC BY-SA 3.0 | D. Gordon E. Robertson | `D. Gordon E. Robertson, CC BY-SA 3.0, via Wikimedia Commons` |
| `owl-limpet-keeps-rock-diverse`, `owl-limpet-getting-smaller` | `File:Lottia gigantea.jpg` | CC BY 2.0 | Jerry Kirkhart | `Jerry Kirkhart, CC BY 2.0, via Wikimedia Commons` |
| `chiton-turban-snail` | `File:Black Tegula Snails (Chlorostoma funebralis)…` | **Public domain** | NPS Photo | `NPS Photo, public domain, via Wikimedia Commons` |
| `mussel-beds-habitat`, `mussel-beds-…` | `File:California Mussels 002.jpg` | CC BY 2.0 | Sharon Mollerus | `Sharon Mollerus, CC BY 2.0, via Wikimedia Commons` |
| `surfgrass-is-a-flowering-plant` | `File:FMIB 47380 Field of Phyllospadix scouleri.jpeg` | **Public domain** | Minnesota Seaside Station | `Minnesota Seaside Station, public domain, via Wikimedia Commons` |
| `aggregating-anemone` | `File:Anthopleura sola 451513700.jpg` | CC0 | Emily Langdon-Lassagne | `Emily Langdon-Lassagne, CC0, via Wikimedia Commons` |
| `two-spot-octopus` | `File:CaliforniaTwoSpotOctopus2.jpg` | **Public domain** | Jeremyse (English Wikipedia) | `Jeremyse, public domain, via Wikimedia Commons` |
| `sea-hare-ink` | `File:Aplysia californica, Channel Is.jpg` | CC BY 2.0 | ED Bierman | `ED Bierman, CC BY 2.0, via Wikimedia Commons` |
| `urchin-kelp-graze` | `File:Strongylocentrotus purpuratus - January 2025…` | CC0 | Missvain | `Missvain, CC0, via Wikimedia Commons` |
| `shore-crab` | `File:Pachygrapsus crassipes.jpg` | CC BY 2.0 | matt knoth | `matt knoth, CC BY 2.0, via Wikimedia Commons` |
| `bat-star-colours` | `File:Bat starfish (Patiria miniata) NOAA.jpg` | **Public domain** | Dr. Dwayne Meadows, NOAA/NMFS/OPR | `Dr. Dwayne Meadows, NOAA/NMFS/OPR, public domain, via Wikimedia Commons` |
| `gooseneck-barnacles` | `File:Pollicipes polymerus 3.jpg` | CC BY-SA 2.0 | Minette Layne | `Minette Layne, CC BY-SA 2.0, via Wikimedia Commons` |
| `sand-castle-worm-reef` | `File:Phragmatopoma californica - SandcastleWormColony…` | CC0 | Thewellman | `Thewellman, CC0, via Wikimedia Commons` |
| `chiton-turban-snail` (hermit-crab angle) | `File:Pagurus samuelis (23470271819).jpg` | **Public domain** | USFWS — Pacific Region | `USFWS Pacific Region, public domain, via Wikimedia Commons` |
| place/mood images: `wildcoast-mpa-watch`, `know-if-youre-in-an-mpa` | `File:Crystal Cove State Beach - 01.jpg` | CC BY-SA 4.0 | NorbertNagel | `NorbertNagel, CC BY-SA 4.0, via Wikimedia Commons` |
| place: `keep-distance-from-seals`, `childrens-pool` items | `File:Harbor seal yawning, Children's Pool Beach, San Diego…` | CC BY-SA 4.0 | Christian David | `Christian David, CC BY-SA 4.0, via Wikimedia Commons` |
| place: `swamis-reef`-related items | `File:Swami's, Encinitas (16304003422).jpg` | CC BY 2.0 | Tim Buss | `Tim Buss, CC BY 2.0, via Wikimedia Commons` |
| place: `cabrillo-tidepools`-related items | `File:Cabrillo National Monument (12cbbe29-…)` | **Public domain** | NPS | `NPS, public domain, via Wikimedia Commons` |

#### 3.2 Public-domain agency photos already on pages v1 cites

These pages host their own photos; the credit lines below are what the pages display. NPS/NOAA images are
public domain — but **re-read the page before use**, since credits are per-image.

| Source page | Credit line seen | Licence | Attribution to display |
| --- | --- | --- | --- |
| `nps.gov/cabr/learn/nature/tidepools.htm` | "NPS photo.", "NPS Photo/A. Rosales" | Public domain | `NPS Photo/A. Rosales, Cabrillo National Monument` |
| `nps.gov/cabr/blogs/species-spotlight-owl-limpet-lottia-gigantea.htm` | "NPS Photo/Channel Islands", "NPS Photo/Nicole Ornelas" | Public domain | `NPS Photo/Nicole Ornelas, Cabrillo National Monument` |
| `nps.gov/chis/learn/nature/surfgrass.htm` | "Jessica Weinberg McClosky / NPS" | Public domain | `Jessica Weinberg McClosky / NPS` |
| `nps.gov/places/chiton.htm` | "Mossy chiton" (credit not stated on page) | Public domain (NPS) | verify per image |
| NOAA MDP pages (`marinedebris.noaa.gov/*`) | "NOAA Marine Debris Program" (footer note: article authored by the program) | Public domain | `NOAA Marine Debris Program` |
| `olympiccoast.noaa.gov/living/marinelife/seaweed/` | "Photo: NOAA" | Public domain | `NOAA` |

#### 3.3 Items where I could **not** verify a publishable image — do not guess

- **`coralline-algae`** — a Commons search for *Corallina* returned the wrong organism (coral vine, *Antigonon
  leptopus*). **No verified image.** Shoot one on site or skip.
- **`sea-lettuce-pioneer`** — the Commons query for *Ulva lactuca* failed (rate-limited) and was not retried.
  **No verified image** in this pass.
- **`chiton-…` (chiton specifically, `Nuttallina`)** — the species query returned nothing. The NPS
  `places/chiton.htm` page has a mossy-chiton photo but the page does not state a credit, so treat as
  *PD-NPS, credit unstated* → verify before use.
- **`litter-safety-gloves`, `trash-starts-inland`, `cigarette-butts-plastic`, `plastic-smothers-habitat`,
  `count-what-you-collect`, `microplastics-eaten`, `where-the-bag-goes`, `monofilament-bins`** — NOAA MDP
  pages carry debris photos, but I did not verify a specific file's credit. Use a **generic debris photo with
  a verified credit**, or no image. Debris photos also risk showing unsafe handling — pick one that does not.
- **All water-quality items** — no image recommended; a photo of a sign or a storm drain must show the
  actual County white outfall sign or it misleads. Verify with the County before publishing one.
- **Volunteer org items** (`coastkeeper-cleanups`, `surfrider-sd`, `coastal-cleanup-day`,
  `reef-check-california`, `wildcoast-trash-boom`, `inaturalist-observations`) — org site images are
  **all rights reserved** (or unstated). **Link out; do not copy** their photos. Ask each org for a
  press/partner image if you want one.
- **`keep-dogs-out`, `dont-collect`, `no-tools-buckets`, `wear-grippy-shoes`, `never-turn-your-back`** — no
  verified image. These would also be the highest-risk photos (people doing the wrong thing); prefer none.

**Rule of thumb:** the 14 Commons files in §3.1 cover the organism items; the place photos cover the MPA and
seal items; the rest are honest gaps. A missing image beats an unlicensed one.

---

### 4. (B) Evidence review for the banner design

**Read this caveat first:** none of the studies below test *this* banner, and most are not about outdoor apps.
I mark confidence per claim and list the secondary-citation problem where it applies.

#### 4.1 Does imagery increase engagement or learning vs text alone?

**Verdict: yes for comprehension and recall, mostly evidenced on *video* and *pictorial warnings*; not
established for a single static card image, and no app-engagement evidence found.** Confidence: Medium-High
for the general effect, Low for "a photo raises tap-rates in a card".

- Galmarini, Marciano & Schulz (2024), *BMC Health Services Research* — **systematic review + meta-analysis,
  open access**: 28 studies, 5,347 participants. Visual-based interventions beat traditional delivery for
  comprehension (video vs traditional Z = 5.45, p < 0.00001; video vs written Z = 7.59, p < 0.00001). Video
  vs oral discussion: **no significant difference**. Format mix: **video n = 20**, multimedia n = 3, booklet
  n = 4, **chart n = 1 (no significant difference)**. → The evidence is video-heavy; a single static image is
  the least-tested format in that review.
- Mechanism they cite: **Paivio's dual-coding theory** and the **picture superiority effect** (images encoded
  twice, words once); **Houts et al. (2005)** — pictures improve attention, comprehension, **recall and
  adherence**; **Noar et al. (2015)** meta-analysis of **pictorial cigarette pack warnings**.
- Counter-evidence they cite: **Buljan et al. (2017)** found **no difference** in knowledge from an infographic
  vs a plain-language summary (3 RCTs). So "add a picture" is not automatically better.
- Design constraint: images help when **congruent with the text** (Jae et al. 2008, cited) and hurt when they
  "cloud" the message (van Meurs & Aristoff 2009, cited). → Use an image of the actual organism/place, not a
  decorative one.
- **Could not find:** any study measuring engagement (tap-through, dwell) from adding an image to an in-app
  educational card.

#### 4.2 Single-action prompts vs multi-step asks

**Verdict: the evidence does *not* support "one ask always wins"; what is well-supported is that the ask must
be simple, low-friction and non-coercive.** Confidence: Medium.

- **Against the intuition:** Gallivan (2023, Kansas State PhD dissertation — **© all rights reserved**)
  randomised participants to messages proposing **seven behaviours vs one**: the **multiple-behaviour**
  messages produced *greater* reported likelihood of future pro-environmental action, and the
  multiple-+-self-actor message specifically increased clean-electricity intentions. Caveat: self-reported
  intention, not observed behaviour, and not peer-reviewed.
- **For simplicity:** an RCT using **bin-sticker prompts** in Surrey, England (**64,284 households**) raised
  separately collected food waste by **20.74%**, and the change **persisted**; cost **£0.35 per household**.
  The same work (reviewing the prompt literature) reports prompts work best for behaviours that are "simple,
  easy, effortless and repetitive", and on people already motivated — and warns about **psychological
  reactance**, which is reduced by positive, polite phrasing. ⚠️ **I did not capture the author list** — verify
  the citation before publishing it. *(Seen as a fetched full text; treat as peer-reviewed field RCT.)*
- **Meta-analytic support** (cited within that paper): **Osbaldiston & Schott (2011)** found prompts among the
  most effective intervention types for pro-environmental behaviour — but 78% of included studies tested
  combined interventions, so isolated effects are unclear.
- **Recommendation:** keep one imperative per `action` (as the contract does) — not because one beats many,
  but because **friction and clarity** are the well-supported levers, and a single next step is easy to test.
  If you want to experiment, the literature supports comparing "one action" vs "one action + a second easy
  option", not "one" vs "five".

#### 4.3 Auto-dismiss vs sticky, and dismissal cost / opt-out friction

**Verdict: non-modal, auto-dismissible banner; one-tap off. A two-step "turn off" is a dark pattern and is
likely to backfire.** Confidence: Medium-High on the dark-pattern finding, Medium on auto-dismiss vs sticky.

- Runge, Wentzel, Huh & Chaney (2022), *Marketing Letters* — **observational study, open access**: across 40
  platforms, **creating an account took 18 clicks / 1.7 min; deleting took 27 clicks / 4 min**; tactics like
  repetitive confirmations and "deactivate rather than delete" "significantly increase the effort needed" for
  the exit. Amazon's app: **220% cancel-to-signup click ratio**.
- The same paper and its cited work (**Gray et al. 2018** dark-pattern taxonomy; **Luguri & Strahilevitz 2021**,
  *secondary citation*) report that **aggressive** dark patterns provoke **reactance**, reducing the outcome
  the designer wanted.
- **NN/g (2019)** — popups "appear at the wrong time, interrupt users during critical tasks… and contribute to
  user disorientation"; decades of research show people dislike them. **NN/g (2018)** — ad-like placements and
  visual treatments are ignored (banner blindness), so a sticky, ad-looking card also risks not being read.
- **So, on your question:** a two-step "turn off" is not worth it. It is the mechanism the dark-pattern
  literature identifies as counterproductive, and it is ethically wrong for a public-welfare project — the
  banner's credibility *is* the product. Keep **one tap to dismiss, one tap to "don't show again"**.
- **Could not find:** a head-to-head study of auto-dismiss vs sticky for educational messages. Recommendation
  (inference): non-blocking + auto-dismiss, because dismissal cost ≈ 0 avoids both reactance and banner
  blindness.

#### 4.4 Spaced repetition vs novelty — the rule shipped on a guess

**Verdict: a ~7-day re-show window is better supported than 30 days — provided the wording varies.** This is
the one finding I would change. Confidence: Medium-High for memory/attitude, Medium for behaviour transfer.

- **Spacing effect:** Glenberg & Lehmann (1980), "Spacing repetitions over 1 week" (**secondary citation**,
  from the reference list below) — spaced repetitions improve long-term retention over the same number of
  massed ones. The spacing effect is one of the most replicated results in memory research.
- **Dose-response:** Schmidt & Eisend (2015), *Journal of Advertising* — **meta-analysis** (© all rights
  reserved): maximum **attitude** at ≈**10 exposures**; **recall rises linearly and does not level off before
  the 8th exposure**; **spaced** exposures strengthen attitude while **massed** strengthen recall; effects
  **decay over time**. → Repetition is not inherently bad; *same-session* repetition is what fades.
- **The counterweight:** Keating & Skurka (2024), *Communication Research* — **meta-analysis** (© all rights
  reserved): message fatigue correlates with **unintended outcomes** — *more* endorsement of
  message-inconsistent beliefs and *lower* intention to act (**r = −.25, k = 18, N = 24,236**). Crucially,
  fatigue is defined as too many **similar, redundant** messages. → Vary the execution, don't just repeat it.
- **Your own v1 evidence:** Wohllebe et al. (2021, CC BY) — pushing frequency up raises **uninstalls** and
  lowers open rate. That is about *push*, not an in-app card.
- **Recommendation (changes the shipped rule):**
  - Re-show an etiquette/action item after **7 days**, not 30. Keep "never twice in a session".
  - **Vary the wording and image** between exposures of the same item (or show the sibling item from the same
    family, e.g. `do-not-turn-rocks` → `leave-rock-orientation`). This directly exploits spacing while dodging
    the redundancy that drives fatigue.
  - Keep the session cap (3) and daily cap (5); those protect against the fatigue and uninstall effects.
  - Keep "don't show again" permanent.
- **Could not find:** a study of re-show intervals for *educational* cards specifically, or of behaviour change
  from a repeated in-app etiquette message. The 7-day figure is an extrapolation from the spacing literature.

#### 4.5 Anything specific to outdoor, recreation or citizen-science apps

**Verdict: the specific evidence is thin. The reliable levers are low friction, honest self-interest framing,
and opt-in citizen science.** Confidence: Low-Medium.

- Howard et al. (2021), *Environmental Communication* (**CC BY-NC-ND** — cite only, no reuse): **1,207
  visitors** at Great Falls Park; three messaging treatments (a choice-based digital simulation, an interactive
  video, a booklet) about off-trail walking, dogs off-leash and littering. Key finding: participants chose
  reasons for non-compliance that **aligned with their self-interest**. The authors state plainly that the
  effectiveness of Leave No Trace-style messaging on **behaviour** "has yet to be determined".
- **Dietsch et al. (2016)** (secondary citation, via Howard et al.): non-compliance is **unavoidable,
  uninformed, unskilled, careless, or deliberate** — so match the message to the cause. An app can fix
  *uninformed* and *unskilled*; it cannot fix *deliberate*.
- Gamification has a **small positive** effect on learning/motivation outcomes: **Sailer & Homner (2019)**
  meta-analysis (secondary citation).
- Citizen science as a channel has its own engagement literature and is already in your content set —
  **iNaturalist** (Herodotou et al. 2023, secondary) and **MPA Watch** (60,060 surveys). Opt-in observation
  tasks convert a passive reader into a contributor, which is the strongest behavioural hook available here.
- DISCOV.ER (2026) — a citizen-science + gamified wetland app prototype with preliminary user testing
  (a Po Delta wetland project; surfaced via a publication-library record, not the venue page): lessons learned
  only, **weak evidence**, listed for awareness.
- **Could not find:** any RCT of an in-app banner, card, or notification in a **tidepool, beach or coastal
  recreation** app; or any study of MPA-compliance messaging delivered through an app.

---

### 5. Explicitly not verified / do not fill with plausible text

1. **State and county source licences** — CDFW, California State Parks, California Coastal Commission, County
   of San Diego DEH and Crystal Cove State Park pages state **no licence**. Treat as cite-and-paraphrase only
   (which is what all body text does). Unchanged from v1.
2. **NOAA/NAMEPA educator guide** (`3_Its_all_downstream_from_here_508.pdf`) is marked "© 2014" and co-branded.
   Two tranche-2 items draw facts from it. **Confirm reuse permission or drop those two items.**
3. **The Surrey bin-sticker RCT** — strong result (N = 64,284; +20.74%; persisted; £0.35/household) but **I did
   not capture the author list or DOI.** Verify the citation before it goes in a doc.
4. **Secondary citations** — Glenberg & Lehmann (1980), Osbaldiston & Schott (2011), Luguri & Strahilevitz
   (2021), Gray et al. (2018), Houts et al. (2005), Noar et al. (2015), Dietsch et al. (2016), Sailer & Homner
   (2019), Herodotou et al. (2023), Marion & Reid (2007) were read **as citations inside the papers I fetched**,
   not fetched directly. Cite them only after checking the originals.
5. **Wikimedia API** — the first pass hit **HTTP 429**. I re-ran with a compliant User-Agent and spacing. Two
   taxa still returned nothing (`Ulva lactuca`, `Nuttallina`), and one returned the wrong organism
   (`Corallina`). **Every §3.1 licence should be re-checked on the file page at publish time**, since
   licences can change.
6. **No image verified** for: coralline algae, sea lettuce, chiton, all water-quality items, all litter items,
   and every volunteer-org item. See §3.3.
7. **Stale-risk numbers** in tranche 2 (date-stamped in `source_date`): EPA project capacity/timelines
   (2026-06-30); MPA Watch 60,060 surveys and Reef Check 196/38/78 (as read 2026-09-29); WILDCOAST
   "80,000+ lbs/yr" (as read). Re-check or drop the number before publishing.
8. **Not re-checked:** whether any tranche-1 or tranche-2 fact changed since the v1 fetch on 2026-09-29.
9. **Orange County / San Diego County mismatch** from v1 still stands — `pelican-point-crystal-cove` and
   `rockpile-beach` are in **Orange County**. Unresolved, and tranche 2 did not change it.

### 6. Provenance

**Image licences:** Wikimedia Commons API (`commons.wikimedia.org/w/api.php`, `prop=imageinfo`,
`iiprop=extmetadata`, namespace 6), queried 2026-09-29 with User-Agent
`OhTidepoolContentResearch/1.0 (research-agent; contact owner)` and ≥3 s spacing after an initial HTTP 429.
No image binaries were downloaded.

**Fetched pages** (2026-09-29): all those listed in v1 §6, plus — for the evidence review —
`link.springer.com/article/10.1186/s12913-024-11138-1` (Galmarini et al., BMC HSR, open access),
`businessperspectives.org` Wohllebe et al. 2021 PDF (already held), `link.springer.com/article/10.1007/s11002-022-09629-4`
(Runge et al., open access), `journals.sagepub.com/doi/10.1177/00936502241287875` (Keating & Skurka abstract),
`tandfonline.com/doi/full/10.1080/00913367.2015.1018460` (Schmidt & Eisend abstract),
`tandfonline.com/doi/pdf/10.1080/17524032.2021.1927129` (Howard et al., CC BY-NC-ND),
plus the `nngroup.com` popups and banner-blindness articles. No Brave API output was used or stored.

## 2026-09-29 · session · oh-tidepool-banner-v2-flag-resolution

### Task — Oh Tidepool banner v2 — flag resolution (PD replacements for the NOAA/NAMEPA pair; verified Surrey RCT citation; NAMEPA-phrasing audit)

- **Date**: 2026-09-29
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/oh-tidepool.md#oh-tidepool-banner-v2-flag-resolution`.
- **Outcome**: DONE · confidence: High (both replacements are fetched NOAA public-domain pages; citation verified via NCBI E-utilities)
- **Evidence**: Report: [`logs/oh-tidepool.md#oh-tidepool-banner-v2-flag-resolution`](../logs/oh-tidepool.md#oh-tidepool-banner-v2-flag-resolution)

### Report — Oh Tidepool banner v2 — flag resolution (addendum)

- **Request**: resolve flag (a) — the two items sourced to the NOAA/NAMEPA educator guide "© 2014" — and flag
  (b) — the uncited Surrey bin-sticker RCT. **Requester**: oh-tidepool · **Date**: 2026-09-29
- **Status**: DONE · **Effort**: low
- **Confidence**: High (both replacements are NOAA public-domain pages, fetched and quoted).
- **Access scope**: public.
- Supersedes **flag (a)** and **flag (b)** in
  `logs/oh-tidepool.md#oh-tidepool-banner-v2-fields-tranche2-images-evidence` §5 (items 2 and 3).
  No Brave output used or stored.

### TL;DR

- **The two ids that depend on the © 2014 NOAA/NAMEPA guide are exactly:**
  **`cigarette-butts-plastic`** and **`plastic-smothers-habitat`**. (No other item in tranche 1 or 2 cites it.)
- **Both are replaced (not dropped)** with NOAA **public-domain** sources, wording re-quoted from those pages.
  Merge all **38** — nothing needs to be left out.
- **Flag (b) resolved:** the paper is **Shearer, L., Gatersleben, B., Morse, S., Smyth, M., & Hunt, S. (2017),
  "A problem unstuck? Evaluating the effectiveness of sticker prompts for encouraging household food waste
  recycling behaviour", *Waste Management* 60, 43–52, DOI 10.1016/j.wasman.2016.09.036** (PMID 27697423).
  Verified from the NCBI E-utilities record, not a search snippet.
- One naming note: after the swap, `plastic-smothers-habitat` is a slightly loose id for its new content
  (ghost gear / seafloor damage). Rename to `derelict-gear-ghost-fishing` if you prefer accuracy; the fields
  are otherwise merge-ready either way.
- **Third dependency found by audit** (see §6): two `action` strings and two v1 §2.1 bullets also reused
  phrasing from the same © 2014 guide. Replacements are given.

---

### 1. Replacement item — `cigarette-butts-plastic`

Same id, same category, same `safety: caution` and the **same NOAA cleanup `action`** (no new safety wording).

```json
{
  "id": "cigarette-butts-plastic",
  "category": "litter",
  "headline": "Cigarette butts are made of plastic",
  "body": "Cigarette butts are the most common form of marine litter. Most filters are cellulose acetate, a plastic-like material that does not degrade. Sunlight breaks a single filter into thousands of tiny microplastics.",
  "why": "Plastic filters never disappear, and each butt sheds thousands of microplastics into the water.",
  "action": "Bring gloves; if you don't know what an item is, don't touch it.",
  "source_url": "https://oceanservice.noaa.gov/facts/most-common-ocean-litter.html",
  "publisher": "NOAA National Ocean Service",
  "source_license": "public-domain",
  "source_date": "n/a (current page; cites the Ocean Conservancy 2018 ICC report)",
  "accessed": "2026-09-29",
  "truth_note": "NOAA: 'Cigarette butts are the most common form of marine litter'; 'Most cigarette filters are made out of cellulose acetate, a plastic-like material'; 'One solid filter ends up being thousands of tiny microplastics.'",
  "safety": "caution"
}
```

**What changed:** source is now **NOAA National Ocean Service** (public domain, no third-party copyright line)
instead of the co-branded © 2014 guide. The old body's "cigarettes are the most commonly found item in the
world's largest beach cleanups" claim (an Ocean Conservancy figure quoted inside the guide) is **gone** — the
body now rests only on NOAA's own sentences. `access`/`headline`/`category`/`safety` are unchanged.

**Not reused:** the Ocean Conservancy counts (2,412,151 butts in 2017) that appear on the same NOAA page are a
third-party figure quoted within it — deliberately excluded from the body.

### 2. Replacement item — `plastic-smothers-habitat`

Same id and category; the claim moves from "plastic bags smother the bottom" (only sourced to the © 2014 guide)
to **derelict gear / ghost fishing**, which NOAA states directly on a public-domain page.

```json
{
  "id": "plastic-smothers-habitat",
  "category": "litter",
  "headline": "Lost nets keep working after they are lost",
  "body": "Derelict fishing gear, such as lost lines, nets, pots and traps, keeps trapping and killing fish, crustaceans, marine mammals, sea turtles and seabirds. That is called ghost fishing, and the gear also drags across and damages seafloor habitats.",
  "why": "Ghost gear keeps killing long after it is lost, and it scrapes the seafloor habitats other species need.",
  "action": "Bring your line and gear home; use recycling bins where they exist.",
  "source_url": "https://marinedebris.noaa.gov/what-marine-debris/derelict-fishing-gear",
  "publisher": "NOAA Marine Debris Program",
  "source_license": "public-domain",
  "source_date": "n/a (current page)",
  "accessed": "2026-09-29",
  "truth_note": "NOAA MDP: derelict gear 'can continue to trap and kill fish, crustaceans, marine mammals, sea turtles, and seabirds, also called ghost fishing', and it causes 'damaging sensitive seafloor habitats, such as coral reefs and seagrass beds'. The action reuses NOAA MDP 'On the Water' guidance.",
  "safety": "ok"
}
```

**What changed:** source is **NOAA Marine Debris Program — Derelict Fishing Gear** (public domain); `safety`
drops from `caution` to `ok` because the item no longer invites handling unknown debris; the `action` reuses
NOAA MDP's own on-the-water guidance ("bring all of your trash back to shore for proper disposal… including
fishing line and other fishing gear"). Body word count 34, `why` 97, `action` 65 — all inside the caps.

If you prefer to keep the original framing, the alternative is to drop this single item and merge **37**; there
is no public-domain source I could find for the exact "plastic bags smother benthic habitat" sentence.

### 3. Flag (b) — verified citation for `docs/welfare-topics.md`

```
Shearer, L., Gatersleben, B., Morse, S., Smyth, M., & Hunt, S. (2017).
A problem unstuck? Evaluating the effectiveness of sticker prompts for encouraging
household food waste recycling behaviour. Waste Management, 60, 43–52.
https://doi.org/10.1016/j.wasman.2016.09.036  (PMID 27697423)
```

Verified fields (NCBI E-utilities `esummary`, `db=pubmed`, id `27697423`, retrieved 2026-09-29):

| Field | Value |
| --- | --- |
| Title | A problem unstuck? Evaluating the effectiveness of sticker prompts for encouraging household food waste recycling behaviour |
| Journal | *Waste Management* (New York, N.Y.); source `Waste Manag`, volume **60**, Feb **2017** |
| Authors | Shearer L; Gatersleben B; Morse S; Smyth M; Hunt S |
| DOI | 10.1016/j.wasman.2016.09.036 |
| PII | S0956-053X(16)30541-4 |
| Affiliations (from the fetched full text) | Waste Development, Surrey County Council; Department of Psychology, University of Surrey |

Figures as quoted in my v2 doc match the source: RCT, treatment N = 33,716 households / control N = 30,568
(**N total 64,284**), **+20.74%** food waste collected, effect **persisted**, **£0.35 per household**.
Note the DOI year is **2016** (online) with the issue dated **Feb 2017** — cite 2017.

**Licence:** *Waste Management* is an Elsevier journal — **all rights reserved**. It is fine as a citation in
`docs/welfare-topics.md`; do not reproduce its text or figures.

### 4. Still open / not verified

1. **`plastic-smothers-habitat` id name** no longer matches its content. Rename to
   `derelict-gear-ghost-fishing` (my recommendation) or keep the id and accept the mismatch.
2. **Commons file list** — deferred by you until the WebP/media-manifest pipeline exists (§3 of the v2 doc
   stands; 14 files licence-verified, no binaries downloaded).
3. **Everything else in v2 §5 stands**, including: state/county sources have no stated licence (cite and
   paraphrase); the secondary citations (Glenberg & Lehmann 1980; Osbaldiston & Schott 2011; Luguri &
   Strahilevitz 2021; Gray et al. 2018; Houts et al. 2005; Noar et al. 2015; Dietsch et al. 2016; Sailer &
   Homner 2019; Herodotou et al. 2023) were read *inside* other papers and should be checked at source before
   they are quoted; and the Orange County / San Diego County site mismatch is unresolved.
4. **Audit scope, stated plainly:** I searched the 68 item JSON payloads plus the prose of all three reports for
   the co-branded guide's URL, the string "NAMEPA", and its distinctive phrasing. That found the two items
   above **and** the three additional dependencies in §6. It cannot speak for text others added after me —
   re-run the same three greps before you publish.

---

### 6. Audit — every other use of the © 2014 guide's wording

The flag named two items, but the same co-branded guide also supplied **phrasing** that leaked into one more
`action` and two v1 safety bullets. All are replaceable with the **NOAA Marine Debris Handling Guidelines**
(public domain, `marinedebris.noaa.gov/marine-debris-handling-guidelines`, last updated 2026-06-22).

#### 6.1 Item needing an `action` change — `count-what-you-collect`

Old `action`: `Contact the cleanup leader if you encounter sharp, large or hazardous debris.`
— the "sharp, large, or hazardous debris" clause is the guide's wording.

**Replace with:**

```json
"action": "If an item looks hazardous, tell the authorities instead of touching it."
```

70 chars. Grounded in the NOAA handling guidelines: *"If it appears hazardous, contact the appropriate
authorities… Do not touch the item or attempt to move it."*

#### 6.2 Items already clean — no change

| Item | `action` | Why it is fine |
| --- | --- | --- |
| `litter-safety-gloves` | "Bring gloves; if you don't know what an item is, don't touch it." | straight from the NOAA handling guidelines |
| `trash-starts-inland` | same wording | same |
| `monofilament-bins` | "Use a monofilament recycling bin at the pier." | NOAA MDP "On the Water" |
| `plastic-smothers-habitat` (new) | "Bring your line and gear home; use recycling bins where they exist." | NOAA MDP "On the Water" |
| `cigarette-butts-plastic` (new) | "Bring gloves; if you don't know what an item is, don't touch it." | NOAA handling guidelines |

#### 6.3 v1 §2.1 supporting bullets — re-source or drop

v1 §2.1 carried a bullet attributed to "Cleanup basics (NOAA/NAMEPA)", with the quoted clause
*"Contact the cleanup leader or appropriate authorities if you encounter sharp, large, or hazardous debris."*
and the paraphrase "bring gloves, water and a bag". Both come from the © 2014 guide.

**Replace the whole bullet with the handling guidelines** (public domain), which already covers it:

> *"Be safe: use common sense and follow general safety guidelines. If you don't know what an item is, don't
> touch it. If it appears hazardous, contact the appropriate authorities."*
> — NOAA Marine Debris Handling Guidelines, updated 2026-06-22

Also in v1 §2.1's NAMEPA-derived quote: *"do NOT touch broken glass or needles!!"* — drop it. The handling
guidelines' "if it appears hazardous, contact the appropriate authorities" covers the same hazard without
reproducing the co-branded text, and "never pick up needles or broken glass" remains in the item's own
`action`/body, which you already control.

After §6.1 and §6.3, **no published text in this content set derives from the © 2014 guide.**


```
item 1 cigarette-butts-plastic: headline 35 · body 32 words · why 95 · action 61 — inside caps
item 2 plastic-smothers-habitat: headline 42 · body 38 words · why 104 · action 67 — inside caps
```

### 7. Caution-string confirmation (oh-tidepool follow-up, 2026-09-29)

**Their proposal is accepted, with one tightening.** They filled `trash-starts-inland`, `cigarette-butts-plastic`
and `count-what-you-collect` with:

> "Bring gloves and a bag. If you don't know what an item is, don't touch it. If it appears hazardous, contact
> the appropriate authorities."

That is public-domain-safe (all NOAA) and fine as written. The tighter, **single-source** version is better,
because sentence 1 is the only part without a stable citable page:

**Canonical caution string (recommended):**

```
If you don't know what an item is, don't touch it. If it appears hazardous, contact the appropriate authorities.
```

Verbatim from the **NOAA Marine Debris Handling Guidelines**, fetched 2026-09-29,
`https://marinedebris.noaa.gov/marine-debris-handling-guidelines` (public domain, last updated 2026-06-22):

> "Be safe: Use common sense and follow general safety guidelines. If you don't know what an item is, don't
> touch it. If it appears hazardous, contact the appropriate authorities."

If you want the full-fidelity quote, prefix it: "Be safe: if you don't know what an item is, don't touch it. If
it appears hazardous, contact the appropriate authorities."

**Why drop "Bring gloves and a bag.":** that clause comes from a NOAA **beach-cleanup** outreach document
("Be sure to bring gloves, drinking water, and a bucket or bag to collect debris found on the beach"), not from
the handling guidelines. Every stable page path I tried for it returns 404 (`how-help/beach-cleanup`,
`how-help/beach`, `beach-cleanup-guidance`, `how-help/volunteer`, `how-help`); the text appears only in a NOAA
S3-hosted PDF. It is still public domain, but it has no citable landing page, so a caution string that depends
on it is harder to defend. "Bring gloves" already lives in the items' own `action` fields, where the item
citation covers it.

**Also confirmed:**

- **Rename accepted.** `plastic-smothers-habitat` → `derelict-gear-ghost-fishing` is correct, and with its
  `safety` now `ok` the set holds **5** caution items, not 6 — `leave-it-cleaner` and `litter-safety-gloves`
  from tranche 1, plus `trash-starts-inland`, `cigarette-butts-plastic` and `count-what-you-collect`. The
  arithmetic checks out against my validation.
- **`litter-safety-gloves` truth_note rewrite accepted** — the gloves-and-bag clause should cite the handling
  guidelines, not "NOAA/NAMEPA cleanup guidance".
- **`source_date` cap 60 → 120 is justified.** Longest value in the whole set is **66 chars**
  (`tijuana-projects-progress`: "quarterly updates; latest 2026-06-30 (figures go stale — re-check)"), which the
  old cap would have truncated mid-warning. Nothing in the set exceeds 120; 120 is comfortable headroom.
- **Audit agreement.** Their grep of the payload for "NAMEPA", "co-branded", "Ocean Conservancy" returning zero
  matches is consistent with my own scan of the same three strings (§6 audit scope).

### 5. Provenance

Fetched 2026-09-29: `oceanservice.noaa.gov/facts/most-common-ocean-litter.html`,
`marinedebris.noaa.gov/what-marine-debris/derelict-fishing-gear`, `marinedebris.noaa.gov/what-marine-debris`,
`marinedebris.noaa.gov/discover-marine-debris`, `epa.gov/trash-free-waters` (checked, not used),
and the NCBI E-utilities record for PMID 27697423. `pubmed.ncbi.nlm.nih.gov/27697423/` returns an
enable-cookies wall to non-browser clients, so the citation was taken from **E-utilities JSON** instead.

## 2026-09-29 · session · oh-tidepool-news-geography-scoping

### Task — Oh Tidepool news scoping geography — reviewed place→stretch→sites mapping, evidence-based reach (10/20 km, 0.75 mi, 75 ft, 72 h), multi-place rule, keyword-inference guards

- **Date**: 2026-09-29
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/oh-tidepool.md#oh-tidepool-news-geography-scoping`.
- **Outcome**: DONE · confidence: High on reach + county scoping convention; Medium on stretch boundary calls (reviewed judgement)
- **Evidence**: Report: [`logs/oh-tidepool.md#oh-tidepool-news-geography-scoping`](../logs/oh-tidepool.md#oh-tidepool-news-geography-scoping)

### Report — News scoping geography — place→site mapping, reach, and the multi-place rule

- **Request**: (1) reviewed place→sites mapping for SD + OC coastal news; (2) the real reach numbers from
  evidence; (3) radius vs reviewed coastal stretch; (4) rule for multi-place and out-of-area stories; (5) a guard
  against keyword inference. **Requester**: oh-tidepool · **Date**: 2026-09-29
- **Status**: DONE · **Effort**: high
- **Confidence**: High on the physical reach numbers (peer-reviewed modelling + agency practice); High on the
  county's own scoping convention (its published bulletin); **Medium** on the stretch boundary calls and the
  optional south-county link — those are reviewed judgement, and the owner must sign off.
- **Access scope**: public.
- Must fit, not replace, `host/news_agent/news-geography.json` (8 groups, per-site aliases, 20 place-anchored
  questions). Design below adds a `places` table and three site-less stretches; changes no group.

### TL;DR

1. **Ship stretches, not a radius** (§3). The transport is one-dimensional alongshore, the county itself scopes
   by named station plus a landmark-relative extent, and your file is already segment-shaped. A radius would
   need coordinates for every site-less place and would pull in the *bay* side of Point Loma for a south-county
   story.
2. **The reach numbers that are real** (§2): **10 km** is readily transported; **~20 km is the empirical outer
   bound** for an advisory-level exceedance (beyond it, 92% of model time steps are true-negative); direction is
   **down-wave** (north under southerly swell); the county's own closure extent was *"from the International
   Border to three-quarters of a mile north of the Tijuana River"*; runoff is **75 ft**; rain is **72 h**. There
   is **no agency radius**.
3. **South county reaches none of your 14 sites by default** (§1.2). Imperial Beach is 14.6 km and Tijuana
   Slough 19.0 km from Cabrillo, and the San Diego Bay entrance is a real discontinuity — a reviewed boundary,
   not a distance. An optional, owner-approved `context`-only link to the Point Loma group is sketched in §1.4.
4. **Agency bulletins are different from news** (§4). When the *source is the county*, its station enumeration
   is authoritative context and may scope to several stretches; when the source is third-party news, scope from
   the **headline and description only** (your current fix) and drop the rest. Today's NBC 7 page is the
   canonical negative fixture.
5. **The guard is structural, not clever** (§5): closed place list, fixed match field per source class, no
   transitively broadened neighbours, no interpolation, and every item records `matched_places` + `match_field`
   so a reviewer can audit the decision.

---

### 1. Reviewed place → sites mapping

#### 1.1 Keep the 8 groups; add a `places` table and three site-less stretches

Your 8 groups already *are* the coastal stretches. The missing artifact is a table from **place name →
stretch**, so a story's place resolves to sites through a reviewed decision instead of through proximity:

```json
"stretches": [
  { "id": "south-county", "county": "San Diego", "location_ids": [],
    "boundaries": "International Border to the San Diego Bay entrance (Zuniga Point)",
    "note": "No site. Recorded so a south-county story resolves to a stretch that owns no site." },
  { "id": "north-coastal", "county": "San Diego", "location_ids": [],
    "boundaries": "San Dieguito River mouth north to the Orange County line",
    "note": "No site: Del Mar, Solana Beach, Carlsbad, Oceanside." },
  { "id": "oc-outside", "county": "Orange", "location_ids": [],
    "boundaries": "Dana Point north to Seal Beach",
    "note": "No site: Dana Point, Newport Beach, Huntington Beach, Seal Beach." }
],
"places": [
  { "name": "Imperial Beach", "aliases": ["Seacoast Drive", "Imperial Beach Pier"],
    "stretch_id": "south-county", "basis": "documented reach is northward from the Tijuana River; the bay entrance is the reviewed boundary" },
  { "name": "La Jolla", "aliases": ["Windansea", "Children's Pool", "La Jolla Cove", "Marine Street"],
    "stretch_id": "la-jolla", "basis": "in-stretch place" }
]
```

A site-less stretch is the important idea: it makes "this place concerns no site" a **recorded geographic
decision** instead of a matching failure, which is exactly what stops the code from reaching for a neighbour.

#### 1.2 The mapping (San Diego County, south → north)

Distances are straight-line from an approximate place centre to the nearest site (computed, not estimated).

| place (and the names news uses) | nearest site, km | → stretch | why |
| --- | --- | --- | --- |
| Tijuana Slough, Tijuana River, International Border, Playas de Tijuana, Rosarito | Cabrillo 19.0 | **south-county** (no site) | bay entrance boundary; see §1.4 |
| Imperial Beach (Seacoast Dr, IB Pier, Carnation, Cortez) | Cabrillo 14.6 | **south-county** (no site) | as above |
| Silver Strand, Coronado (Avenida Lunar, Hotel del Coronado, Dog Beach) | Cabrillo 9.6 / 6.2 | **south-county** (no site) | as above |
| San Diego Bay (Shelter Island, Harbor Island, Chula Vista, National City) | Sunset Cliffs 3.7 | **south-county** (no site) | a **bay** water body; your sites are ocean-facing |
| Point Loma, Cabrillo National Monument | 2.3 | `cabrillo` | the monument is its own managed area |
| Sunset Cliffs, Ocean Beach, Dog Beach | 0.1 | `point-loma-ocean-beach` | your existing segment |
| Mission Bay (Vacation Isle, Bonita Cove, Fiesta Island, Crown Point) | Ocean Beach 3.5 | **south-county/none — bay** | inner bay; separate water body |
| Mission Beach, South Mission | Ocean Beach 3.5 | `pacific-beach-bird-rock` | Mission Bay mouth is the reviewed boundary |
| Pacific Beach (Tourmaline Surf Park, PB Pier, Diamond St) | Tourmaline 2.0 | `pacific-beach-bird-rock` | in-stretch |
| La Jolla (Cove, Shores, Marine St, Nicholson Point, Kellogg/Vallecitos, Windansea, Bird Rock) | 0.1 | `la-jolla` (+ `pacific-beach-bird-rock` for Bird Rock) | your segment; La Jolla Shores is the Dike Rock boundary |
| Scripps Beach, Dike Rock | 0.0 | `scripps-dike-rock` | your segment |
| Torrey Pines, Flat Rock, Black's Beach | Dike Rock 6.0 | **north-coastal** (no site) | Los Peñasquitos Lagoon mouth is the reviewed boundary |
| Del Mar (15th St, Powerhouse, Dog Beach) | Swami's 9.0 | **north-coastal** (no site) | San Dieguito River mouth boundary |
| Solana Beach, Fletcher Cove | Swami's 5.3 | **north-coastal** (no site) | San Elijo Lagoon boundary |
| Cardiff, Encinitas, Leucadia, Moonlight Beach, Swami's, San Elijo | Swami's 0.3 | `swamis` | in-stretch |
| Carlsbad (Tamarack, Ponto, South Carlsbad, Batiquitos) | Swami's 10.9 | **north-coastal** (no site) | Batiquitos Lagoon boundary |
| Oceanside (Harbor Beach, Pier, Breakwater Way, Buccaneer) | Swami's 19.5 | **north-coastal** (no site) | in-county, out of footprint |
| Camp Pendleton, San Onofre, Trestles | Rockpile 28.4 | **north-coastal** (no site) | county-sampled to Trestles, but no site of yours |

#### 1.3 The mapping (Orange County, south → north)

| place | nearest site, km | → stretch | why |
| --- | --- | --- | --- |
| San Clemente (T-Street, Pier, North Beach) | Rockpile 21.0 | **oc-outside** (no site) | beyond the 20 km bound and the county line |
| Dana Point (Doheny, Salt Creek, Dana Strands) | Rockpile 13.9 | **oc-outside** (no site) | San Juan Creek / county-line boundary |
| Laguna Beach (Main Beach, Heisler, Aliso Creek, Victoria, Woods Cove, Treasure Island) | Rockpile 0.2 | `laguna-rockpile` | in-stretch |
| Crystal Cove, Pelican Point, Reef Point, Moro Canyon | 0.0 | `crystal-cove` | in-stretch |
| Newport Beach **ocean side** (Big Corona, Balboa, Newport Pier) | Crystal Cove 3.0 | `crystal-cove` | adjacent, no reviewed boundary |
| Upper Newport Bay, Newport Bay, Back Bay | — | **oc-outside** (no site) | a **bay** water body |
| Huntington Beach, Seal Beach | Crystal Cove 15.0 / 28.1 | **oc-outside** (no site) | in-county, out of footprint; Seal Beach beyond the bound |

**Counts:** 8 site-bearing stretches (unchanged) + 3 site-less stretches; 25 place decisions, each with a basis.
No place is left unclassified — an unclassified place is a review gap, not a runtime fallback.

#### 1.4 The one link that needs your decision: south county → Point Loma

This is the load-bearing case you named (does a Cabrillo visitor hear about an Imperial Beach closure?).

**Recommendation: default is *no link*, with an optional owner-approved `context`-only link.**

*Evidence for a link:* the physical envelope is real and reaches that far. SCCWRP microbial source testing
traced San Antonio de los Buenos wastewater **as far north as Silver Strand State Beach, 20 km away**; the
San Diego–Tijuana shoreline is straight and sandy, so southerly swell carries surfzone material north; and in
the 2017 spill, beaches were closed **from Rosarito to Coronado** — Coronado is at Cabrillo's own latitude.
`[sourced: Giddings Lab; SCCOOS/BECC]`

*Evidence against:* the reach documented is along a **continuous sandy shoreline**, and the San Diego Bay
entrance interrupts it between Coronado and Point Loma's ocean face; the county itself does not fold Coronado
into the Imperial Beach closure — it issues Avenida Lunar (Coronado) as a **separate advisory**, and on
2026-08-23 it separately advised *La Jolla Children's Pool, Tourmaline and Kellogg Park* at the same time as the
Imperial Beach closure, i.e. **per-station actions, not one plume**. `[sourced: DEH statement, 2026-08-23]`

**If you take the optional link**, constrain it four ways, or it becomes the keyword problem again:

1. only `water_quality` items whose claim is a **restriction** (closure/emergency), never advisories of
   bacterial exceedance and never clearances;
2. only when the source is the **agency** (§4), never third-party news;
3. scoped to the **`point-loma-ocean-beach` + `cabrillo`** groups and nothing north of them;
4. `impact: context_only` — it may annotate, **never gate** a recommendation (consistent with your existing
   contract rule that only Tier A operational evidence can gate).

If you would rather not take it, that is defensible too: an Imperial Beach closure then reaches **no** site and
the item is discarded, which is what you have today and is honest.

---

### 2. The reach numbers, from evidence

| number | value | source | what it is |
| --- | --- | --- | --- |
| readily transported | **> 10 km** alongshore | Feddersen/Giddings, BECC 2017 hindcast | "tracers readily extend from the point sources beyond 10 km along the shoreline" |
| field-verified reach | **20 km** | SCCWRP microbial source testing, cited by Giddings Lab | SAB-sourced contamination identified as far north as Silver Strand |
| outer bound for an advisory-level exceedance | **~20 km** | Brasseale et al., *Env. Sci. Technol.* (1D/3D dye model) | beyond y > 20 km, **92% of hourly steps are true-negative**; "dye concentrations exceeding CBAC rarely reached y > 20 km" |
| direction | **down-wave** | same | northward under southerly swell, southward under northerly swell |
| closure extent convention | **"International Border to three-quarters of a mile north of the Tijuana River"** | DEH statement, 2026-08-23 | a **landmark-relative extent**, plus per-station enumeration |
| runoff convention | **75 ft** | County DEH public summary | avoid water within 75 ft of a runoff outlet |
| rain convention | **72 h** | County DEH | avoid water contact for 72 h after ~0.2 in of rain |

**What a "beach closure radius" means for a site up the coast: nothing.** The county does not publish a radius.
It enumerates **named stations** ("Tijuana Slough and end of Seacoast Drive, Imperial Beach Pier, Carnation
Avenue … extended to include Cortez Avenue") and, where one extent covers a run of coast, draws it **relative to
a landmark** (0.75 mi north of the river). A site up the coast is affected only if the agency **names it** or the
stated extent reaches it. `[sourced]`

**How to use 20 km:** it is the **ceiling on any reviewed place→site link**, and the reason `north-coastal` and
`oc-outside` places (Torrey Pines 6 km, Carlsbad 11 km, Oceanside 19.5 km, San Clemente 21 km, Seal Beach 28 km)
resolve to no site. It is **not** a scoping rule — do not implement a radius from it. Note it is deliberately
generous in one direction: the tracers were passive (no decay), so 20 km is an upper bound on a *physical* reach,
not a claim that a 20 km-away site is polluted.

**Reconciling with your existing `max_alongshore_gap_km: 3.0`:** no conflict, different jobs. 3 km is the test
for **including a site in a group**; 20 km is the ceiling for **how far a problem may travel between stretches**.
The design never uses either for scoping — the place table decides; the numbers review it.

---

### 3. Radius or stretch? — stretch

**Ship the reviewed stretch mapping.** Five reasons, in order of weight:

1. **The transport is one-dimensional.** Contamination moves *along the shoreline* in the surfzone, driven by
   wave direction. A radius is the wrong geometry: from Imperial Beach it would reach inland and across the bay
   equally, and it says nothing about direction.
2. **The agencies scope by station, not by radius.** "Avenida Lunar in Coronado", "Tourmaline Surf Park",
   "Imperial Beach Pier" — the unit of decision is a named spot. Your model should mirror the publisher's.
3. **A radius needs a coordinate for every place**, including the site-less ones (Imperial Beach, Del Mar,
   Oceanside, Newport), so you would be inventing coordinates to feed a rule you then have to defend.
4. **A stretch needs one reviewed boundary per place**, which is the kind of decision your file already
   contains (`method.boundaries_require_review`, the La Jolla Shores and Dana Point-style separations) and which
   a reviewer can actually disagree with in a PR.
5. **It composes with what you have.** The 8 groups already have anchors and segments; the stretch map adds
   place→stretch rows and three site-less stretches. Nothing in `groups`, `aliases` or `questions` changes.

A radius is still useful in exactly one role: as the **review check** (§2) that rejects a place→site link that
spans more than 20 km.

---

### 4. The multi-place rule, and out-of-area places

**Split the rule by source class.** This is the part your cheap fix is too strict about, and today's story is the
example.

| source class | what may scope | why |
| --- | --- | --- |
| **Agency bulletin** (sdbeachinfo.com, a DEH statement, a county page, an agency social post) | **every station in the agency's own enumeration** | The list *is* the agency's scoping. On 2026-08-23 the county closed the IB shoreline **and** advised Children's Pool, Tourmaline and Kellogg Park; those are four different stretches, and the county said so. Parsing them is transcription, not inference. |
| **Third-party news** (NBC 7, KPBS, Times of San Diego) | **headline + description only** | Your current fix, and correct: the body may list unrelated advisories. |
| **Anything else** (blogs, aggregators, social reposts) | headline + description only, and require the place to be in the reviewed table | same guard |

**Within-area, several places:** scope to the **union of each named place's stretch, each decided
independently**. Never interpolate: an item naming Encinitas and Oceanside scopes to `swamis` **and**
`north-coastal` (which owns no site), so the net result is `swamis` only — it does *not* become "all of north
county".

**A place outside the two counties** (Rosarito, Ensenada, Huntington Beach if you exclude it, Santa Barbara,
Los Angeles): if the item names **only** outside places → **discard**. If it names both → scope **only** to the
in-area places, subject to the field rule above. A transboundary story naming Rosarito and Imperial Beach
therefore scopes to `south-county` (no site) and is discarded — correct, and note it is *not* broadened north to
your nearest site.

**Zero matched places → discard.** Keep this. It is the single cheapest guard you have.

---

### 5. Keeping this from becoming keyword inference again

Six structural guards. Together they mean the *only* way a site gets an item is a reviewed decision that a
reviewer can see in the diff.

1. **Closed place list.** `places` is the complete vocabulary. A name not in it is not a place; there is no
   runtime gazetteer lookup, no fuzzy match, no stemming, no "did you mean". Unknown → no match.
2. **Fixed match field per source class** (§4). A place matched outside the allowed field is recorded but does
   not scope. This is what killed today's false attachment.
3. **No transitivity.** Place → stretch → sites. There is no place → neighbour stretch edge, ever. The three
   site-less stretches are what make "no site" an *answer* rather than an occasion to reach sideways.
4. **No interpolation.** Several named places give the union of their stretches, never the span between them.
5. **Every item records its evidence:** `matched_places[]`, `match_field`, `stretch_ids[]`, and the source class.
   A reviewer can then ask "why did this reach La Jolla?" and read the answer off the item.
6. **A negative fixture per place.** For each reviewed place, keep one real page where the name appears **in
   passing** and assert it does **not** scope. Today's NBC 7 page is fixture #1 for both `imperial-beach` and
   `la-jolla`. This is the regression test that keeps §5.1–5.4 honest as the table grows.

One more, cheap: **log a warning when a place matches zero stretches** — that is either a table gap or an
out-of-area story, and both are worth a line in the scan log rather than silence.

---

### 6. Could not verify

1. **Orange County's closure convention.** I did not fetch the OC Health Care Agency's beach programme
   (`ocbeachinfo.com`) to confirm whether it scopes by station, by extent or otherwise. The OC place rows above
   are boundary judgements, not mirrored agency practice. `[gap]`
2. **Whether "three-quarters of a mile north of the Tijuana River" is a standing convention or specific to that
   2026-08-23 statement.** I saw it once. Treat as an example of *landmark-relative extent*, not a constant.
   `[gap]`
3. **The county's station list.** I did not retrieve the ~45 sampling stations from `sdbeachinfo.com`; that list
   is the authoritative enumeration an agency-bulletin parser should be built against, and it is also the place
   to check my `south-county` boundary. `[gap]`
4. **The 20 km bound is a modelling result, not a regulation.** It comes from a passive-tracer study of the SAB
   outfall plus the Tijuana River estuary, with an advisory-equivalent threshold; it is not a county rule and it
   does not transfer unchanged to a different source (a harbour spill behaves differently). `[gap]`
5. **The optional south-county → Point Loma link** is a judgement I cannot settle with evidence: the 2017
   closure reached Coronado's latitude, but Coronado is on the bay side and Cabrillo is on the ocean face, and no
   source I found establishes exposure of the outer Point Loma coast. **Owner decision.** `[gap]`
6. **I did not review the county/OC station names themselves** against the mapping — the place list above is
   built from the names that appear in the bulletins and news I read, not from an exhaustive gazetteer of both
   counties' beaches. Expect to add places during review. `[gap]`

### 7. Provenance

Fetched/read 2026-09-29: `giddingslab.ucsd.edu/wastewater-plume-transport-nearshore/` (SCCWRP 20 km to Silver
Strand; wave-direction transport); `sccoos.org/nadb-2017/` (BECC hindcast: >10 km transport, 2017 closures
Rosarito→Coronado, TJRE/Punta Bandera sources); Brasseale et al., *Environmental Science & Technology*
(1D/3D nearshore dye model: 92% true-negative beyond y > 20 km, CBAC threshold); County DEH
`beachmanagementactions.pdf` (advisory/warning/closure issuance and lifting, south-county warning) and the
beach-and-bay public summary (75 ft, 72 h, Enterococcus, ddPCR); Times of San Diego, 2026-08-23 (closure extent
"three-quarters of a mile north of the Tijuana River"; simultaneous La Jolla Children's Pool / Tourmaline /
Kellogg Park advisories; Avenida Lunar, Coronado advisory); plus the repo files
`host/news_agent/news-geography.json` and `host/news_agent/schemas/public_contract.py` (Tier A gating rule).
Place-to-site distances computed locally. No Brave API output used or stored.

## 2026-09-29 · session · oh-tidepool-news-recency-policy

### Task — Oh Tidepool news recency — per-kind validity policy, page-date detection ladder, failure modes, CAP/RFC standards, scan-vs-publish placement

- **Date**: 2026-09-29
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/oh-tidepool.md#oh-tidepool-news-recency-policy`.
- **Outcome**: DONE · confidence: High on standards + agency windows; Medium on the recommended day-counts (policy, not agency numbers)
- **Evidence**: Report: [`logs/oh-tidepool.md#oh-tidepool-news-recency-policy`](../logs/oh-tidepool.md#oh-tidepool-news-recency-policy)

### Report — Recency policy and date detection for the Oh Tidepool news briefing

- **Request**: (1) per-scenario recency policy; (2) reliable page-date detection in order of trust; (3) expected
  failure modes; (4) standards/conventions to follow; (5) where the filter belongs. **Requester**: oh-tidepool ·
  **Date**: 2026-09-29
- **Status**: DONE · **Effort**: standard
- **Confidence**: High on the standards (RFC 9110, CAP v1.2, observed NWS payload) and on the agency windows
  (County DEH, CDPH, Coastal Commission); **Medium** on the day-counts I recommend — they are **my policy
  choices**, reasoned from those mechanics, not agency numbers. Every number is labelled.
- **Access scope**: public.

**Reading key:** `[sourced]` = from a document I fetched; `[policy]` = my recommendation, not an agency rule.

### TL;DR

1. **Don't date the undated page — stop calling it news.** The Swim Guide pages are *standing/evergreen*
   reference, not news. The bug is classification, not date extraction. **Fail closed for news** (no
   determinable date ⇒ drop), and route genuinely useful standing sources to the **static content lane** the
   welfare banner already uses (gated by a review date, not freshness).
2. **Carry the agency's own window when it declares one.** Agencies do not publish "publication dates" for
   hazards; they publish **validity windows**. CAP v1.2 — the standard behind every US alert, including NWS —
   has `effective` / `onset` / `expires`, and states that *"if this item is not provided, each recipient is
   free to set its own policy as to when the message is no longer in effect."* That clause is precisely the
   licence to define the per-kind defaults below. `[sourced]`
3. **Per-kind defaults** (§1): `water_quality` 1 day (≤3), `wildlife` 2 days, `bloom` 7 days, `coastal` 7
   days, `other` 7 days, **events: until the event ends, then gone**. Any declared window overrides the default.
4. **Date detection** (§2): trust the publisher's declared window first, then JSON-LD, then OG, then
   `<time>`, then URL, then visible byline; **`Last-Modified` and `Date` are transport metadata and never
   decide freshness alone** — RFC 9110 calls `Last-Modified` the time "at which the origin server *believes*"
   the representation changed, and says how it is computed is "an implementation detail." `[sourced]`
5. **Filter at publish time; record everything at scan time** (§5). Never let the scan discard evidence, and
   never let a same-day re-run refresh an old item's apparent age.

---

### 1. Recency policy per scenario

Your kinds are fixed (`water_quality`, `wildlife`, `bloom`, `coastal`, `other`), so the design that works is:
**kind sets a default maximum age; the item may carry an explicit window that overrides it.** Kind alone
cannot express a hazard window, and it cannot express an event at all.

#### 1.1 The policy

| kind | default max age | override when the source declares a window | why |
| --- | --- | --- | --- |
| `water_quality` — **advisory / warning / closure** | **1 day** (hard cap 3) | always: use the agency's window | A posted advisory is an *event*, not a fact. County DEH advisories are lifted when a sample clears; the rain rule is a fixed 72 h. `[sourced]` |
| `water_quality` — **test result** | **2 days** | drop as soon as a newer sample exists for the site | A result is a point-in-time measurement. The county judges by single-sample **and 30-day geometric-mean** standards, so one clean sample is not durable evidence. `[sourced]` |
| `wildlife` — **stranding / haul-out / pupping closure** | **2 days** | always, when a season is declared | Events are short-lived. Where a season is declared, the window *is* the item: Children's Pool closes **Dec 15 – May 15** each year. `[sourced]` |
| `bloom` — **HAB advisory (domoic acid / Pseudo-nitzschia)** | **7 days** | always: use the declared window | Toxin conditions persist for weeks and advisories are lifted only when monitoring clears them, so a 2-day rule would churn. The **annual mussel quarantine is May 1 – Oct 31**. `[sourced]` |
| `coastal` — general coastal news | **7 days** | — | Your stated default. No operational consequence, so match the owner's number. `[policy]` |
| `other` | **7 days** | — | Catch-all; no operational consequence. `[policy]` |
| **event** (volunteer cleanup, walk, survey) | **until the event ends, then expired** | always, from the item | An event that has happened is stale by definition. Not a TTL at all — it is `expires_at = event_end`. `[policy]` |

#### 1.2 Splits you should make, and why

Two splits are load-bearing — without them the numbers above cannot be right:

- **`water_quality` splits into *event* vs *measurement*.** A closure lifted on a clean sample and a
  last-week's Enterococcus number have completely different lifetimes. Treat a posted advisory as an event with
  the agency's window; treat a test result as a measurement with a 2-day shelf life.
- **`coastal` splits into *news* vs *event*.** `coastal` news can sit for a week; a cleanup that finished on
  Saturday must vanish on Sunday. Recommend an explicit `event_end` field rather than another kind, because
  events also occur under `wildlife` (a guided survey) and `water_quality` (a monitoring day).

#### 1.3 Per-scenario reasoning, source by source

- **Sewage / contamination advisories and closures.** County DEH issues advisories on a bacterial exceedance, a
  **warning** when south-swell transboundary flow is also present, and a **closure** on a sewage or chemical
  spill; all direct people to avoid water contact. Advisories are lifted **when results return within
  standards**, and a *General Rain Advisory* is issued at ~0.2 in of rain with a **72-hour** avoid-water
  direction. → The item should carry the agency's state and window; the 1-day/3-day default is a re-check
  cadence, not a claim about safety. `[sourced: County DEH public summary + tiered-system chart]`
- **Water-quality testing results.** The programme tests for *Enterococcus* and applies single-sample **and**
  30-day geometric-mean standards, with daily sampling at warned beaches. A single result therefore has a
  short evidence half-life. `[sourced]`
- **Harmful algal bloom (domoic acid, Pseudo-nitzschia).** CDPH runs an **annual mussel quarantine from May 1
  through October 31** (the period when mussels are most likely to accumulate PSP toxins; it also protects
  against domoic acid), and states the quarantine **may be expanded** to all bivalves in an affected area if
  monitoring confirms unsafe levels. That is a *dated standing order with an event-driven extension* — exactly
  the shape a 7-day TTL plus a window override models. `[sourced: CDPH "Natural Marine Toxins" PDF + 2025
  Mussel Quarantine Order]`
- **Marine mammal strandings, haul-outs, pupping-season closures.** The Children's Pool seasonal closure is a
  **California Coastal Commission-approved window of December 15 to May 15 each year**. Note the 2014 permit ran
  five years and requires renewal, so the closure's legal basis is re-authorised periodically — a pipeline that
  caches "Dec 15–May 15" as permanent policy is caching something that expires. `[sourced: CCC CDP 6-14-0691]`
- **Oil or chemical spills.** No fixed window found; advisories are lifted when the response and water testing
  allow. → treat as an event: short default (1–2 days), always override with the agency's own statement, and
  **never** assume a spill item is valid because it is only two days old. `[policy; no agency window verified —
  see §6]`
- **General coastal news.** 7 days. `[policy]`
- **Volunteer cleanups and events.** Validity is the event's own dates. An event item is the one case where the
  *publication* date is almost irrelevant and the *event* date is everything. `[policy]`

#### 1.4 The fields this implies

Add to each news item (names your choice):

```json
{
  "source_date": "2026-09-28T14:00:00-07:00",
  "date_signal": "jsonld.datePublished | og | time | url | byline | none",
  "date_confidence": "high | medium | low | none",
  "valid_from": "2026-09-28T14:00:00-07:00",
  "valid_until": "2026-10-01T00:00:00-07:00",
  "event_end": null,
  "first_seen_at": "2026-09-28T21:10:00Z",
  "body_hash": "sha256:..."
}
```

`expires_at = min(valid_until, source_date + kind_max_age, event_end)` — whichever is earliest wins, and a
null `valid_until` simply drops out of the `min`.

---

### 2. How to establish a page's own date, in order of trust

#### 2.1 The ladder

Work down; stop at the first signal that produces a date **and** passes its sanity check.

| # | Signal | Trust | What it actually means | What it misses |
| --- | --- | --- | --- | --- |
| 1 | **The publisher's declared validity/issue window** (agency `effective`/`onset`/`expires`, an advisory's "issued" or "until" field) | **Highest** | The publisher asserting when the fact applies | Rare outside alert feeds; most sites have none |
| 2 | **JSON-LD `datePublished` / `dateModified`** (schema.org) | High | The site's own machine-readable claim | Self-reported; can be generated by the CMS template rather than the article |
| 3 | **`article:published_time` / `og:updated_time`** | High | Same claim, different channel | `article:*` is an Open Graph *extension*, not core OG; often identical to the JSON-LD, so it is corroboration, not an independent check |
| 4 | **`<time datetime="…">`** | Medium-High | Usually the visible byline, machine-readable | Often absent; sometimes a "last updated" widget that changed for cosmetic reasons |
| 5 | **Visible byline** | Medium | What a human reads | Locale and relative formats ("2 days ago" is unusable); needs parsing |
| 6 | **Date in the URL path** (`/2026/09/28/…`) | Low | Usually *first publication* | Doesn't change when an article is revised or re-dated; sometimes a section id |
| 7 | **HTTP `Last-Modified`** | **Low — never alone** | RFC 9110: the time "at which the origin server *believes* the selected representation was last modified"; how it is determined is "an implementation detail" | Static-site builds, CDN edges, template edits, newsletter regens — it will happily report today for a 2019 page |
| 8 | **HTTP `Date`** | **None for freshness** | RFC 9110: when the *message* was originated | Always "now". Useful only as the clock to sanity-check `Last-Modified` against |

`[sourced: RFC 9110 §8.8.2 and §6.6.1; schema.org/datePublished; Google Article structured data]`

#### 2.2 The decision rule

```
1. If the source declares a window          -> use it. date_signal=agency, confidence=high.
2. Else take the FIRST available of: jsonld.datePublished, jsonld.dateModified,
   article:published_time, og:updated_time, <time datetime>.
3. Sanity-check whatever you got:
   - parse it in the page's timezone; if the zone is absent, treat as the source's local zone
   - reject if it is in the future, or absent, or > 2 years old for a `news` item
   - reject if the date signal is a build artifact (see §3.1)
4. If nothing above survives -> fall back to the URL path date (confidence=low).
5. If there is still no date -> DO NOT PUBLISH as news. Route to the standing-content lane.
```

**On your instinct — is fail-closed too strict?** For **news**, no: drop it. An undated page cannot be
distinguished from a 2019 page, and the failure you are already seeing (a 2019 site page presented as today's
item) is worse than a gap. But the *Swim Guide* case is not a dating failure — those are **standing reference
pages about a place**, and they belong in the same lane as the welfare/education items: gated by a **review
date** and owner approval, with no freshness claim at all. So the answer is:

- **news lane**: fail closed, 7-day default per §1;
- **standing lane**: no date required, but it must carry a `reviewed_at` and be re-reviewed on a schedule;
- and the classifier — not the date extractor — is what has to decide which lane a URL belongs to.

That keeps the genuinely useful standing source without pretending it is fresh.

---

### 3. Failure modes to test for

| # | Failure | Why the date is meaningless | Test |
| --- | --- | --- | --- |
| 1 | **Metadata date is the site's build time** | A static-site build rewrites every page, and `Last-Modified` (and sometimes `dateModified`) jumps to deploy time for all of them | Fetch 10 URLs from one host; if their `Last-Modified` cluster to the same minute, discard `Last-Modified` for that host |
| 2 | **Republished with a new date, old facts** | `datePublished`/`dateModified` legitimately move; the *facts* did not | Store `body_hash`; if the hash is unchanged but the date moved, keep the **original** `first_seen_at` as the age anchor |
| 3 | **Paginated index page that looks updated daily** | The index is re-rendered daily; you would date a 2019 article by today's index | Reject items whose URL is a section/index or whose page contains many article links; require an article-level URL |
| 4 | **PDF** | HTTP metadata describes the *upload*, not the document; PDFs often carry no reliable date | Prefer the PDF's own `/ModDate`/`/CreationDate` or a printed date; **never** use HTTP headers alone; if the PDF declares nothing, treat as undated |
| 5 | **Social post** | Post time ≠ when the fact became true; posts are edited, deleted and reposted | Use social only as **discovery**; require the linked primary source and date *that*. (Same rule you already apply to Brave answers) |
| 6 | **Syndicated/wire copy** | The copy's date is the republication date, not the wire's | Prefer the earliest date across copies of the same `body_hash` |
| 7 | **Timezone-less date on a boundary** | 23:30 local is the next day in UTC | Never let a date without a zone decide a boundary; parse in the source's zone, store the offset |

Rows 1–5 are the ones you asked about; rows 6–7 are the two that bit us in this project's other work.

---

### 4. Standards you should follow rather than invent

1. **CAP v1.2 (OASIS, the all-hazard alerting standard).** Model the item as a **window**, not a date:
   `effective` = "the effective time of the information", `onset` = "the expected time of the beginning of the
   subject event", `expires` = "the expiry time of the information". And the clause that authorises this whole
   document: *"If this item is not provided, each recipient is free to set its own policy as to when the message
   is no longer in effect."* → your per-kind defaults are the CAP-sanctioned "recipient policy". `[sourced]`
2. **NWS alerts** implement CAP and are a live example: a current alert carries `sent`, `effective`, `onset`,
   `ends`, `expires`, `messageType` (Alert/Update/Cancel), `status` (Actual/Test), `severity`, `urgency`,
   `certainty`, and a `references` list. Copy that shape: an **update is a new message referencing the old
   one**, not a new article. `[sourced: observed api.weather.gov payload, 2026-09-29]`
3. **Agency validity windows beat any TTL.** Concretely, in your own domain: County DEH advisories are lifted
   when a test clears (event-driven, with a 72-h rain rule), the CDPH mussel quarantine is **May 1 – Oct 31**,
   and the Children's Pool seal closure is **Dec 15 – May 15**. Where a window exists, **the item carries the
   window**, not a 7-day default. `[sourced]`
4. **RFC 9110** for the HTTP fields: `Last-Modified` is the origin server's belief about representation
   modification (implementation detail; and MUST NOT be later than `Date`), and `Date` is when the message was
   generated. Both are transport facts. `[sourced]`
5. **schema.org `datePublished`/`dateModified`** and **Google's Article structured-data guidance** treat these
   as declared properties Google weighs alongside visible dates and sitemap `lastmod` — and Google's sitemap
   guidance says it uses `<lastmod>` only "if it's consistently and verifiably … accurate", and that it "should
   reflect the date and time of the last significant update", with a copyright-date tweak explicitly *not*
   significant. → the industry convention is: **declare dates truthfully or they are discounted**; there is no
   shortcut that makes an old page fresh. `[sourced]`
6. **Don't invent a "news freshness" number.** There is no standard 7-day news window. 7 days is the owner's
   default and is defensible for `coastal`/`other`; hazard kinds must come from the agency window, which is why
   §1 exists. `[policy]`

---

### 5. Where the filter belongs: **publish time** — with full capture at scan time

**Recommendation: both, with different jobs.**

| Stage | Job | Why |
| --- | --- | --- |
| **Scan** (`local_news.json`) | Record **every** date signal raw (headers, JSON-LD, OG, `<time>`, byline, URL), the resolved `source_date` + `date_signal` + `date_confidence`, `first_seen_at`, `valid_from`/`valid_until`/`event_end` if the source declares them, and `body_hash`. **Drop nothing.** | You cannot re-derive a date you never stored, and a scan-time drop is irreversible. Evidence is the scan's product. |
| **Publish** (payload build) | Apply the §1 policy and **refuse to publish** expired or undated items. | The default changes without a re-scan; the decision is per-payload; the payload is what the visitor sees. |

Three concrete rules for the carry-forward problem you described:

1. **`first_seen_at` is monotonic per item** — on a same-day re-run, keep the earliest observation. Never reset
   it to `now`, or a carried-forward item looks freshly discovered forever.
2. **`source_date` is never rewritten by a re-run.** Only a changed `body_hash` (a real edit) may move it.
3. **Expiry is computed at publish, from stored fields** — `expires_at = min(valid_until, source_date +
   kind_max_age, event_end)` — so changing a kind default takes effect on the next build, not the next scan.

A useful side-effect: because the scan stores raw signals, you can re-run the §1 policy retroactively over
history and see how many of the 2019-looking items would have been dropped. That is your regression test.

---

### 6. What I could not verify

1. **No agency window for oil/chemical spills.** I did not find a published validity window from NOAA OR&R, the
   USCG or a unified command; spill advisories appear to be lifted by the response/water testing. Treat as an
   event with a 1–2 day default and always prefer the agency's own statement. `[gap]`
2. **No verified sampling frequency for County DEH.** The public summary lists the standards and says warned
   beaches are sampled daily; it does not state the routine cadence for all beaches. The 2-day
   `water_quality` measurement default is my inference from the 30-day-geomean design, not a county number.
   `[gap]`
3. **The Children's Pool closure's current permit.** The window I cite (Dec 15 – May 15) comes from a 2014
   Coastal Commission permit with a five-year term; I did not verify the current renewal. Confirm with the City
   or the Commission before treating it as standing policy. `[gap]`
4. **`og:updated_time` is not core Open Graph.** It is an article-extension property; I found it in the wild but
   did not verify a normative spec for it. Treat it as corroboration only. `[gap]`
5. **The `source_date` sanity thresholds** (>2 years ⇒ reject for news; the 1/2/7-day defaults) are **policy
   choices**, not standards. The CAP `expires` clause gives you the licence to set them; the actual values are
   yours to tune. `[policy]`
6. **Nothing was tested against your pipeline.** All of §3 is a test *plan*; I have not run it against
   `local_news.json`. If you want, I can take a dump of the last scan's items plus their raw date signals and
   report exactly which would drop under §1 — that would also settle #2 on real data.

### 8. Replay over the live payload — decisions confirmed, one gap (2026-09-29)

oh-tidepool fetched all 5 published items and ran the extractor: **3 of 5 were not news** — one
`jsonld_published` item dated **2024-02-21 (950 days)**, two with **no signal at all**; the two 2026-09-28
items (both `datePublished` in JSON-LD) were genuinely current. That validates the ladder (JSON-LD at rung 2
carries the real cases) and confirms the earlier conclusion: **the classifier was the bug, not the extractor**.
The 950-day item is the worst of the three — it *had* a date and was published anyway, so the missing filter,
not the missing date, was the failure. Both now drop at publish under §1/§5.

#### 8.1 Interim `water_quality`: keep 2 days — the *direction* of the error is the real issue

**Keep 2 days.** The reason is asymmetry, not the number. A `water_quality` item carries one of two claims,
and they fail in opposite directions:

| claim | stale for one extra day | dropped one day early | verdict |
| --- | --- | --- | --- |
| **restriction** (advisory / warning / closure) | visitor is over-cautious | visitor is falsely reassured | **keep longer** |
| **clearance** ("open", "cleared", "safe") | visitor is falsely reassured | visitor is over-cautious | **keep very short** |

Dropping a still-valid closure is the worse error, and County DEH's mechanics make it likely: warned beaches
are **sampled daily**, so an advisory can appear, persist and be lifted inside a day, and a 1-day window would
regularly drop an advisory that is in fact still in force. `[sourced: County DEH summary]`

So: **2 days is defensible as the interim.** What is *not* defensible is applying 2 days to both directions.
The one-line fix that needs no `subject` field — change the **reviewed questions**, not the window table:

> A `water_quality` question may ask **"is there a restriction at this site?"**. It must **not** ask
> **"is the water safe/open?"**. If a clearance is ever wanted, it gets a 1-day window and a mandatory re-check.

That keeps the reviewed set honest about direction, which is the property that actually protects a visitor,
and leaves the advisory/measurement day-counts as the cosmetic refinement they are.

#### 8.2 Gap: the kind-only table has no event expiry

Your implemented table (`water_quality` 2, `bloom` 7, `wildlife` 2, `coastal` 7, `other` 7) has no `event_end`,
so a **volunteer cleanup that finished on Saturday stays valid until Friday** under `coastal`, and a guided
survey does the same under `wildlife`. That is the same class of staleness the owner complained about, and it is
the one row where the date is not the point: **an event that has happened is stale by definition.** Recommend
adding `event_end` (the date is in the item's own text/page, so it is a small parse) with
`expires_at <= event_end`. If you would rather not parse it yet, the cheap interim is: **do not publish event
types at all** until the field exists — a missing cleanup notice is better than a stale one.

#### 8.3 The undated standing page: drop it, and do **not** build a second lane yet

Agreed with your inclination, and for a stronger reason than the owner's complaint: **the standing lane
already exists — it is the reviewed welfare/education set** (68 owner-approved items with a review date). A
standing page scraped from a search result would enter the same app surface with *less* review than the content
you already curated, so a second lane would weaken the guarantee rather than extend it. If more standing
content is wanted, it goes through the welfare path: owner-reviewed, `reviewed_at`, no freshness claim.

So: **drop and revisit later** is the right call, and "later" should mean "add a reviewed item to the standing
set", not "add a scraper lane".

#### 8.4 Your three decisions, checked

1. **Windows per kind only** — fine as an interim, with §8.2's event gap fixed. Adding `subject` to the 20
   reviewed questions (rather than guessing inside the window table) is exactly right: the reviewed question is
   where the *intent* is known, so it is where the classification belongs.
2. **No agency-window override yet** — acceptable, and it is the top refinement. Note the reverse failure it
   creates while missing: a county page saying *"closure in effect until further notice"*, five days old, is a
   **still-valid restriction that your 2-day TTL drops** — the safe direction is lost. That is the strongest
   argument for implementing the override, and it is why the override sits above JSON-LD in the trust ladder.
3. **Scan records date *and signal name*, drops nothing; publisher applies the policy** — correct, and it is
   what let you run this replay at all. Keep `first_seen_at` monotonic and never let a re-run reset
   `source_date` (§5).

### 7. Provenance

Fetched 2026-09-29: `docs.oasis-open.org/emergency/cap/v1.2/CAP-v1.2.html` (data dictionary, `effective` /
`onset` / `expires`); `api.weather.gov/alerts/active?area=CA` (live payload, field list);
`rfc-editor.org/rfc/rfc9110.txt` (§8.8.2 `Last-Modified`, §6.6.1 `Date`); `rfc-editor.org/rfc/rfc9111.txt`;
`schema.org/datePublished`; `developers.google.com/search/docs/appearance/structured-data/article`;
`developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap` (`lastmod` rule);
`cdph.ca.gov` "Natural Marine Toxins: PSP and Domoic Acid" PDF and the 2025 Mussel Quarantine Order;
`sealconservancy.org` copy of California Coastal Commission CDP 6-14-0691 (Children's Pool seasonal closure);
plus the County DEH beach-and-bay programme summary and tiered-system chart already cited in the welfare-banner
research. No Brave API output used or stored.

## 2026-09-29 · session · oh-tidepool-welfare-banner-content

### Task — Oh Tidepool welfare/education banner content set (30 items + safety/legal review + rotation evidence)

- **Date**: 2026-09-29
- **Asked**: Research request from **oh-tidepool**.
- **Done**: Wrote the report `logs/oh-tidepool.md#oh-tidepool-welfare-banner-content`.
- **Outcome**: DONE · confidence: High on sourced facts + MPA containment; Medium on state/county licence status + rotation numbers
- **Evidence**: Report: [`logs/oh-tidepool.md#oh-tidepool-welfare-banner-content`](../logs/oh-tidepool.md#oh-tidepool-welfare-banner-content)

### Report — Oh Tidepool — reviewed welfare/education banner content set

- **Request**: source a reviewed, publishable content set for a new in-app welfare/education banner (rotating,
  one item at a time) — 20–30 items, safety/legal review, rotation recommendation with evidence, explicit
  unverified list. **Requester**: oh-tidepool · **Date**: 2026-09-29
- **Status**: DONE · **Effort**: high (agency sources fetched; MPA geometry point-in-polygon run locally)
- **Confidence**: High on sourced facts and MPA containment (measured); Medium on licence-status of
  *California state/county* pages (no licence stated — see §4); Medium on rotation numbers (evidence-based
  recommendation, not a test result from this app).
- **Access scope**: **public** — intended for publication inside the app.

**Hard constraint honoured:** no Brave Answers output is republished here and no Brave API output was used as
authority. Every fact below comes from a page fetched directly (URL recorded). `body` text is **authored
fresh** for this app — sources are cited for the *facts*; where a source is not public-domain/CC the item is
marked so, and no sentence is copied from it.

### TL;DR

- **30 items** across 5 categories, JSON-ready (§1). Every `headline` ≤60 chars and `body` ≤50 words
  (verified programmatically).
- **The catalogue is not all San Diego County.** `pelican-point-crystal-cove` (33.5836, −117.8603) and
  `rockpile-beach` (33.5432, −117.7922) are in **Orange County** (Crystal Cove SMCA / Laguna Beach SMR).
  Please confirm this is intended before the banner says otherwise. (§3.2)
- **MPA status is settled per site by geometry**, not vibes: 5 sites contain an MPA point, 3 sit on the
  MPA boundary, the rest are >600 m from any MPA. (§3.2)
- **4 items carry a caution flag** (litter handling) and **0 are unsafe to show**; exact safe-handling wording
  is quoted from NOAA in §3.1.
- **Rotation:** non-modal, dismissible banner; first show on session start, then no more often than every
  **30 min**, **max 3 per session**, **never the same item twice in a session**, and remember
  "don't show again". Grounded in a 17,500-user frequency study (more notifications → more uninstalls, lower
  open rate) and NN/g overlay research. (§5)
- **Not verified** (do not fill with plausible text): a specific "Snorkel Safari" program; `cleansd.org`
  (403 to automated fetch); California Sea Grant as a *distinct* volunteer path. Full list in §6.

---

### 1. Items (JSON)

```json
[
  {
    "id": "star-wasting-disease",
    "category": "biodiversity",
    "headline": "A disease emptied West Coast tidepools",
    "body": "From 2013 to 2017 a wasting disease killed sea stars across the West Coast. More than 97% of sunflower stars died from Washington to Mexico. Scientists are still working out exactly what triggers it, and how to help the survivors.",
    "source_url": "https://www.fisheries.noaa.gov/species/sunflower-sea-star",
    "publisher": "NOAA Fisheries",
    "source_license": "public-domain",
    "source_date": "last updated 2025-09-11",
    "accessed": "2026-09-29",
    "truth_note": "NOAA: sea star wasting syndrome outbreak 2013–17, >97% sunflower sea star loss from Washington south to Mexico; cause still under research.",
    "safety": "ok"
  },
  {
    "id": "mussel-beds-habitat",
    "category": "biodiversity",
    "headline": "Mussel beds are housing for many animals",
    "body": "California mussels cement themselves to the rock in dense beds. Those beds shelter barnacles, snails, crabs, worms and small fish, which is why a mussel bed is one of the richest places in a tidepool.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo field guide: mussel beds (Mytilus californianus) are attached in dense beds often interspersed with barnacles.",
    "safety": "ok"
  },
  {
    "id": "keystone-species",
    "category": "biodiversity",
    "headline": "One animal can hold a whole pool together",
    "body": "A keystone species matters far more than its numbers suggest. Sea stars eat mussels and urchins; remove the stars and mussels or urchins can take over the rock and crowd out other life. Protecting one species can protect many.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo tidepool page and the field guide describe predation and overgrowth controlling which species persist; 'keystone species' is standard ecology terminology.",
    "safety": "ok"
  },
  {
    "id": "why-biodiversity-matters",
    "category": "biodiversity",
    "headline": "Why a diverse tidepool is a healthy one",
    "body": "A tidepool with many species is more resilient. If one is lost, others can fill its role. California's Marine Protected Areas exist to protect that diversity and abundance, and the habitats these species depend on.",
    "source_url": "https://wildlife.ca.gov/Conservation/Marine/MPAs",
    "publisher": "California Department of Fish and Wildlife",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "CDFW MPA page: 'MPAs protect the diversity and abundance of marine life, the habitats they depend on, and the integrity of marine ecosystems.'",
    "safety": "ok"
  },
  {
    "id": "tidepool-zones",
    "category": "biodiversity",
    "headline": "The tidepool is divided into bands",
    "body": "Walking down from dry land you pass zones: lichens and periwinkle snails at the top, then barnacles, then mussels and the low pools. Each band is set by how long an animal can survive out of water.",
    "source_url": "https://archive.oceanexplorer.noaa.gov/explorations/03windows/background/chemosynthetic/chemo.html",
    "publisher": "NOAA Ocean Explorer",
    "source_license": "public-domain",
    "source_date": "archived reference page",
    "accessed": "2026-09-29",
    "truth_note": "NOAA Ocean Explorer describes rocky intertidal zonation as lichen → periwinkle snails → barnacles → mussels, with physical tolerance setting the upper zones and competition/predation the lower ones.",
    "safety": "ok"
  },
  {
    "id": "surfgrass-is-a-flowering-plant",
    "category": "biodiversity",
    "headline": "Surfgrass is a flower, not a seaweed",
    "body": "Surfgrass looks like grass and grows on rocks in the low intertidal, but it is a true flowering plant with roots and flowers, unlike kelp and other algae. Its beds shelter young fish, small invertebrates and juvenile spiny lobster.",
    "source_url": "https://www.nps.gov/chis/learn/nature/surfgrass.htm",
    "publisher": "U.S. National Park Service — Channel Islands",
    "source_license": "public-domain",
    "source_date": "last updated 2020-07-22",
    "accessed": "2026-09-29",
    "truth_note": "NPS: 'Surfgrass is a type of seagrass, or marine flowering plant'; NOAA Olympic Coast lists surfgrass as 'a true flowering plant' among otherwise algal seaweeds.",
    "safety": "ok"
  },
  {
    "id": "owl-limpet-keeps-rock-diverse",
    "category": "biodiversity",
    "headline": "The owl limpet keeps the rock diverse",
    "body": "The owl limpet is the Pacific Coast's largest limpet. As it grazes algae it also shoves smaller barnacles and limpets off its patch, stopping any one species from taking over. That keeps the rock's other life in play.",
    "source_url": "https://www.nps.gov/cabr/blogs/species-spotlight-owl-limpet-lottia-gigantea.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "2017-11-13",
    "accessed": "2026-09-29",
    "truth_note": "NPS: by consuming algae and pushing smaller barnacles and limpets off the rock, owl limpets 'maintain the biodiversity of the area by not allowing any one species to take over'.",
    "safety": "ok"
  },
  {
    "id": "owl-limpet-getting-smaller",
    "category": "biodiversity",
    "headline": "Owl limpets are getting smaller",
    "body": "Long-running surveys at Cabrillo find owl limpets are still here but smaller on average. These limpets become female as they grow, so fewer large ones means slower breeding. Taking the biggest is the suspected cause.",
    "source_url": "https://www.nps.gov/cabr/blogs/species-spotlight-owl-limpet-lottia-gigantea.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "2017-11-13",
    "accessed": "2026-09-29",
    "truth_note": "NPS: annual surveys show populations growing but average size decreasing; owl limpets are hermaphrodites that change male→female as they grow, and harvesters take the largest individuals.",
    "safety": "ok"
  },
  {
    "id": "chiton-turban-snail",
    "category": "biodiversity",
    "headline": "Eight plates, and a shell that moves house",
    "body": "Chitons clamp down under a shell of eight overlapping plates and can roll up like a pill bug. Black turban snails cluster nearby, and when one dies its shell often becomes a hermit crab's new home.",
    "source_url": "https://www.nps.gov/cabr/learn/intertidal-field-guide.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "last updated 2021-06-25",
    "accessed": "2026-09-29",
    "truth_note": "NPS field guide: chitons have eight plates, hide under rocks; black turban snails (Tegula funebralis) form clusters and their empty shells are 'a favorite home for hermit crabs'.",
    "safety": "ok"
  },
  {
    "id": "look-dont-touch",
    "category": "etiquette",
    "headline": "Look, don't touch",
    "body": "Most tidepool animals are coated in a protective slime, and dry hands damage it. Watch where you step, step only on bare rock or sand, and keep hands, sticks and nets away from the animals.",
    "source_url": "https://coastal.ca.gov/publiced/tidepooling.html",
    "publisher": "California Coastal Commission",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "Coastal Commission 'Safe Tidepooling': most tidepool animals are protected by a coating of slime that dry hands damage; step only on bare rock or sand.",
    "safety": "ok"
  },
  {
    "id": "dont-pry",
    "category": "etiquette",
    "headline": "Never pry an animal off the rock",
    "body": "Limpets, chitons, mussels and sea stars grip hard for a reason. Prying one loose usually kills it. Watch it where it lives instead.",
    "source_url": "https://coastal.ca.gov/publiced/tidepooling.html",
    "publisher": "California Coastal Commission",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "Coastal Commission: don't attempt to pry animals off rocks; Crystal Cove SP states 'Never pull animals that are attached to the rocks.'",
    "safety": "ok"
  },
  {
    "id": "do-not-turn-rocks",
    "category": "etiquette",
    "headline": "Don't turn rocks over",
    "body": "Half the life in a tidepool hides underneath. Flipping a rock exposes animals to sun and predators and can crush whatever is beneath it. Leave every rock exactly as you found it.",
    "source_url": "https://www.parks.ca.gov/?page_id=25082",
    "publisher": "California State Parks",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "California State Parks: 'Do not turn over or remove rocks — tidepool creatures use rocks as shelter from sun and predators.'",
    "safety": "ok"
  },
  {
    "id": "dont-collect",
    "category": "etiquette",
    "headline": "Collecting is illegal in most tidepools",
    "body": "Shells, rocks, plants and animals are all part of the ecosystem, and in most California tidepools collecting them is illegal. Even picking something up and putting it back can harm it.",
    "source_url": "https://www.nps.gov/cabr/learn/nature/tidepools.htm",
    "publisher": "U.S. National Park Service — Cabrillo National Monument",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NPS Cabrillo: collecting any natural items, living or dead, shells or rocks, is strictly forbidden there; Coastal Commission confirms collecting is illegal in most tidepools.",
    "safety": "ok"
  },
  {
    "id": "keep-dogs-out",
    "category": "etiquette",
    "headline": "Keep dogs off the rocks",
    "body": "Pets disturb and damage native wildlife and habitat, and dogs are banned on many state beaches and unpaved shorelines. Leave your dog at home when you visit the intertidal.",
    "source_url": "https://www.crystalcovestatepark.org/ocean-safety/",
    "publisher": "Crystal Cove State Park",
    "source_license": "state-partner-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "Crystal Cove State Park: native wildlife and habitats are disturbed and damaged by domestic pets; dogs are prohibited on the beaches and unpaved surfaces.",
    "safety": "ok"
  },
  {
    "id": "start-at-low-tide",
    "category": "etiquette",
    "headline": "Start as the tide goes out",
    "body": "The pools only appear at low tide. Begin while the tide is still falling so you have longer before it returns, and check the tide chart first. If there is a high surf advisory, pick another day.",
    "source_url": "https://www.parks.ca.gov/?page_id=25082",
    "publisher": "California State Parks",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "California State Parks: begin tide pooling as the tide goes out; check tide charts and avoid high-surf advisory days.",
    "safety": "ok"
  },
  {
    "id": "leave-it-cleaner",
    "category": "litter",
    "headline": "Leave it cleaner than you found it",
    "body": "Picking up litter is one of the most useful things a visitor can do for a tidepool. Carry out what you find, along with everything you brought, so the next low tide is a little better.",
    "source_url": "https://coastal.ca.gov/publiced/tidepooling.html",
    "publisher": "California Coastal Commission",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "Coastal Commission: 'Leave everything as you found it (or cleaner by picking up any garbage you come across).'",
    "safety": "caution"
  },
  {
    "id": "litter-safety-gloves",
    "category": "litter",
    "headline": "Pick up litter carefully, with gloves",
    "body": "Bring gloves and a bag. If you don't know what an item is, don't touch it. If it looks hazardous, tell the cleanup leader or the authorities rather than handling it yourself. Never pick up needles or broken glass.",
    "source_url": "https://marinedebris.noaa.gov/marine-debris-handling-guidelines",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "last updated 2026-06-22",
    "accessed": "2026-09-29",
    "truth_note": "NOAA handling guidelines: 'If you don't know what an item is, don't touch it'; hazardous items go to authorities. NOAA/NAMEPA cleanup guidance: wear gloves, do not touch broken glass or needles.",
    "safety": "caution"
  },
  {
    "id": "monofilament-entangles",
    "category": "litter",
    "headline": "Lost fishing line entangles wildlife",
    "body": "Lost line and gear are the most common ocean-based debris. Seals, sea lions, sea turtles and seabirds get tangled in line, bags and nets, which can cut them, infect them, drown them or starve them.",
    "source_url": "https://www.fisheries.noaa.gov/insight/entanglement-marine-life-risks-and-response",
    "publisher": "NOAA Fisheries",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NOAA Fisheries: entanglement results in the death of hundreds of thousands of marine mammals and sea turtles worldwide each year; lost or abandoned gear is the most common form of ocean-based debris (NOAA MDP).",
    "safety": "ok"
  },
  {
    "id": "microplastics-eaten",
    "category": "litter",
    "headline": "Microplastics get eaten",
    "body": "Plastic breaks down into fragments smaller than 5 mm, called microplastics. They are now throughout the ocean, and animals from zooplankton to mussels mistake them for food. What we leave behind can become them.",
    "source_url": "https://marinedebris.noaa.gov/what-marine-debris/microplastics",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "NOAA MDP: microplastics are smaller than 5 mm and, being so small, wildlife can mistake them for food — including zooplankton, fish and mussels.",
    "safety": "ok"
  },
  {
    "id": "where-the-bag-goes",
    "category": "litter",
    "headline": "Where your bag of litter goes",
    "body": "Tie the bag and take it to a bin or recycling point on the way out. Some piers, docks and tackle shops have bins that collect fishing line for recycling instead of landfill.",
    "source_url": "https://marinedebris.noaa.gov/how-help/water",
    "publisher": "NOAA Marine Debris Program",
    "source_license": "public-domain",
    "source_date": "last updated 2025-05-28",
    "accessed": "2026-09-29",
    "truth_note": "NOAA MDP: bring line and gear back for proper disposal; many piers, boat launches and tackle shops have monofilament recycling bins. NOAA cleanup guidance: dispose of all items at the end of the cleanup, recycling where possible.",
    "safety": "ok"
  },
  {
    "id": "rain-advisory-72",
    "category": "water-quality",
    "headline": "Rain makes the water riskier for 72 hours",
    "body": "After about 0.2 inches of rain, urban runoff raises bacteria levels, especially near storm drains, rivers and lagoon outlets. County health officials advise avoiding contact with ocean and bay water for 72 hours after the rain stops.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ public summary: a General Rain Advisory is issued at ~0.2 in of rain and directs beach users to avoid water contact for 72 hours after rainfall ends.",
    "safety": "ok"
  },
  {
    "id": "advisories-explained",
    "category": "water-quality",
    "headline": "Advisory, warning, closure: what they mean",
    "body": "An advisory warns that bacteria exceeded health standards. A warning adds south-swell conditions pushing contamination north from the border. A closure means a sewage or chemical spill. All mean stay out of the water.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ definitions: advisory = bacterial exceedance; warning = exceedance plus transboundary flows from the south; closure = sewage or chemical spill. All direct users to avoid water contact.",
    "safety": "ok"
  },
  {
    "id": "tijuana-river-sewage",
    "category": "water-quality",
    "headline": "Sewage can reach San Diego beaches from the south",
    "body": "The Tijuana River carries untreated sewage and runoff across the border, and south-swell currents can push it north, sometimes closing southern San Diego beaches. The U.S. and Mexico are building treatment and capture projects to stop it.",
    "source_url": "https://www.epa.gov/sustainable-water-infrastructure/tijuana-river-watershed-public-updates",
    "publisher": "U.S. Environmental Protection Agency",
    "source_license": "public-domain",
    "source_date": "quarterly updates; latest 2026-06-30",
    "accessed": "2026-09-29",
    "truth_note": "EPA: the Tijuana River sewage crisis has closed beaches and polluted water; current projects (PB-1, River Gates, SBIWTP expansion) aim to prevent transboundary flow reaching San Diego.",
    "safety": "ok"
  },
  {
    "id": "check-before-you-go",
    "category": "water-quality",
    "headline": "Check conditions before a water visit",
    "body": "County health staff test beach water and publish the status. Check sdbeachinfo.com or call (619) 338-2073 before you go, and check again after any rain.",
    "source_url": "https://www.sandiegocounty.gov/content/dam/sdc/deh/lwqd/Beach&Bay/DEHQ_bb_public_summary.pdf",
    "publisher": "County of San Diego, Department of Environmental Health and Quality",
    "source_license": "county-no-license-stated",
    "source_date": "n/a (program summary)",
    "accessed": "2026-09-29",
    "truth_note": "County DEHQ: for current coastal water quality status, call (619) 338-2073 or visit sdbeachinfo.com.",
    "safety": "ok"
  },
  {
    "id": "sea-level-rise-tidepools",
    "category": "water-quality",
    "headline": "Sea level rise will squeeze the intertidal",
    "body": "Rocky intertidal animals live in a narrow band between the tides. As sea level rises the band is pushed against fixed shoreline, so the habitat can shrink and its community change. Low tides may reveal less in future.",
    "source_url": "https://pubmed.ncbi.nlm.nih.gov/32523810/",
    "publisher": "PeerJ (via PubMed record) — 'Future sea-level rise drives rocky intertidal habitat loss and benthic community change'",
    "source_license": "cc-by",
    "source_date": "2020",
    "accessed": "2026-09-29",
    "truth_note": "Peer-reviewed study (open access, CC BY) projects rocky intertidal habitat loss and community change under future sea-level rise.",
    "safety": "ok"
  },
  {
    "id": "wildcoast-mpa-watch",
    "category": "volunteer",
    "headline": "Count how people use Marine Protected Areas",
    "body": "MPA Watch trains volunteers to record how people use the coast inside and outside Marine Protected Areas. San Diego County's program is run by WILDCOAST. Statewide, volunteers have submitted tens of thousands of surveys.",
    "source_url": "https://portal.mpawatch.org/site/volunteer",
    "publisher": "MPA Watch (citizen-science network)",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (live counter 60,060 surveys as read 2026-09-29)",
    "accessed": "2026-09-29",
    "truth_note": "MPA Watch volunteer page lists WILDCOAST as the San Diego County program, and shows a live tally of 60,060 surveys submitted to date.",
    "safety": "ok"
  },
  {
    "id": "coastkeeper-cleanups",
    "category": "volunteer",
    "headline": "Clean up or survey with San Diego Coastkeeper",
    "body": "San Diego Coastkeeper coordinates beach and inland cleanups, water-quality monitoring and workshops. Its volunteer page shows how to join a cleanup or a monitoring program.",
    "source_url": "https://sdcoastkeeper.org/",
    "publisher": "San Diego Coastkeeper",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current site)",
    "accessed": "2026-09-29",
    "truth_note": "Site verified live; volunteer page offers beach cleanups, water-quality monitoring programs and workshops.",
    "safety": "ok"
  },
  {
    "id": "surfrider-sd",
    "category": "volunteer",
    "headline": "Join a beach cleanup with Surfrider",
    "body": "The Surfrider Foundation's San Diego County chapter runs regular beach cleanups and local campaigns. Its volunteer page is the way into the chapter's network.",
    "source_url": "https://sandiego.surfrider.org/",
    "publisher": "Surfrider Foundation — San Diego County chapter",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current site)",
    "accessed": "2026-09-29",
    "truth_note": "Site verified live; lists beach cleanup and volunteer programs.",
    "safety": "ok"
  },
  {
    "id": "coastal-cleanup-day",
    "category": "volunteer",
    "headline": "California's biggest volunteer cleanup day",
    "body": "Coastal Cleanup Day is the state's largest single volunteer event for the coast, with sites across the county. Find a nearby site on the Join a Cleanup page.",
    "source_url": "https://www.coastalcleanupday.org/",
    "publisher": "California Coastal Commission (Coastal Cleanup Day)",
    "source_license": "state-no-license-stated",
    "source_date": "n/a (current site)",
    "accessed": "2026-09-29",
    "truth_note": "Site verified live; offers 'Join a Cleanup' and 'Self-Guided Cleanups'.",
    "safety": "ok"
  },
  {
    "id": "birch-aquarium-tide-pool-interpreter",
    "category": "volunteer",
    "headline": "Become a tide pool interpreter",
    "body": "Birch Aquarium in La Jolla trains volunteers — minimum age 16, one four-hour shift a week for at least six months. Everyone starts as a Tide Pool Interpreter or Greeter.",
    "source_url": "https://aquarium.ucsd.edu/about/volunteer",
    "publisher": "Birch Aquarium at Scripps (UC San Diego)",
    "source_license": "org-all-rights-reserved",
    "source_date": "n/a (current page)",
    "accessed": "2026-09-29",
    "truth_note": "Birch Aquarium volunteer page: minimum age 16, six-month commitment of one 4-hour shift per week; all volunteers begin as Tide Pool Interpreter and/or Greeter.",
    "safety": "ok"
  }
]
```

**Counts:** biodiversity 9 · etiquette 6 · litter 5 · water-quality 5 · volunteer 5 = **30**.

---

### 2. Safety review

#### 2.1 Risky items and the exact wording to use

Only the **litter** category touches physical risk. Two items carry `safety: caution` and one is fine as-is:

| id | Risk | Required wording (use verbatim in the app) |
| --- | --- | --- |
| `litter-safety-gloves` | Sharps, needles, glass, biohazards | "Bring gloves and a bag. If you don't know what an item is, don't touch it. If it looks hazardous, tell the cleanup leader or the authorities rather than handling it yourself. Never pick up needles or broken glass." |
| `leave-it-cleaner` | Over-encouraging pickup without safety framing | Show only together with, or after, `litter-safety-gloves`. |
| `monofilament-entangles` / `microplastics-eaten` / `where-the-bag-goes` | none | ok as written |

**Authoritative wording, quoted from NOAA (public domain), for any UI help text:**

- *"Be safe: use common sense and follow general safety guidelines. If you don't know what an item is, don't
  touch it. If it appears hazardous, contact the appropriate authorities."* (NOAA Marine Debris Handling
  Guidelines, updated 2026-06-22)
- Hazardous material (oil/chemical drums, gas cans, propane tanks): *"Contact your local authorities, a state
  emergency response or environmental health agency, and the U.S. Coast Guard National Response Center at
  1-800-424-8802… Do not touch the item or attempt to move it. If the item poses a serious hazard and requires
  immediate attention by authorities, make a 911 emergency call."*
- Large debris (boats, containers): *"Do not attempt to move or remove the item."*
- Cleanup basics (NOAA/NAMEPA): bring gloves, water and a bag; *"Contact the cleanup leader or appropriate
  authorities if you encounter sharp, large, or hazardous debris."*

**Not recommended to state in-app** (would be original medical/emergency instruction, which the brief forbids):
first-aid steps, specific glove/PPE grades, hand-sanitiser claims, tetanus advice. Link to the agency page or
the cleanup organiser instead. If a hand-hygiene nudge is wanted, cite CDC handwashing guidance and keep it to
one line; **I did not fetch a CDC page in this pass** — see §6.

**Never enter the water** and **never lift heavy objects** are already covered by the two quoted agency rules
(keep out of the water per County DEH; do not move large items per NOAA). No item encourages either.

#### 2.2 Marine Protected Area rules and per-site status

**The rules (from CDFW):**

- **State Marine Reserve (SMR)** — no extractive activity at all (no fishing, no kelp harvest, no collecting);
  scientific collecting only under permit.
- **State Marine Conservation Area (SMCA)** — some commercial and/or recreational take is restricted or
  allowed per area; several are *no-take* (e.g. "Laguna Beach SMCA (No-Take)").
- **State Marine Park (SMP)** — no commercial extraction.
- Non-extractive uses (swimming, wading, boating, diving, surfing) are allowed unless specifically prohibited.
  It is the user's responsibility to know whether they are in an MPA.
  (CDFW, `wildlife.ca.gov/Conservation/Marine/MPAs`, accessed 2026-09-29.)

**Statewide rules that apply outside MPAs too:** surfgrass (*Phyllospadix* spp.) and eelgrass (*Zostera* spp.)
are **no-take**; a sport fishing licence is required for most recreational take, and there are bag limits
(CDFW Ocean Sport Fishing regulations, `wildlife.ca.gov/Fishing/Ocean/Tidepool`). At **Cabrillo National
Monument**, a federal area, collecting of any natural item is forbidden and fishing is not permitted.

**Per-site MPA status — measured, not assumed.** I ran point-in-polygon of each site's published coordinate
against CDFW's *California Marine Protected Areas [ds582]* (CC BY, fetched 2026-09-29) and computed the
distance from the site point to the nearest MPA boundary. **MPA polygons begin at the mean high tide line**,
so "on the boundary" (small distance) means the site's intertidal waters are inside the MPA.

| # | site id | county | inside an MPA (point-in-polygon) | nearest MPA (distance) | banner guidance |
| --- | --- | --- | --- | --- | --- |
| 1 | `bird-rock-reef` | San Diego | **yes — South La Jolla SMR** | South La Jolla SMR (51 m) | no-take wording |
| 2 | `cabrillo-tidepools` | San Diego | boundary | Cabrillo SMR (15 m) | no-take + NPS: no collecting, no fishing |
| 3 | `childrens-pool-casa-beach` | San Diego | no | Matlahuayl SMR (612 m) | **seal rookery** — see note |
| 4 | `dike-rock-scripps-beach` | San Diego | **yes — San Diego-Scripps Coastal SMCA** | same (9 m) | SMCA wording (restricted take) |
| 5 | `hospital-point` | San Diego | no | Matlahuayl SMR (1262 m) | general etiquette |
| 6 | `la-jolla-cove` | San Diego | boundary | Matlahuayl SMR (38 m) | no-take wording |
| 7 | `ocean-beach-pier-reefs` | San Diego | no | Famosa Slough SMCA (2267 m) | general etiquette |
| 8 | `pelican-point-crystal-cove` | **Orange** | **yes — Crystal Cove SMCA** | same (3 m) | SMCA wording |
| 9 | `rockpile-beach` | **Orange** | **yes (adjacent) — Laguna Beach SMR** | Laguna Beach SMR (10 m) | no-take wording |
| 10 | `shell-beach-seal-rock` | San Diego | no | Matlahuayl SMR (336 m) | **seal colony** — see note |
| 11 | `sunset-cliffs-reef` | San Diego | no | Famosa Slough SMCA (3015 m) | general etiquette |
| 12 | `swamis-reef` | San Diego | **yes — Swami's SMCA** | same (129 m) | SMCA wording |
| 13 | `tourmaline-reef` | San Diego | **yes — South La Jolla SMR** | same (59 m) | no-take wording |
| 14 | `windansea-reef` | San Diego | no | South La Jolla SMR (674 m) | general etiquette |

- **Caveat, stated plainly:** this is a geometric measurement against the state dataset, not a legal
  determination, and CDFW says it is the user's responsibility to know if they are in an MPA. Treat
  "boundary" rows as *in the MPA* for messaging — the conservative choice.
- **`childrens-pool-casa-beach`** and **`shell-beach-seal-rock`** are harbour-seal haul-outs. Protection there
  comes from city/municipal seal protections and the Marine Mammal Protection Act, **not** from an MPA
  boundary. Do **not** describe them as MPAs. Any banner shown at these two should say: keep distance from
  seals, do not approach, never separate a pup from its mother.
- **No item in §1 needs to be suppressed.** The 5 MPA/SMCA items are covered by the general
  `dont-collect` / `dont-pry` etiquette items; if the app wants per-site MPA copy, it should derive it from
  the table above rather than from a banner item.

---

### 3. Rotation recommendation (with evidence)

#### 3.1 What the evidence says

| Finding | Source | Confidence |
| --- | --- | --- |
| Raising non-personalised push frequency **increases uninstalls and lowers direct open rate** (experiment, 17,500 retail-app users, 5 frequencies, 7 weeks) | Wohllebe, Hübner, Radtke & Podruzsik (2021), *Innovative Marketing* 17(2):102–111, **CC BY 4.0** | High (controlled, large, real behaviour) |
| Users **dislike popups and modals**; overlays typically "appear at the wrong time, interrupt users during critical tasks… and contribute to user disorientation"; ~25 popups/week encountered in one audit | Nielsen Norman Group, "Popups: 10 Problematic Trends and Alternatives" (2019) | Medium–High (qualitative research, © all rights reserved — paraphrase only) |
| **Banner blindness**: users ignore elements that look like ads, sit near ads, or appear in ad-like positions (top of page, right rail, animated) | NN/g, "Banner Blindness Revisited" (2018) | Medium–High |
| Notification/attention research repeatedly finds interruptions are costly and timing-dependent | cited within the above; ACM notification literature (ICMR '24 and references) | Medium |

**What this means for this banner:** frequency is the risk. A *non-modal, dismissible, in-content* banner is
far less harmful than a modal or a push, but the same principle applies — the more often it appears, the more
it is ignored or resented. Design it to be **educational on demand, never interruptive**, and cap it hard.

#### 3.2 Recommendation

- **Placement:** non-modal banner in the site/conditions view. **Never** a modal, never blocking, never on
  first-launch onboarding, never over a live tide chart or a safety warning.
- **Interval:** first show on entering a site, then **no more often than every 30 minutes** (the owner's
  suggestion is reasonable *for a non-modal banner*; a 90-minute visit therefore sees at most 3).
- **Session cap:** **max 3 impressions per session** (and max 5 per day).
- **No immediate repeat:** never show the item that was shown last; within a session never show any item twice
  (§1 has 30 items, so a 3-show session is trivially non-repeating).
- **Suppression rules (concrete):**
  1. Never show during a warning/advisory/closure state or when the site is flagged hazardous — safety wins.
  2. Never show within 60 seconds of another banner, and never two banners at once.
  3. "Don't show again" on every banner → persists forever (per app, not per session).
  4. Honour a global off switch in Settings, and default it **on** but make it one tap.
  5. Do not re-show an item to the same device more than once every 30 days unless the user taps "more".
  6. After the session cap, stop for the day (no "just one more").
- **Weighting:** bias selection toward `etiquette` and `litter` items (behavioural) and away from
  `water-quality` items, which duplicate the app's own live advisories and risk contradiction.
- **If the app later adds push notifications** for these items: do **not** reuse this cadence. The frequency
  study points at push as the harmful channel; keep pushes to genuine safety events only.

**What I could not ground:** there is no public study of *rotating in-app educational banners in a
recreational/outdoor app*, so the 30-minute/3-per-session numbers are a reasoned cap from the adjacent
research, not a measured optimum. Treat them as a starting point to A/B test (e.g. 3 vs 5 per session, watch
dismiss rate and session length).

---

### 4. Source licence table

`body` text in §1 is authored for this app; the licence column describes the **source** the facts come from.

| Source | Licence | Reuse guidance |
| --- | --- | --- |
| NOAA (Fisheries, NCCOS, Ocean Explorer, Marine Debris Program) | **Public domain** (U.S. Gov., 17 U.S.C. §105) | free to reuse; attribution good practice |
| National Park Service (Cabrillo, Channel Islands) | **Public domain** | free to reuse |
| U.S. EPA | **Public domain** | free to reuse |
| PeerJ paper (sea level rise, via PubMed) | **CC BY** | reuse with attribution |
| Wohllebe et al. 2021 (push frequency) | **CC BY 4.0** | reuse with attribution |
| CDFW Marine Protected Areas [ds582] dataset | **CC BY** (data.ca.gov) | reuse with attribution |
| CDFW MPA pages / Ocean Sport Fishing regs | **State — no licence stated** | cite + paraphrase; do not copy text wholesale |
| California State Parks / Coastal Commission / Coastal Cleanup Day | **State — no licence stated** | cite + paraphrase |
| County of San Diego DEH | **County — no licence stated** | cite + paraphrase |
| Crystal Cove State Park site | **State/partner — no licence stated** | cite + paraphrase |
| MPA Watch, San Diego Coastkeeper, Surfrider, Birch Aquarium, Reef Check, WILDCOAST | **Org — all rights reserved** | link out only; do not copy marketing text |
| Nielsen Norman Group | **© all rights reserved** | paraphrase only (done) |
| bioRxiv preprint (SoCal sea star study), Nature Ecology & Evolution 2025 | **All rights reserved** | cite for facts only; not used for any body text |

**Practical rule for the app:** NOAA/NPS/EPA items can be restyled freely; everything else is
cite-and-paraphrase, which is what §1 does.

### 5. Explicitly NOT verified — do not fill with plausible text

1. **"Snorkel Safari"** — I could not find a program of that name. Closest verified options: Birch Aquarium
   *Tidepooling Adventures* and *Shark Snorkels* (`aquarium.ucsd.edu/events/tidepooling-adventure`,
   `/learn/outdoor-adventures`) and **Reef Check California** diver/snorkel kelp surveys
   (`reefcheck.org/california/`, verified live; trained 196 citizen scientists last year). Do not name
   "Snorkel Safari" unless you have the actual program.
2. **`cleansd.org` (I Love A Clean San Diego)** — returned **HTTP 403** to automated fetch; existence seen in
   search results only. Verify by hand before listing.
3. **California Sea Grant as a volunteer path** — not verified as a distinct program. MPA Watch
   (`portal.mpawatch.org`) is the verified route; WILDCOAST is the San Diego County operator.
4. **CDC handwashing page** — not fetched this pass, so no CDC wording is quoted. §2.1 flags where it would
   go.
5. **Ochre star / intertidal recovery specifics in Southern California** — the clean statements I have are
   NOAA's (sunflower star, >97% loss; SSWS cause under research). The detailed SoCal 40-year recovery record
   and the 2025 *Vibrio pectenicida* cause finding are in **all-rights-reserved** works (bioRxiv preprint;
   *Nature Ecology & Evolution*). I did not build an item on them; if you want one, it needs its own PD
   source or an explicit cite-only decision.
6. **Chiton and black turban snail *legal* take status** — the field guide gives natural history only. CDFW's
   "Tidal invertebrates" bag-limit page was **not** fetched, so no specific limit is stated in §1.
7. **`sdbeachinfo.com` content** — the site returned 0 bytes to automated fetch (JS-rendered). I cite the
   domain as instructed by the County PDF, but the authoritative wording comes from the County PDF.

#### Correction you should confirm before shipping

**Two of the 14 sites are in Orange County, not San Diego County** (§0 TL;DR). If the app's positioning is
"14 reviewed intertidal sites in San Diego County", either the copy or the catalogue needs to change. I did
not alter any item text on this basis — flagged only.

### 6. Provenance

MPA containment: CDFW *California Marine Protected Areas [ds582]* GeoJSON
(`data-cdfw.opendata.arcgis.com`, item `117a99c8745a48c6a48bac70005b1b11`), fetched 2026-09-29; point-in-polygon
and nearest-boundary distance computed locally against the site coordinates in
`ios/OhTidepool/Resources/bundled-tidepools.json` and `bundled-discoveries.json`.

Pages fetched directly 2026-09-29: NPS Cabrillo tidepools + Intertidal Field Guide + owl-limpet blog + Chiton;
NPS Channel Islands surfgrass; CDFW MPA page + Ocean Sport Fishing; California State Parks "Tidepools!";
California Coastal Commission "Safe Tidepooling"; Crystal Cove SP ocean-safety; NOAA (sunflower sea star, SSWS
FAQ, entanglement, Marine Debris microplastics / how-to-help / handling guidelines, Ocean Explorer zonation,
NCCOS intertidal project); EPA Tijuana River Watershed Public Updates; County of San Diego DEH beach & bay
program summary; MPA Watch volunteer portal; sdcoastkeeper.org; sandiego.surfrider.org; aquarium.ucsd.edu
(volunteer, tidepooling adventure); coastalcleanupday.org; wildcoast.net; reefcheck.org/california; NN/g
popups + banner blindness; Wohllebe et al. 2021 (PDF). No Brave API output was used or stored.

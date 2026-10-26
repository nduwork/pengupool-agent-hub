# PenguPool agent hub

The catalog of helper agents for PenguPool. Use it through PenguPool only.

Each plugin is a helper agent: a folder `agents/<category>/<name>/` in this repository
with its own persona (`AGENTS.md`) and skills (`skills/<name>/SKILL.md`),
pinned to a commit of this repository. A helper is active only while it is
added to a team or group, and its skills belong to that helper alone.

Do not install these plugins into an agent. The file uses the
[Claude Code](https://claude.com/claude-code) marketplace format, but
`/plugin install` would make a helper's skills always on in every session of
that agent.

This repository holds the catalog and every helper. Each folder kept the Git
history of the separate repository it came from (`git log --follow -- agents/<category>/<name>`).
A helper's memories and task logs are
not in Git: PenguPool keeps them per skill in its own database
(`~/.pengupool/v2/agents.db`), so adding or updating a helper never touches
them.

Moved here from `nduwork/pengupool-marketplace` (history of each helper stays there:
`git log --follow` in that repository). Keep every `AGENTS.md` and `SKILL.md`
harness- and model-agnostic and generalizable: `check_catalog.py` enforces it.

## Use it in PenguPool

1. Skill library → **Marketplace** → add this repository's URL. PenguPool
   clones it with your Git credentials (it is private) and lists the helpers.
2. **Add** a helper. PenguPool clones this repository at the helper's pinned
   commit and registers its `agents/<category>/<name>` folder in the Skill library. A
   helper already registered from a local checkout shows as added.
3. Put the helper to work by adding it to a team or group, from the map's
   Skill agent pool or from Teams. It runs there as its own agent session.

## Helpers by group

Each helper does one kind of work and leaves the rest to the others in its
group. The group is the entry's `category`, which PenguPool's Helper agents page
groups by; give every new helper one of these five. The catalog is the source
of truth: a helper's folder sits at `agents/<category>/<name>/`, and
`check_catalog.py` fails when the two disagree. To move a helper to another
group, change its `category` and move its folder in the same PR.

| Group | Helper | Does |
| --- | --- | --- |
| Team (`team`) | `team-hub-agent` | Anchors a team: passes work along the tree, routes by role, queues the owner's ideas and proposes them as epics |
| Code (`code`) | `dev-workflow-agent` | Plans a change in thin slices, builds test-first, debugs by root cause, simplifies, verifies |
| | `api-design-agent` | Drafts and reviews API contracts and boundaries, records decisions as ADRs |
| | `security-agent` | Hardens inputs, auth, secrets and shell scripts; ranks findings by severity |
| | `pr-review-agent` | Peer-reviews a PR read-only (optional adversarial review, subagents, delta re-review); optional author-side flowchart |
| Operations (`operations`) | `git-ci-agent` | Triages a failed GitHub Actions run and proposes a fix |
| | `git-runner-agent` | Sets up and keeps healthy the self-hosted runners |
| | `ops-readiness-agent` | Instruments, measures, runs launch checklists and incident response |
| Apps (`apps`) | `frontend-ui-agent` | Designs and builds PenguPool's desktop UI |
| | `ios-app-agent` | Signs and ships an iOS app to TestFlight and the App Store |
| Research and data (`research`) | `research-agent` | Answers engineering research questions with sourced findings |
| | `data-analysis-agent` | Explores data, writes SQL, validates quality, runs statistics; aggregates only |
| | `bioinfo-agent` | Nextflow pipelines, single-cell QC and scvi-tools modelling, question scoping |

Teams that work well together (add the helpers next to the repository
members that own the code):

- **Idea to plan:** `team-hub-agent`, with `research-agent` when an idea
  needs facts first.
- **Feature:** `dev-workflow-agent` + `pr-review-agent`, with
  `api-design-agent` for a new interface and `security-agent` for anything that
  handles untrusted input or secrets.
- **Release:** `ops-readiness-agent` + `git-ci-agent`, with `git-runner-agent`
  when the self-hosted runners are involved.
- **Analysis:** `data-analysis-agent` + `research-agent`, with `bioinfo-agent`
  for sequencing or single-cell work.

## Entry format (`.claude-plugin/marketplace.json`)

| Field | Meaning |
| --- | --- |
| `name` | Plugin and skill library name, unique here |
| `description` | What the skill agent does, one or two sentences |
| `category` | Its group: `team`, `code`, `operations`, `apps` or `research` |
| `keywords` | Its skills; PenguPool reads them as capabilities |
| `tags` | Not used: every helper runs in any agent harness |
| `source.source` | `git-subdir` |
| `source.url` | `https://github.com/nduwork/pengupool-agent-hub.git` |
| `source.path` | `agents/<category>/<name>`: the folder sits under its group |
| `source.ref` | Branch the pin was taken from |
| `source.sha` | Full commit SHA of this repository, pushed to GitHub |
| `strict` | `false`: the entry is the whole plugin definition |

`keywords` are the skill names under `skills/<name>/SKILL.md`; PenguPool uses
them for routing and the map's pool. PenguPool still reads
`harness:<agent>` and `requires:<a>,<b>` tags, but this catalog sets none: a
helper here must work in any agent. `strict` is `false` because the helper folders have `skills/` but no
`plugin.json`. A `github` source (`repo: owner/name`) is still accepted for a
helper kept in its own repository.

## What a helper folder must have

PenguPool checks this before it adds a helper, and its converter fixes a
folder that fails:

1. `AGENTS.md` at the folder root: the helper's persona and how to use its
   skills.
2. At least one `skills/<name>/SKILL.md`, each with:
    - `name` and `description` in its front matter, and `name` equal to the
      folder name;
    - only these front-matter keys: `name`, `description`, `license`,
      `compatibility`, `metadata`, `allowed-tools`, `triggers`;
    - a body of at most 8 KiB and at most 500 lines.
3. No secrets in `AGENTS.md` or anywhere under `skills/`. `check_catalog.py` uses the
   same secret pattern as PenguPool's checklist, so use placeholders such as `<token>`.
4. Descriptions say what the helper or skill does, its functions and features,
   not where its ideas came from. This holds for the catalog `description`,
   each `SKILL.md` `description` and `AGENTS.md`. When a license requires
   credit for copied material, add a short `## Credits` section at the very
   end of that `SKILL.md`, and nowhere else.
5. It works in any agent harness. `AGENTS.md` and `skills/` are the whole
   layout: no `.claude/`, `.codex/`, `.pi/` or other harness folder, and no
   skill links. `AGENTS.md` and each `SKILL.md` say "run the command", "read
   the file", "message your parent with `pengupool send`" and "ask a
   sub-agent if your agent can", and never name a harness-only tool, slash
   command, config file (`CLAUDE.md`, `~/.claude`) or model id. Its
   `AGENTS.md`, `README.md`, manifests, scripts and skills name no harness
   (claude, codex, gemini, copilot, opencode, pi, omp) either.
6. A feature only one harness has (a particular tool, making video or images)
   is a clearly optional add-on named for its harness: a folder
   `addons/<harness>/` or a skill whose name contains the harness, and the
   core works without it. A line that points at the add-on may name its
   harness. `logs/`, `CHANGELOG.md`, `docs/` and `tests/` are history and
   notes, not instructions, and are not checked. `check_catalog.py` rejects
   anything else, and lists the few tools a helper operates that are built on
   a harness (git-ci-agent's local model runner) in `ENGINE_FILES`.

Nothing else is required. PenguPool's session context names the helper's
folder and lists its skills, and the agent reads them from there.

## Propose a skill or a new pin

Changes reach `main` through pull requests: propose, then a maintainer reviews
and merges.

In PenguPool: Skill library → the skill → **Propose to marketplace**. It checks
that the skill's commit is pushed and its `SKILL.md` files pass the Skill
library's checks. It then pushes a branch `propose/<name>-<sha7>` here and
opens a PR titled `Add <name> at <sha7>` or `Pin <name> to <sha7>`. It needs
push access to this repository.

By hand, in two commits on one branch: first change `agents/<category>/<name>/` (or add
a new folder); then set that helper's `source.sha` to the first commit (and
add its entry if it is new). Run `claude plugin validate .` and open a PR.
Merge it with a merge commit, not a squash, so the pinned commit stays on
`main`.

Every PR runs the **Check catalog** workflow. It runs
`claude plugin validate .` and then `scripts/check_catalog.py`, which checks
that names are unique, each helper here sits at `agents/<category>/<name>`,
every `sha` exists on its repository, each helper has
an `AGENTS.md`, each `skills/<name>/SKILL.md` has a `description` and a
`name` matching its folder, and every `pengupool <command>` a helper's
instructions name is one `pengupool help` lists (`PENGUPOOL_COMMANDS`). Private repositories need the
`CATALOG_READ_TOKEN` secret: a token that can read them. Run the script
locally with `GH_TOKEN=$(gh auth token) python3 scripts/check_catalog.py`.

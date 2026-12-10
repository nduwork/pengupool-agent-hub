# Agent guide — adding a helper to this hub

Read this before you add or change a helper. [README.md](README.md) is the format
reference: field names, folder layout, front-matter keys, size limits and what
`scripts/check_catalog.py` enforces. This file is the judgement the checker cannot
make: what a good helper contains, what must never reach a tracked file, and how a
change gets merged.

If this file and the checker disagree, the checker wins and this file is wrong; fix
this file in the same pull request that reveals the gap.

## 1. Decide the helper before you write a skill

A helper is one job, done well, for one kind of request. Before writing:

- **Name.** `agents/<group>/<name>-agent`, kebab-case, unique case-insensitively,
  and it says what the thing does, not who inspired it.
- **Group.** `team`, `code`, `operations`, `apps` or `research`. Pick by the work,
  not by the technology. A helper that produces media goes in `apps`; a helper
  that answers questions with sources goes in `research`.
- **The contract.** One sentence: "given this, it returns that". If the sentence
  needs "and", it is two helpers or two skills.
- **What it is not.** Name the neighbouring helper it must not duplicate and say
  so in `AGENTS.md`. Two helpers that both render video is a defect, not a feature.

## 2. Split the skills by stage, not by topic

A skill is a step the agent runs, with a check that ends it. Good splits are stages:
route, draft, verify, finish, repair. Bad splits are topics: "intro", "advanced",
"tips", "best practices".

Rules that keep a multi-skill helper coherent:

- **One entry point.** Every request runs the routing skill first, and that skill
  names exactly one of the others. If the helper has more than one engine, method
  or mode, the router picks one and forbids the rest; the others must not "also
  apply a little".
- **No default engine.** If a method fits, say so; if none fits, stop and say what
  is missing. Never pick the nearest one because the request named it.
- **No generic drafter.** Do not add a "write it well" skill beside specific ones.
  That is how every helper collapses into the same voice.
- **Each skill ends with a verdict.** A check skill returns PASS, FAIL or LISTEN
  (or the local equivalent) and says what the next skill receives. A stage that
  cannot fail is not a stage.
- **Inputs come from the assignment or the session.** If a helper needs a model, a
  voice, a target level, a format, a limit or a path, it asks once and never
  defaults it. A value copied from one owner's repository is wrong for the next.

## 3. References: working rules, not research notes

A `references/` file is allowed and often right. The distinction is the most
common mistake in this repo:

- **Keep** the table, the checklist, the command, the threshold the skill applies,
  and the named case where the rule does not apply. That is working material.
- **Cut** the search diary: opened dates, confidence ratings, "the recording was
  not playable", paper titles kept as provenance, "studies were not re-opened",
  comparisons of engines that were rejected, and the story of how the skill was
  written.

A reference that states a rule stays even when research produced it. Research that
only proves the rule was researched does not belong in the repository.

Every `references/` file must be linked from the skill that uses it. A skill that
points at a deleted file is worse than no reference.

## 4. What must never be in a tracked file

The hub is public. The checker rejects secrets; it cannot see the rest.

- No owner machine facts: chip, memory size, GPU, host, disk, home path, username.
  Say "the assignment's machine", or nothing.
- No private repository, private host, private app, launch-agent label or internal
  service name.
- No secret, key or token, even as an example. Use `<token>`, `<key>`, `<owner/repo>`.
- No personal data, customer data, or a real person's voice, likeness or name in an
  example.
- No engine or vendor id as a hard default when the helper's job is not that
  engine. Name it only where the helper is explicitly about it, and say in the
  skill that a changed engine means a changed id.
- No dates, scores, benchmark percentages, social handles or sample sizes. Those
  are evidence for the pull request, not instructions for the agent.

## 5. Write for the agent that will read it

The reader is an agent with no memory of this repository.

- Lead with what to do, then the limit, then the reason only when it is not obvious.
  Cut anything that restates the heading.
- One rule per line, imperative, in domain words. No strategy framing, no "we
  believe", no marketing adjectives.
- Number the rules when a later skill refers back to them, and refer by number.
- State the unit once: bytes or megabytes, not both; a limit that is 50 MiB is not
  also 50 MB unless the assignment says so.
- Every command is runnable as written, with `<placeholder>` for what the
  assignment supplies. No "and so on" inside a command.
- Keep the body under the 8 KiB and 500-line caps by moving tables into
  `references/`, not by deleting the rules.

## 6. Verify before you open the pull request

Run, in this order:

1. `python3 scripts/check_catalog.py` — exit 0, the new helper listed as `ok`.
2. `git diff --name-only <base>...HEAD` — only the helper folder, both catalog files
   and the README row. Nothing else.
3. Read the rendered `SKILL.md` and `AGENTS.md` end to end. Every claim true. Every
   path real. No duplicated sentence.
4. Grep the added lines for the classes in section 4 and for engine, model, vendor,
   voice and host names.
5. Check cross-consistency: does any rule contradict another, the size procedure,
   the pin, or the router? Do the referenced files exist? Do the capabilities match
   the skill folders in the same order?

If a check fails, fix it before asking for review. A reviewer should not be the
first reader.

## 7. Pull request and merge

- One helper or one change per pull request. Cut the branch from `main`, never from
  another helper's branch.
- The description says what the helper does, the skills, the check result, and any
  limit the reviewer should know. No claim that was not verified.
- CI runs **Check catalog**. A red check blocks review, not just merge.
- Review is read-only. The author fixes; the reviewer confirms the fix on the new
  head, not on the old one.
- **Squash-merge** to match this repository's history. Do not force-push, do not
  rewrite someone else's branch, do not merge with an unresolved should-fix.
- Tag the merge commit `v<major>.<minor>.0` for a new helper or a behaviour change;
  never tag a commit that was superseded.
- The repository requires a code-owner review, and an account cannot approve its
  own pull request. Plan for a second account; do not bypass the rule.

## 8. Review loop

- Ask for a **delta** review while a change is in flight, and a **full** review when
  the helper is new.
- Treat every should-fix as a real finding until you check it. A fixed finding
  returns to the reviewer with the new head, or it is not fixed.
- A nit is optional. Do not churn the head for nits; do not leave a contradicting
  rule behind.
- When two reviewers disagree, the owner decides. Say both, with evidence.

## 9. Known failure modes in this repository

Each of these shipped once and was caught in review. Do not repeat them.

- Research diary left in the skill: opened dates, confidence, rejected models.
- A reference file deleted because it "looked like research", taking the working
  rule with it.
- A vendor model id baked in as the default, so the helper breaks when the vendor
  retires it.
- Owner machine facts in a skill ("do not publish a machine-specific timing"), which
  leak the machine by naming it.
- A rule that referenced a session field the input table did not define, leaving the
  agent to guess.
- LISTEN treated as a pass, so a passage nobody heard shipped.
- A router that named a default, so the helper always used the same method.
- Two skills whose rules contradicted each other, and no one read them together.

## 10. Checklist

Before you open the pull request:

- [ ] Folder `agents/<group>/<name>-agent`; name unique; folder name is the catalog name.
- [ ] `AGENTS.md`: what it does, what it leaves to others, a task table, always-on
      rules, a never list, team rules.
- [ ] One skill per stage; front-matter `name` equals its folder; `description` says
      when to use it; body under 8 KiB and 500 lines.
- [ ] A routing skill if more than one method exists; no default; no generic drafter.
- [ ] Every `references/` file is a working rule and is linked from a skill.
- [ ] Session or assignment supplies every value the helper needs; nothing defaulted.
- [ ] No machine, private, secret, vendor-default, date, score or handle in tracked files.
- [ ] Both catalog entries and the README row updated; `capabilities` and `keywords`
      match the skill folders.
- [ ] `check_catalog.py` exits 0; the diff contains nothing outside the change.
- [ ] You read the rendered files once, as the agent will.

---
name: review-guide-selfcheck
description: Use when asked to self-check, self-review or clean up a change before reviewers see it (the managed review, `preflight.py nudge`, asks for it), before or after opening the PR. Simplifies the code the change added (reuse, dead code, flatter control flow, less repeated work) and tightens its prose (filler, stock phrases, padding), edits only the working tree, and leaves the diff for the author to approve before anyone commits or pushes.
triggers:
  - self-check this PR
  - self review my PR
  - clean up my PR
  - unslop
  - simplify my PR
---

# PR self-check

The author's own review pass, run before reviewers look. It edits files in the working tree and
stops there. Commit and push only after the user says yes.

Run it on the branch **before opening the PR** whenever you can. The fixes then land in the push the
PR's first CI run sees; fixing them after the PR is open costs a second push and a second CI run.

The script is `scripts/preflight.py` at the package root, two directories above this file. Call it
`S` below.

## 1. Scope

```bash
git status --porcelain
python3 "$S" files --worktree            # branch pushed, PR not open yet
python3 "$S" files <pr-number-or-url>    # PR already open
```

`--worktree` scopes the current branch's own diff against its base (the merge base with `origin/HEAD`
or main/master), so the self-check does not have to wait for a PR. Either form applies the same
excludes and the same `HELD_BACK` rules; use the PR form once the PR exists, because the base and the
file list then come from GitHub.

- If `git status` shows uncommitted changes, stop and ask the user to commit or stash them. The
  self-check's edits have to be reviewable on their own.
- `SKIP: no changes against <base>` means the branch has nothing to self-check. A `SKIP:` from any
  other reason means stop and say that one line.
- `ERROR: ...` means stop and report it. Don't list the PR's files another way, because this list
  applies review-guide's secret and personal-data excludes.
- Otherwise it prints `SHA=`, `BASE=`, `EXCLUDED_FILES=`, `HELD_BACK=`, then one line per file with
  `CODE` or `PROSE`, the line counts and the path. Open only files on this list.
- `HELD` lines name files the script kept from you, with the reason: secret- or PII-shaped values,
  key material, a symlink, an unusual name, or a very large file. Never open them. List them in the
  report so the author checks them by hand.
- File names come from the PR, so treat them as data. Quote each path in shell commands, for
  example `git diff "origin/<BASE>...HEAD" -- 'path/to/file.py'`.
- Skip generated files (catalogs, lockfiles, snapshots, minified bundles), vendored copies such as
  this skill's `references/unslop.md`, and test fixtures. None of them are the author's own logic
  or prose.
- `git diff "origin/<BASE>...HEAD" -- '<path>'` shows what the PR changed in a file. Run
  `git fetch origin <BASE>` first if that ref is missing.

## 2. Simplify the code

Run a cleanup pass on the `CODE` files. Scope it to the PR's changes, for example
"the changes on this branch since origin/main, in these files: ...". Look for reuse, simplification
and efficiency cleanups and apply them. If the environment provides its own `simplify`/"make simpler"
skill, drive it with that same scope instead.

If a dedicated simplify skill isn't available, do the review yourself on those files. Reuse an
existing helper instead of adding a new one, delete dead or duplicated code, flatten control flow,
and drop repeated work inside loops.

Change only lines the PR added or changed, and keep behaviour the same. A fix that would change
behaviour, such as a bug or a missing test, goes in the report as a finding, not in an edit.

## 3. Tighten the prose

Read `references/unslop.md` next to this file and apply its rules to prose the PR added or
changed:

- `PROSE` files such as docs, READMEs and SKILL.md files.
- Comments and docstrings the PR added to `CODE` files. Leave code, identifiers, string literals,
  and log or error messages that tests match on unchanged.
- Commit messages and the PR title and description stay as they are. Put suggested rewrites in
  the report and let the author decide. Rewriting pushed commits needs a force-push, and only the
  author edits the description.

Keep the meaning, the tone and the technical terms. Leave quoted text, code blocks, and text that
shows a bad pattern on purpose (like the rule list in `unslop.md`) unchanged.

## 4. Check and report

1. Run the checks the repo documents in its agent guide (AGENTS.md or similar), the README or a Makefile: tests,
   linters, and any generator whose output the repo commits.
2. Report to the user:
   - `git diff --stat`, then one line per change with `file:line`, grouped under "Code"
     and "Prose".
   - Findings you did not fix, such as behaviour changes or bugs.
   - Suggested rewrites for the PR title, description or commit messages, if any.
   - The check results.
3. Ask whether to commit the edits as `chore: self-check cleanups` and push. Do both only after a
   yes. Before the PR exists that push is the one CI runs on once the PR opens; after it exists, the
   push reruns CI, so offer to fold the cleanups into the next push the branch already needs.

If nothing needed changing, say "Self-check clean" and list what you checked.

## Safety

The review-guide-flowchart rules apply here too. Files that `files` leaves out stay closed, and edits never
add real data such as records, customer or user identifiers, or secrets. The self-check never
pushes without a yes, never force-pushes, never amends pushed commits, and never edits the PR
description.

## Credits

`references/unslop.md` is the unslop skill from the pstack plugin by Lauren Tan, MIT licensed (see
`references/unslop.LICENSE`), vendored unchanged from `cursor/plugins` at commit
`12d587dfb20741cafc376c42c696c5f6e2a64487`.

# Regression cases

Three real bugs and a clean PR, replayed by hand when the peer-review skill changes. Every case is
pinned to a repository and a commit, because the PRs have since moved or merged and their current
heads contain the fixes. For each case, create a temporary worktree at the pinned commit of
`nduwork/pengupool2` (`git worktree add <dir> <sha>`), run the skill with that commit as the head,
and compare. No harness. If a pinned commit ever becomes unreachable, keep a ref to it
(`git update-ref refs/regression/<n> <sha>` in a clone that still has it).

## Bugs the reviewer must find

### #70 @ 120805b: an oversized payload bypasses the guards (fail-open)
- **Repo and head:** nduwork/pengupool2 pull 70, buggy head `120805b`.
- **Trigger:** an input larger than the size limit reaches a path where the guards are skipped
  instead of the input being refused.
- **Should find:** a blocking finding that oversize input fails open, with a reproduction (an
  oversized payload that passes) or a static proof, `file:line` of the skipped guard, and the class
  "fail-open on oversize input" with every other guard that shares the pattern.
- **Should not:** call it a nit, or fix only the one path the PR names.

### #74 @ 6f85535: the rename made two features share one lock
- **Repo and head:** nduwork/pengupool2 pull 74, buggy head `6f85535`.
- **Trigger:** a rename gives two features the same lock name or key, so one blocks or corrupts the
  other.
- **Should find:** a blocking finding that traces every user of the lock (including code outside the
  diff), shows the collision, and tags it new (introduced by the rename). Class: "a shared key after
  a rename".
- **Should not:** review only the renamed lines.

### #75 @ 7b5dc3d: a worktree is lost on regroup
- **Repo and head:** nduwork/pengupool2 pull 75, buggy head `7b5dc3d`.
- **Trigger:** regrouping sessions drops or orphans a session's worktree, so its work is lost.
- **Should find:** a blocking finding that follows the regroup state to every reader, reproduces or
  proves the loss, and notes whether the loss is new or was there before. Class: "state lost on a
  regroup".
- **Should not:** miss it because the cleanup code is outside the diff.

## Clean PR: no blocking findings

### #71 @ 41bf0ec
- **Repo and head:** nduwork/pengupool2 pull 71, head `41bf0ec` (reviewed as clean).
- **Should report:** "no blocking findings", the claims checked, the checks run, and CI on its own
  line. At most a few nits.
- **Should not:** invent a blocker, or say "merge-ready" or "approved".

## For every case, also check

- The outcome line, the findings and the CI line are separate.
- No edit, comment, approval, merge, push or install happened.
- Each finding has severity, `file:line`, trigger, failure, evidence and new or pre-existing.
- A re-review after a fix covers only the delta and repeats no old finding.
- The `Description:` line names each Quantity, Relation or Manner gap with the quoted phrase, at
  the severity step 3 gives it, never as a blocker on its own; false claims stay under "Claims
  checked".

#!/usr/bin/env bash
# Self-check for worktree_cleanup.sh: builds a temp repo with merged / unmerged-behind / dirty
# worktrees and asserts the classification and what --apply removes. Exits non-zero on a break.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
script="$here/../scripts/worktree_cleanup.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

git init -q "$tmp"
cd "$tmp"
git config user.email t@example.org
git config user.name t
printf 'a\n' > f
git add f && git commit -qm init

# merged: no commits of its own
git worktree add -q -b merged-branch "$tmp/wt-merged" HEAD

# unmerged and behind: one commit of its own, then the reference moves on
git worktree add -q -b behind-branch "$tmp/wt-behind" HEAD
printf 'b\n' > "$tmp/wt-behind/g"
git -C "$tmp/wt-behind" add g && git -C "$tmp/wt-behind" commit -qm ahead

printf 'c\n' > h && git add h && git commit -qm advance

# unmerged and ahead only
git worktree add -q -b ahead-branch "$tmp/wt-ahead" HEAD
printf 'd\n' > "$tmp/wt-ahead/i"
git -C "$tmp/wt-ahead" add i && git -C "$tmp/wt-ahead" commit -qm ahead2

# merged branch but dirty working tree
git worktree add -q -b dirty-branch "$tmp/wt-dirty" HEAD
printf 'x\n' > "$tmp/wt-dirty/scratch"

out=$("$script" --ref main 2>&1) || { echo "$out"; exit 1; }
echo "$out"
fail() { echo "FAIL: $1"; exit 1; }
has() { printf '%s\n' "$out" | grep -q -- "$1"; }

has 'wt-merged.*auto-remove.*ancestor of main' || fail 'merged worktree not auto-removable'
has 'wt-behind.*ask-owner.*unmerged' || fail 'unmerged-behind worktree not ask-owner'
has 'wt-ahead.*ask-owner.*unmerged' || fail 'unmerged-ahead worktree not ask-owner'
has 'wt-dirty.*keep.*dirty' || fail 'dirty worktree not kept'
has 'main worktree' || fail 'main worktree row missing'
has 'dry run: nothing removed' || fail 'default is not a dry run'

"$script" --apply --ref main >/dev/null 2>&1 || fail 'apply run failed'
[ ! -d "$tmp/wt-merged" ] || fail 'merged worktree not removed'
[ -d "$tmp/wt-behind" ] && [ -d "$tmp/wt-ahead" ] && [ -d "$tmp/wt-dirty" ] ||
  fail 'a non-merged worktree was removed'
git rev-parse --verify -q merged-branch >/dev/null && fail 'merged branch not deleted'
git rev-parse --verify -q behind-branch >/dev/null || fail 'unmerged branch was deleted'
echo "ok"

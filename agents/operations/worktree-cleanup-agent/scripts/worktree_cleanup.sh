#!/usr/bin/env bash
# Classify this repository's git worktrees and remove only the provably merged, idle ones.
# Usage: worktree_cleanup.sh [--apply] [--ref <branch>]     (default: dry-run)
# Never removes the main worktree, a dirty/locked/stashed worktree, or one with a live session in it.
set -uo pipefail

apply=0 ref=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) apply=1 ;;
    --ref) ref=$2; shift ;;
    -h|--help) sed -n '2,4p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

if ! wts=$(git worktree list --porcelain 2>/dev/null) || [ -z "$wts" ]; then
  echo "not a git repository" >&2; exit 2
fi

w_path=() w_head=() w_branch=() w_locked=()
while IFS= read -r line; do
  case "$line" in
    "worktree "*) w_path+=("${line#worktree }"); w_head+=(""); w_branch+=(""); w_locked+=("") ;;
    "HEAD "*)     w_head[${#w_head[@]}-1]=${line#HEAD } ;;
    "branch refs/heads/"*) w_branch[${#w_branch[@]}-1]=${line#branch refs/heads/} ;;
    "locked"*)    w_locked[${#w_locked[@]}-1]=1 ;;
  esac
done <<< "$wts"

[ -n "$ref" ] || ref=${w_branch[0]:-}
[ -n "$ref" ] || ref=main
live_cwds=$(lsof -w -d cwd -Fpn 2>/dev/null | sed -n 's/^n//p')

is_live() {
  [ -n "$live_cwds" ] || return 1
  printf '%s\n' "$live_cwds" | grep -qxF -- "$1" && return 0
  printf '%s\n' "$live_cwds" | grep -qF -- "$1/"
}
has_stash() { git stash list 2>/dev/null | grep -q "On $1:"; }
dirty() { [ -n "$(git -C "$1" status --porcelain 2>/dev/null | head -n1)" ]; }

r_path=() r_branch=() r_tip=() r_class=() r_ev=() r_guards=() r_action=() r_delwt=() r_delflag=()

row() {  # path branch tip behind/ahead class evidence guards action delwt delflag
  r_path+=("$1"); r_branch+=("$2"); r_tip+=("$3"); r_class+=("$5")
  r_ev+=("$6"); r_guards+=("$7"); r_action+=("$8"); r_delwt+=("$9"); r_delflag+=("${10}")
  printf '%-46s | %-30s | %-10s | %-7s | %-10s | %-40s | %-12s | %s\n' \
    "$1" "${2:--}" "${3:0:10}" "$4" "$5" "$6" "${7:--}" "$8"
}

printf '%-46s | %-30s | %-10s | %-7s | %-10s | %-40s | %-12s | %s\n' \
  PATH BRANCH TIP BEH/AHD CLASS EVIDENCE GUARDS ACTION

for i in "${!w_path[@]}"; do
  p=${w_path[$i]} b=${w_branch[$i]} h=${w_head[$i]}
  if [ "$i" -eq 0 ]; then
    row "$p" "$b" "$h" "-" never "main worktree" "" "keep" 0 ""
    continue
  fi
  if [ ! -d "$p" ]; then
    row "$p" "$b" "$h" "-" auto-remove "directory missing (prunable)" "" "prune entry" 0 ""
    continue
  fi

  guards=()
  [ -n "${w_locked[$i]}" ] && guards+=("locked")
  dirty "$p" && guards+=("dirty")
  [ -n "$b" ] && has_stash "$b" && guards+=("stash")
  is_live "$p" && guards+=("live-session")
  guardstr=$(IFS=,; echo "${guards[*]:-}")

  behind=0 ahead=0
  if [ -n "$b" ]; then
    behind=$(git rev-list --count "$b..$ref" 2>/dev/null || echo 0)
    ahead=$(git rev-list --count "$ref..$b" 2>/dev/null || echo 0)
  fi
  ba="${behind:-0}/${ahead:-0}"

  if [ -n "$guardstr" ]; then
    row "$p" "$b" "$h" "$ba" keep "guarded" "$guardstr" "keep" 0 ""
  elif [ -z "$b" ]; then
    row "$p" "$b" "$h" "$ba" auto-remove "detached HEAD, clean" "" "remove worktree" 1 ""
  elif [ "$b" = "$ref" ]; then
    row "$p" "$b" "$h" "$ba" never "same as reference ${ref}" "" "keep" 0 ""
  elif [ "${ahead:-1}" = 0 ]; then
    row "$p" "$b" "$h" "$ba" auto-remove "ancestor of ${ref}" "" "remove worktree, branch -d" 1 -d
  else
    pr=$(gh pr view "$b" --json number,state,headRefOid \
           --template '{{.number}} {{.state}} {{.headRefOid}}' 2>/dev/null || true)
    if [ -n "$pr" ]; then
      read -r prn prstate prhead <<< "$pr"
      if [ "$prstate" = MERGED ] && [ "$prhead" = "$h" ]; then
        row "$p" "$b" "$h" "$ba" auto-remove "PR #${prn} MERGED, tip == headRefOid" "" \
            "remove worktree, branch -D" 1 -D
      elif [ "$prstate" = MERGED ]; then
        row "$p" "$b" "$h" "$ba" ask-owner \
            "PR #${prn} MERGED but tip ${h:0:7} != headRefOid ${prhead:0:7}" "" "list, ask owner" 0 ""
      else
        row "$p" "$b" "$h" "$ba" ask-owner "PR #${prn} ${prstate}" "" "list, ask owner" 0 ""
      fi
    else
      row "$p" "$b" "$h" "$ba" ask-owner "unmerged, ${ahead} ahead of ${ref}" "" "list, ask owner" 0 ""
    fi
  fi
done

for i in "${!r_path[@]}"; do
  [ "${r_class[$i]}" = auto-remove ] && [ -n "${r_branch[$i]}" ] &&
    echo "restore: git branch ${r_branch[$i]} ${r_tip[$i]}"
done

if [ "$apply" -eq 0 ]; then
  echo "dry run: nothing removed (run with --apply)"
  exit 0
fi
for i in "${!r_path[@]}"; do
  [ "${r_class[$i]}" = auto-remove ] || continue
  p=${r_path[$i]}
  if [ "${r_delwt[$i]}" = 1 ]; then
    git worktree remove "$p" || { echo "kept worktree (remove failed): $p"; continue; }
    echo "removed worktree: $p"
  fi
  b=${r_branch[$i]}
  [ -n "$b" ] && [ "$b" != "$ref" ] || continue
  git branch "${r_delflag[$i]:--d}" "$b" && echo "deleted branch: $b" || echo "kept branch (delete failed): $b"
done
git worktree prune && echo "pruned stale worktree entries"

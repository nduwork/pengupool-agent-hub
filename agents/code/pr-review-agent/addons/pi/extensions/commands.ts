/**
 * Pure command-matching helpers shared by the Pi extension and its tests.
 *
 * These have no dependencies (no Pi imports) so they run anywhere, including under
 * `node --test`. The merge-guard logic itself lives in scripts/preflight.py; this only
 * decides which bash commands the extension bothers to hand to it.
 */

// Matched at the start of a line or after a shell separator so `echo 'gh pr merge'` doesn't count.
const SEP = String.raw `(?:^|[;&|(]\s*)`;
const PR_MERGE = new RegExp(SEP + String.raw `gh\s+pr\s+merge(?=\s|$)`);
// The REST merge endpoint, e.g. `repos/org/repo/pulls/7/merge`. The script confirms the method.
const REST_MERGE = /\bpulls\/\d+\/merge\b/;

/** A command that could merge a PR: `gh pr merge`, or the REST merge endpoint. */
export function isPrMerge(command: string): boolean {
  return PR_MERGE.test(command) || REST_MERGE.test(command);
}

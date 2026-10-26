import { test } from "node:test";
import assert from "node:assert/strict";
import { isPrMerge } from "../extensions/commands.ts";

test("isPrMerge matches gh pr merge and the REST merge endpoint", () => {
  assert.ok(isPrMerge("gh pr merge 7 --squash"));
  assert.ok(isPrMerge("git add . && gh pr merge"));
  assert.ok(isPrMerge("gh api -X PUT repos/org/repo/pulls/7/merge"));
  assert.ok(!isPrMerge("gh pr view 7"));
  assert.ok(!isPrMerge("echo 'gh pr merge'"));
  assert.ok(!isPrMerge("gh pr merge; cat x"));  // a trailing `;` would let shell syntax carry through
  assert.ok(!isPrMerge("gh api repos/org/repo/pulls/7"));
});

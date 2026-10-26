# Codex as the adversarial reviewer (optional add-on)

The `review-guide-adversarial-review` skill works with any independent reviewer. This add-on makes
the Codex CLI that reviewer, through the Codex companion script from the pi-codex package. Any agent
that can run a command can use it.

## Needs

- `node`, the `codex` binary on `PATH`, and an authenticated Codex install.
- The companion script installed; set `PI_CODEX_ROOT` to its folder.

```bash
printf '%s\n' "${PI_CODEX_ROOT:?the Codex companion is not installed}"
codex --version
```

## Turn it on

In the repo's `.github/review-guide.yml`:

```yaml
adversarial_review: true
adversarial_reviewer: node "$PI_CODEX_ROOT/scripts/codex-companion.mjs" adversarial-review --wait --scope branch --base {base}
```

The skill replaces `{base}` with `origin/<base>`. For uncommitted work use `--scope working-tree`.
For a large change, run it in the background instead (`--background` in place of `--wait`); the
companion records the job so you can check on it later.

Return Codex's output verbatim. When Codex fails on its model or its credentials, report the error
and continue the managed review; the self-check and flowchart do not depend on it.

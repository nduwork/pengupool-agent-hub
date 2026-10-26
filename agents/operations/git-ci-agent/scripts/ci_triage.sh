#!/usr/bin/env bash
# Triage a failed run by hand, the same way the reusable workflow does.
#
#   cd <checkout of the failing repository at the failing commit>
#   gh run view <run-id> --log-failed | tail -n 400 > /tmp/failed.log
#   ~/Documents/repos/ci-debug/scripts/ci_triage.sh <run-id> /tmp/failed.log /tmp/report.md
#
# The local model runner (pi + Ollama today; see run_model below) may edit the
# working tree; review `git diff` and the report. It runs with no GitHub token
# and no API keys. Keep the prompt in step with
# .github/workflows/triage.yml.
set -euo pipefail

run_id="$1"
log_file="$2"
report_file="$3"
model="${CI_DEBUG_MODEL:-qwen3.8:27b}"
checks="${CI_DEBUG_CHECKS:-the checks AGENTS.md or README.md documents}"

# read -d rather than $(cat <<EOF): macOS bash 3.2 misparses a heredoc in $().
read -r -d '' prompt <<EOF || true
A GitHub Actions run failed in this repository (run ${run_id}).
The failed steps' log is in ${log_file}. Read AGENTS.md first if it exists.

Find the root cause and fix it with the smallest change that addresses it:
- Read the log, then the code the failing step runs. Trace the cause; do not
  patch the symptom.
- If a code change fixes it, make it and run ${checks}.
- If the cause is outside the code (an outage, an expired credential, a runner
  problem), change nothing and say so.

Never: commit, push, merge, run gh, touch .github/workflows, print or read
secrets, keys or tokens, or delete files you did not create.

Finish with a short report in plain prose: what failed, the cause, what you
changed (file and why) or why nothing was changed, and the check result.
EOF

# The engine: a local model runner. Swap the pi line to use another one; keep the
# environment scrubbed and the model on this machine.
run_model() {
  env -u GH_TOKEN -u GITHUB_TOKEN -u OPENAI_API_KEY -u ANTHROPIC_API_KEY -u BRAVE_API_KEY \
    pi -p --provider ollama --model "$model" --no-session --tools read,bash,edit,write "$1"
}

run_model "$prompt" > "$report_file" 2>&1 \
  || echo "The model runner exited with an error; see the report above." >> "$report_file"

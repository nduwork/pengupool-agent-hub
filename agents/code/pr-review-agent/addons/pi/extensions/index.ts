/**
 * review-guide: a Pi extension for the review-guide package.
 *
 * The review is manual: `/review-guide [pr]` asks `scripts/preflight.py nudge` what the agent should
 * run for that PR (or the current branch) and relays the answer as a follow-up message. Nothing
 * fires on its own.
 *
 * It also registers a `tool_call` guard that blocks a `gh pr merge` whose PR has no current
 * flowchart, so the review happens before the merge. That is the one deliberate block; every other
 * path is guarded, never throws, and lets the run continue.
 *
 * All the config, opt-out and marker rules live in preflight.py; this file only maps the Pi command
 * and tool events onto the script.
 */
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { isPrMerge } from "./commands.ts";

/**
 * Run `python3` with `args` (never a shell string). Resolves with the process's exit code and
 * stdout, or `{ code: null, out: "" }` on a spawn error or a 15s timeout. It is the only way this
 * extension talks to the script.
 */
async function spawnPython(args: string[]): Promise<{ code: number | null; out: string }> {
  return new Promise((resolve) => {
    let settled = false;
    const finish = (code: number | null, out: string) => {
      if (!settled) {
        settled = true;
        resolve({ code, out });
      }
    };
    let child: ReturnType<typeof spawn>;
    try {
      child = spawn("python3", args, { stdio: ["pipe", "pipe", "pipe"] });
    } catch {
      return finish(null, "");
    }
    let out = "";
    child.stdout!.on("data", (d: Buffer) => { out += d; });
    child.on("error", () => finish(null, ""));
    child.on("close", (code) => finish(code, out));
    try {
      child.stdin!.end();
    } catch {
      /* stdin already closed; not a failure */
    }
    const timer = setTimeout(() => {
      try {
        child.kill();
      } catch {
        /* already gone */
      }
      finish(null, "");
    }, 15_000);
    timer.unref?.();
  });
}

function scriptPath(): string {
  // This add-on sits at <helper>/addons/pi/extensions/; the core script is <helper>/scripts/.
  const root = process.env.REVIEW_GUIDE_ROOT ?? join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
  return join(root, "scripts", "preflight.py");
}

/** Pull the human instruction out of the script's JSON ("" when there is nothing to say). */
function instruction(raw: string): string {
  if (!raw) return "";
  try {
    const text = JSON.parse(raw)?.instruction;
    return typeof text === "string" ? text : "";
  } catch {
    return "";
  }
}

export default function (pi: ExtensionAPI): void {
  // Before a merge runs: if the PR's flowchart is missing or stale, block the merge and hand the
  // agent the reason, so the review happens first. This is the one deliberate block in review-guide;
  // every path fails open, so a guard error, timeout or unexpected output lets the merge through.
  pi.on("tool_call", async (event, ctx) => {
    if (event.toolName !== "bash") return undefined;
    const input = event.input as { command?: unknown } | undefined;
    const command = typeof input?.command === "string" ? input.command : "";
    if (!isPrMerge(command)) return undefined;
    try {
      const { code, out } = await spawnPython([scriptPath(), "merge-guard", "--command", command]);
      const reason = out.trim();
      if (code === 1 && reason) {
        try {
          ctx.ui.notify(reason, "warning");
        } catch {
          /* no UI: the block reason still reaches the model */
        }
        return { block: true, reason };
      }
    } catch {
      /* fail open: a guard error must never stop the run */
    }
    return undefined;
  });

  pi.registerCommand("review-guide", {
    description: "Run the managed review for a PR (or the current branch) by hand",
    handler: async (args, ctx) => {
      const target = (args ?? "").trim();
      let text = "";
      try {
        const { out } = await spawnPython([scriptPath(), "nudge", ...(target ? [target] : [])]);
        text = instruction(out);
      } catch {
        /* a command must never throw */
      }
      if (!text) {
        ctx.ui.notify("review-guide: nothing to review here (review-guide is off, or there is no PR).", "info");
        return;
      }
      try {
        pi.sendUserMessage(text, { deliverAs: "followUp" });
      } catch {
        ctx.ui.notify(text, "info");
      }
    },
  });
}

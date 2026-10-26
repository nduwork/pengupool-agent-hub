#!/usr/bin/env python3
"""Build runner-stats.json: per-repo GitHub runner status + local instance health.

Run via runner_stats.sh (which sets RUNNER_ROOT/OWNER/STATS_OUT). Idempotent,
writes atomically (tmp + os.replace). No secrets are emitted — only names,
statuses, labels, and local service/version health.
"""
import json
import os
import subprocess
import sys

RUNNER_ROOT = os.path.expanduser(os.environ.get("RUNNER_ROOT", "~/actions-runners"))
OWNER = os.environ.get("OWNER", "nduworker")
STATS_OUT = os.path.expanduser(os.environ.get("STATS_OUT", "~/actions-runners/runner-stats.json"))
INSTANCES = os.path.join(RUNNER_ROOT, "instances")

# repo -> (owner, [instance dirs]) — most repos live under the nduworker user
# account; pengutool is under the `nduwork` ORG. Keep in sync with README.
REPO_OWNERS = {
    "careerlifty": "nduworker",
    "conference-note": "nduworker",
    "oh-tidepool": "nduworker",
    "agenton": "nduworker",
    "nduwork": "nduworker",
    "pengutool": "nduwork",
    "pengupool-agent-hub": "nduwork",
}

# repo -> list of instance dir names (relative to INSTANCES) or absolute paths.
# Keep in sync with README inventory.
REPO_INSTANCES = {
    "careerlifty": [f"nduworkstation-{i}" for i in range(1, 10)],
    "conference-note": ["nduworkstation-conference-note"],
    "conference-note-cost": ["nduworkstation-conference-note-cost"],
    "oh-tidepool": ["nduworkstation-oh-tidepool", "nduworkstation-oh-tidepool-2", "nduworkstation-oh-tidepool-3", "nduworkstation-oh-tidepool-4"],
    "agenton": ["nduworkstation-agenton"],
    "nduwork": ["nduworkstation-nduwork"],
    "pengutool": ["nduworkstation-pengutool", "nduworkstation-pengutool-2"],
    "pengupool-agent-hub": ["nduworkstation-pengupool-agent-hub", "nduworkstation-pengupool-agent-hub-2"],
}


def gh_runners(repo: str):
    owner = REPO_OWNERS.get(repo, OWNER)
    try:
        raw = subprocess.run(
            ["gh", "api", f"repos/{owner}/{repo}/actions/runners", "--jq",
             '[.runners[] | {name,status,labels:[.labels[].name]|join(",")}]'],
            capture_output=True, text=True, check=True).stdout
        return json.loads(raw) if raw.strip() else []
    except Exception:
        return []


def instance_health(dir_name: str):
    path = dir_name if dir_name.startswith("/") else os.path.join(INSTANCES, dir_name)
    name = os.path.basename(path)
    # nduworkstation-nduwork is installed via svc.sh (Interactive priority, frozen
    # .path with ollama), so its launchd label differs from the git_runners.sh pattern.
    label = f"com.github.actions.{name}"
    if name == "nduworkstation-nduwork":
        label = "actions.runner.nduworker-nduwork.nduworkstation-nduwork"
    svc = subprocess.run(
        ["launchctl", "print", f"gui/{os.getuid()}/{label}"],
        capture_output=True).returncode == 0
    listener = os.path.join(path, "bin", "Runner.Listener")
    ver = "unknown"
    if os.path.exists(listener):
        try:
            ver = subprocess.run([listener, "--version"], capture_output=True,
                                 text=True).stdout.strip() or "unknown"
        except Exception:
            pass
    return {"instance": dir_name, "service_running": svc, "installed_version": ver}


def latest_runner_version():
    try:
        v = subprocess.run(["gh", "api", "repos/actions/runner/releases/latest",
                            "--jq", ".tag_name"], capture_output=True, text=True,
                           check=True).stdout.strip().lstrip("v")
        return v
    except Exception:
        return ""


def main():
    repos = []
    total = 0
    online = 0
    for repo, dirs in REPO_INSTANCES.items():
        runners = gh_runners(repo)
        owner = REPO_OWNERS.get(repo, OWNER)
        for r in runners:
            total += 1
            if r.get("status") == "online":
                online += 1
        instances = [instance_health(d) for d in dirs]
        repos.append({"repo": repo, "owner": owner, "runners": runners, "instances": instances})

    doc = {
        "generated_at": subprocess.run(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
                                       capture_output=True, text=True, check=True).stdout.strip(),
        "owner": OWNER,
        "latest_runner_version": latest_runner_version(),
        "total_runners": total,
        "online_runners": online,
        "offline_runners": total - online,
        "repos": repos,
        "notes": ("runners[] = GitHub-reported registration/status; "
                  "instances[] = local launchd service health + installed version"),
    }
    tmp = STATS_OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")
    os.replace(tmp, STATS_OUT)
    print(f"Wrote {STATS_OUT}: {total} runners total, {online} online")


if __name__ == "__main__":
    sys.exit(main())

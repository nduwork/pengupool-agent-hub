#!/usr/bin/env python3
"""Check .claude-plugin/marketplace.json against the skill repositories it pins.

For every plugin: a unique name, a github or git-subdir source pinned to a 40-hex sha
that exists on that repo, an AGENTS.md, and skills/<name>/SKILL.md files whose
frontmatter has a description and a name equal to the directory (under source.path for
git-subdir), and a body of at most 8 KiB and 500 lines. A helper kept in this repository
must sit at agents/<category>/<name>. No harness folders (.claude/, .codex/, ...) in a helper,
no harness-only tool names in its AGENTS.md or SKILL.md files, and no harness
name in the files that instruct an agent, outside an optional addons/<harness>/ folder or a skill
named for its harness. Every `pengupool <command>` those files name must be one the app's
`pengupool help` lists. Reads repos with $GH_TOKEN
(needed for private repos). Exits 1 and prints
every problem found.
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.github.com"
SHA = re.compile(r"^[0-9a-f]{40}$")
MAX_BODY_BYTES, MAX_BODY_LINES = 8192, 500  # PenguPool's skill checklist
THIS_REPO = "nduwork/pengupool-agent-hub"
# Helpers run in any agent harness: no harness folders, and no harness-only tool names, config
# files or model ids in AGENTS.md or SKILL.md. Say "run the command", "read the file" instead.
HARNESS_DIRS = {".claude", ".codex", ".pi", ".cursor", ".gemini", ".opencode", ".agents"}
HARNESS_FILES = {"CLAUDE.md", "GEMINI.md"}
# PenguPool's own checklist (internal/pool/memory.go secretRe) runs on AGENTS.md and skills/; keep
# this copy identical so the catalog never ships a helper the app rejects.
SECRET = re.compile(r"(?i)(AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,}"
                    r"|gh[pousr]_[A-Za-z0-9]{30,}|xox[abpr]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
                    r"|(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/+=]{16,})")
HARNESS_WORDS = re.compile(
    r"\b(?:TodoWrite|TodoRead|SendMessage|AskUserQuestion|ExitPlanMode|NotebookEdit|codex_ask"
    r"|(?:Task|Bash|Read|Edit|Write|Grep|Glob|WebFetch|WebSearch) tool|Claude Code"
    r"|claude-(?:opus|sonnet|haiku|fable)[\w.-]*)\b|CLAUDE\.md|~/\.claude|\.claude/|\.codex/")
# Any harness name in the files that tell an agent what to do. A feature only one harness has stays
# as a clearly optional add-on, named for its harness: a folder addons/<harness>/ or a skill whose
# name contains the harness. A line that points at such an add-on may name its harness.
HARNESS_NAMES = ("claude", "codex", "gemini", "copilot", "opencode", "pi", "omp")
HARNESS_NAME = re.compile(r"\b(?:" + "|".join(HARNESS_NAMES) + r")\b", re.I)
# Tools a helper operates that happen to be built on a harness (not the agent it runs in).
ENGINE_FILES = {"git-ci-agent": {"scripts/ci_triage.sh", ".github/workflows/triage.yml"}}  # local model runner
# The commands `pengupool help` lists (0.11.1), and the second word where a command takes one.
# Keep in step with the app's help so a helper is never told to run a command the app lacks.
PENGUPOOL_COMMANDS = {"daemon", "new", "ls", "attach", "kill", "web", "send", "search", "memory",
                      "team", "epic", "decide", "eval", "rpc", "bridge", "hook", "worker", "version", "help"}
PENGUPOOL_SUBCOMMANDS = {"memory": {"search"}, "team": {"request"}, "epic": {"propose", "milestone"}}
PENGUPOOL_CALL = re.compile(r"\bpengupool +([a-z][\w-]*)(?: +([a-z][\w-]*))?")


def get(path):
    req = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GH_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (404, 422):  # 422: unknown commit
            return None
        raise


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            out[k.strip()] = v.strip().strip("\"'")
    return out


def skill_problems(dirname, text):
    fm = frontmatter(text)
    probs = []
    if fm.get("name") != dirname:
        probs.append(f"skills/{dirname}/SKILL.md: frontmatter name {fm.get('name')!r} must be {dirname!r}")
    if not fm.get("description"):
        probs.append(f"skills/{dirname}/SKILL.md: no description in frontmatter")
    body = re.sub(r"^---\n.*?\n---", "", text, count=1, flags=re.S)
    size, lines = len(body.encode()), body.count("\n")
    if size > MAX_BODY_BYTES or lines > MAX_BODY_LINES:
        probs.append(f"skills/{dirname}/SKILL.md: body is {size} bytes, {lines} lines; the limit is "
                     f"{MAX_BODY_BYTES} bytes and {MAX_BODY_LINES} lines (move detail to references/)")
    return probs


def layout_problems(p):
    # A helper kept in this repository lives at agents/<category>/<name>: the catalog's category is
    # the source of truth for its group, and the folder mirrors it.
    src = p.get("source") or {}
    if not (isinstance(src, dict) and src.get("source") == "git-subdir"
            and re.match(r"^https://github\.com/" + re.escape(THIS_REPO) + r"(\.git)?$", src.get("url", ""))):
        return []
    want = f"agents/{p.get('category', '<category>')}/{p.get('name', '?')}"
    if not p.get("category"):
        return [f"no category; set one and keep the folder at {want}"]
    if src.get("path", "").strip("/") != want:
        return [f"source.path {src.get('path')!r} must be {want!r} (its category and name)"]
    return []


def harness_problems(fname, text):
    return [f"{fname}: names {w!r}, which only one agent harness has; say what to do instead"
            for w in sorted(set(m.group(0) for m in HARNESS_WORDS.finditer(text)))]


def harness_dir_problems(base, paths):
    hits = sorted({p for p in paths if p.startswith(base)
                   and (HARNESS_DIRS & set(p[len(base):].split("/"))
                        or p[len(base):] in HARNESS_FILES
                        or (p[len(base):].startswith("skills/") and p.rsplit("/", 1)[-1] in HARNESS_FILES))})
    return [f"{h}: harness-specific folder; a helper is AGENTS.md + skills/ only" for h in hits[:5]]


def scanned(rel):
    # The files that tell an agent what to do, install it or run it. History (logs/, CHANGELOG.md),
    # research notes and tests are about harnesses, not instructions to use one.
    return (rel in ("AGENTS.md", "README.md", "package.json", "pyproject.toml")
            or rel.startswith(("skills/", "scripts/", ".github/workflows/")) or rel.endswith(".sh"))


def addon_refs(rels):
    skills = {r.split("/")[1] for r in rels if r.startswith("skills/") and r.count("/") >= 2}
    named = {k for k in skills if set(k.lower().split("-")) & set(HARNESS_NAMES)}
    return named, [f"addons/{h}" for h in HARNESS_NAMES] + sorted(named)


def secret_problems(files):
    """PenguPool's checklist: no possible secret in AGENTS.md or anywhere under skills/."""
    probs = []
    for rel, text in sorted(files.items()):
        m = (rel == "AGENTS.md" or rel.startswith("skills/")) and SECRET.search(text)
        if m:
            probs.append(f"{rel}:{text[:m.start()].count(chr(10)) + 1}: possible secret; PenguPool's "
                         "checklist rejects it (use a placeholder such as <token>)")
    return probs


def cli_problems(files):
    """files: {path relative to the helper: text}. One problem per unknown `pengupool` command."""
    probs = []
    for rel, text in sorted(files.items()):
        if not (scanned(rel) or rel.startswith("skills/")):
            continue
        for m in PENGUPOOL_CALL.finditer(text):
            cmd, sub = m.groups()
            subs = PENGUPOOL_SUBCOMMANDS.get(cmd)
            if cmd not in PENGUPOOL_COMMANDS or (subs and sub not in subs):
                line = text[:m.start()].count("\n") + 1
                probs.append(f"{rel}:{line}: `{m.group(0)}` is not a command `pengupool help` lists")
    return probs


def harness_name_problems(name, files):
    """files: {path relative to the helper: text}. Returns one problem per offending file."""
    named, refs = addon_refs(files)
    probs = []
    for rel, text in sorted(files.items()):
        top = rel.split("/")
        if (not scanned(rel) or rel in ENGINE_FILES.get(name, set()) or top[0] == "addons"
                or (top[0] == "skills" and len(top) > 2 and top[1] in named)):
            continue
        bad = [i for i, line in enumerate(text.splitlines(), 1)
               if HARNESS_NAME.search(line) and not any(r in line for r in refs)]
        if bad:
            probs.append(f"{rel}:{bad[0]}: names an agent harness ({len(bad)} line(s)); keep a "
                         "harness-only feature in addons/<harness>/ or a skill named for it")
    return probs


BLOBS = {}


def blob_text(repo, sha):
    if sha not in BLOBS:
        b = get(f"/repos/{repo}/git/blobs/{sha}") or {}
        try:
            BLOBS[sha] = base64.b64decode(b.get("content", "")).decode()
        except (UnicodeDecodeError, ValueError):
            BLOBS[sha] = ""
    return BLOBS[sha]


def check_plugin(p, seen):
    name = p.get("name", "?")
    probs = layout_problems(p)
    if name in seen:
        probs.append("duplicate name")
    seen.add(name)
    src = p.get("source") or {}
    if not isinstance(src, dict):
        return probs + ["source must be an object"]
    sha, base = src.get("sha", ""), ""
    if src.get("source") == "github":
        repo = src.get("repo", "")
    elif src.get("source") == "git-subdir":
        m = re.match(r"^https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?$", src.get("url", ""))
        repo, base = (m.group(1) if m else ""), src.get("path", "").strip("/") + "/"
        if base == "/" or ".." in base.split("/"):
            return probs + ["git-subdir source needs a path inside the repo"]
    else:
        repo = ""
    if not repo:
        return probs + ["source must be {source: github, repo} or {source: git-subdir, url: https://github.com/owner/name.git, path}"]
    if not SHA.match(sha):
        return probs + [f"source.sha {sha!r} is not a full 40-character commit"]
    if get(f"/repos/{repo}/commits/{sha}") is None:
        return probs + [f"{repo}@{sha[:7]} not found (missing commit, or the token cannot read the repo)"]
    agents = get(f"/repos/{repo}/contents/{base}AGENTS.md?ref={sha}")
    if agents is None:
        probs.append(f"{base}AGENTS.md missing")
    else:
        probs += harness_problems("AGENTS.md", base64.b64decode(agents["content"]).decode())
    tree = get(f"/repos/{repo}/git/trees/{sha}?recursive=1") or {}
    probs += harness_dir_problems(base, [t["path"] for t in tree.get("tree", [])])
    mine = {t["path"][len(base):]: t["sha"] for t in tree.get("tree", [])
            if t.get("type") == "blob" and t["path"].startswith(base) and t.get("size", 0) < 200_000}
    texts = {rel: blob_text(repo, b) for rel, b in mine.items() if scanned(rel) or rel.startswith("skills/")}
    probs += harness_name_problems(name, texts) + secret_problems(texts) + cli_problems(texts)
    entries = get(f"/repos/{repo}/contents/{base}skills?ref={sha}") or []
    dirs = [e["name"] for e in entries if e.get("type") == "dir"]
    if not dirs:
        probs.append(f"{repo}@{sha[:7]} has no {base}skills/<name>/ directories")
    for d in dirs:
        f = get(f"/repos/{repo}/contents/{base}skills/{d}/SKILL.md?ref={sha}")
        if f is None:
            probs.append(f"{base}skills/{d}/SKILL.md missing")
        else:
            text = base64.b64decode(f["content"]).decode()
            probs += skill_problems(d, text) + harness_problems(f"skills/{d}/SKILL.md", text)
    return probs


def main(path):
    with open(path) as f:
        plugins = json.load(f).get("plugins", [])
    seen, failed = set(), False
    for p in plugins:
        probs = check_plugin(p, seen)
        print(("FAIL " if probs else "ok   ") + p.get("name", "?"))
        for pr in probs:
            print("     - " + pr)
        failed |= bool(probs)
    return 1 if failed else 0


def selftest():
    good = "---\nname: ci-debug\ndescription: Triage a failed run\n---\nbody"
    assert skill_problems("ci-debug", good) == []
    assert len(skill_problems("other", good)) == 1
    assert len(skill_problems("x", "no frontmatter")) == 2
    assert len(skill_problems("ci-debug", good + "x" * MAX_BODY_BYTES)) == 1
    assert len(skill_problems("ci-debug", good + "\n" * (MAX_BODY_LINES + 1))) == 1
    assert frontmatter("---\nname: a\ndescription: |\n  long\n---")["name"] == "a"
    here = {"source": "git-subdir", "url": f"https://github.com/{THIS_REPO}.git", "path": "agents/code/x"}
    assert layout_problems({"name": "x", "category": "code", "source": here}) == []
    assert len(layout_problems({"name": "x", "category": "team", "source": here})) == 1
    assert len(layout_problems({"name": "x", "source": here})) == 1
    assert layout_problems({"name": "x", "source": {"source": "github", "repo": "o/x"}}) == []
    assert harness_problems("AGENTS.md", "Run the command and read the file.") == []
    assert len(harness_problems("AGENTS.md", "Use the SendMessage tool, then read CLAUDE.md")) == 2
    assert harness_problems("x", "cursor pagination; a Bash script") == []
    assert len(harness_dir_problems("agents/a/", ["agents/a/.claude/skills/x", "agents/b/.pi/y"])) == 1
    assert harness_dir_problems("agents/a/", ["agents/a/skills/x/SKILL.md"]) == []
    f = {"AGENTS.md": "Message with pengupool send.", "skills/a/SKILL.md": "Run the command."}
    assert harness_name_problems("x", f) == []
    assert len(harness_name_problems("x", {**f, "README.md": "Install with pi install ./"})) == 1
    assert harness_name_problems("x", {**f, "logs/x.md": "pi", "tests/t.py": "Pi", "addons/pi/README.md": "pi"}) == []
    g = {"skills/review-codex/SKILL.md": "Codex runs it.", "AGENTS.md": "Optional: `review-codex` (Codex)."}
    assert harness_name_problems("x", g) == []
    assert len(harness_name_problems("x", {**g, "scripts/run.sh": "codex exec"})) == 1
    assert harness_name_problems("git-ci-agent", {"scripts/ci_triage.sh": "pi -p"}) == []
    assert harness_name_problems("x", {"README.md": "an API, a pip install, a pipeline"}) == []
    assert secret_problems({"AGENTS.md": "export TOKEN=<token>", "skills/a/SKILL.md": "api_key: <key>"}) == []
    assert len(secret_problems({"skills/a/references/x.md": "password = hunter2hunter2hunter2"})) == 1
    assert secret_problems({"tests/t.py": "AKIA" + "A" * 16}) == []
    assert len(harness_dir_problems("agents/a/", ["agents/a/CLAUDE.md", "agents/a/skills/x/GEMINI.md"])) == 2
    ok = {"AGENTS.md": 'Run `pengupool search "x"`, `pengupool send --to a "b"`, `pengupool team request add`.'}
    assert cli_problems(ok) == []
    assert cli_problems({"logs/x.md": "pengupool ctl describe"}) == []
    bad = {"AGENTS.md": "`pengupool memory propose --kind fact`", "skills/a/SKILL.md": "x\npengupool ctl tree"}
    assert [p.split(":")[:2] for p in cli_problems(bad)] == [["AGENTS.md", "1"], ["skills/a/SKILL.md", "2"]]
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ".claude-plugin/marketplace.json"))

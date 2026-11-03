#!/usr/bin/env python3
"""Check the helper catalog (.pengupool/catalog.json) against the repositories it pins.

The catalog is a PenguPool-only file: {name?, description?, agents: [{name, repo, sha, path?, ...}]}.
.claude-plugin/marketplace.json is kept for installs that still read it; both files must describe the
same helpers with the same pins, and --fix rewrites a stale pin in both. A pin is stale when it is not the
last commit that touched the helper's folder (a pull request's own changed folders are exempt: they are
re-pinned after the squash merge).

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
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

API = "https://api.github.com"
CATALOG = ".pengupool/catalog.json"
MARKETPLACE = ".claude-plugin/marketplace.json"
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


def plugin_to_agent(p):
    """A marketplace.json plugin as a catalog.json agent (the mapping PenguPool documents)."""
    src = p.get("source") or {}
    a = {"name": p.get("name"), "description": p.get("description"), "group": p.get("category"),
         "capabilities": p.get("keywords")}
    if src.get("source") == "github":
        a["repo"] = f"https://github.com/{src.get('repo', '')}.git"
    else:
        a["repo"], a["path"] = src.get("url"), src.get("path")
    a["ref"], a["sha"] = src.get("ref"), src.get("sha")
    a = {k: v for k, v in a.items() if v is not None}
    if "credits" in p:
        a["credits"] = p["credits"]
    return a


def agent_to_plugin(a):
    """A catalog.json agent as the plugin shape check_plugin reads."""
    m = re.match(r"^https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?$", a.get("repo", ""))
    if a.get("path") is None and m:
        src = {"source": "github", "repo": m.group(1)}
    else:
        src = {"source": "git-subdir", "url": a.get("repo", ""), "path": a.get("path", "")}
    src.update({k: a[k] for k in ("ref", "sha") if k in a})
    plugin = {"name": a.get("name"), "description": a.get("description"), "category": a.get("group"),
              "keywords": a.get("capabilities"), "source": src}
    if "credits" in a:
        plugin["credits"] = a["credits"]
    return plugin


def credits_problems(credits):
    """Optional `credits`: the public repos a helper was distilled from, shown to people, never loaded
    into an agent's context. A non-empty list of {name, url}, url an https link."""
    if not (isinstance(credits, list) and credits):
        return ["credits must be a non-empty list of {name, url}"]
    probs = []
    for c in credits:
        if not (isinstance(c, dict) and set(c) == {"name", "url"} and isinstance(c["name"], str)
                and c["name"].strip() and isinstance(c["url"], str) and re.fullmatch(r"https://[^\s/]+\S*", c["url"])):
            probs.append(f"credits entry {c!r} must be {{name, url}}: a non-empty name and an https url")
    return probs


def catalog_problems(doc):
    """The format PenguPool reads: {name?, description?, agents: [{name, repo, sha, ...}]}."""
    if not isinstance(doc, dict) or not isinstance(doc.get("agents"), list):
        return ["catalog must be an object with an `agents` list"]
    probs, seen = [], set()
    for i, a in enumerate(doc["agents"]):
        where = f"agents[{i}]"
        if not isinstance(a, dict):
            probs.append(f"{where}: must be an object")
            continue
        name = a.get("name")
        if not isinstance(name, str) or not name.strip():
            probs.append(f"{where}: name is required")
            continue
        where = f"{name}"
        if name.lower() in seen:
            probs.append(f"{where}: duplicate name (names are unique, case-insensitive)")
        seen.add(name.lower())
        if not (isinstance(a.get("repo"), str) and a["repo"].startswith("https://")):
            probs.append(f"{where}: repo is required, a https Git URL")
        if not (isinstance(a.get("sha"), str) and SHA.match(a["sha"])):
            probs.append(f"{where}: sha is required, 40 hex characters (an entry without one is skipped)")
        path = a.get("path")
        if path is not None and (not isinstance(path, str) or path.startswith("/")
                                 or {".", ".."} & set(path.split("/"))):
            probs.append(f"{where}: path must be a folder inside the repo, with no '.' or '..'")
        caps = a.get("capabilities")
        if caps is not None and not (isinstance(caps, list) and all(isinstance(c, str) for c in caps)):
            probs.append(f"{where}: capabilities must be a list of strings")
        if "credits" in a:
            probs += [f"{where}: {m}" for m in credits_problems(a["credits"])]
    return probs


def agreement_problems(agents, plugins):
    """The two catalog files must describe the same helpers with the same pins."""
    mine = {a.get("name", "").lower(): a for a in agents}
    theirs = {p.get("name", "").lower(): plugin_to_agent(p) for p in plugins}
    probs = [f"{n}: in only one catalog file" for n in sorted(set(mine) ^ set(theirs))]
    for n in sorted(set(mine) & set(theirs)):
        diff = sorted(k for k in set(mine[n]) | set(theirs[n]) if mine[n].get(k, ...) != theirs[n].get(k, ...))
        if diff:
            probs.append(f"{n}: the catalog files disagree on {', '.join(diff)}")
    return probs


def git_out(*args, cwd=None):
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    return r.stdout.strip() if r.returncode == 0 else None


def stale_pins(agents, changed=(), cwd=None):
    """[(name, pin, want)] for helpers of this repository whose pin is not the last commit that
    touched their folder. A folder the pull request itself changes is exempt: its pin moves after
    the squash merge, in a re-pin PR."""
    out = []
    for a in agents:
        path, repo = (a.get("path") or "").strip("/"), a.get("repo", "")
        if not path or not re.match(r"^https://github\.com/" + re.escape(THIS_REPO) + r"(\.git)?$", repo):
            continue
        if any(c == path or c.startswith(path + "/") for c in changed):
            continue
        want = git_out("log", "-1", "--format=%H", "--", path, cwd=cwd)
        if want and want != a.get("sha"):
            out.append((a["name"], a.get("sha", ""), want))
    return out


def stale_messages(stale):
    return [f"{n}: stale pin {pin[:7]}; the last commit on main touching its folder is {want[:7]}; "
            f"pin {want} (run `python3 scripts/check_catalog.py --fix`)" for n, pin, want in stale]


def dump(doc):
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def fix_pins(stale, catalog_path, marketplace_path):
    """Rewrite the stale pins in both catalog files; nothing else changes."""
    want = {n.lower(): w for n, _, w in stale}
    for path, key in ((catalog_path, "agents"), (marketplace_path, "plugins")):
        if not path or not os.path.exists(path):
            continue
        with open(path) as f:
            doc = json.load(f)
        for e in doc[key]:
            if e.get("name", "").lower() in want:
                (e if key == "agents" else e["source"])["sha"] = want[e["name"].lower()]
        with open(path, "w") as f:
            f.write(dump(doc))


def repin_title(stale):
    shas = {w for _, _, w in stale}
    names = ", ".join(n for n, _, _ in stale)
    return f"Re-pin {names} to {next(iter(shas))[:7]}" if len(shas) == 1 else f"Re-pin {names} to their latest commits"


def main(argv):
    ap = argparse.ArgumentParser(description="Check the helper catalog against the repositories it pins.")
    ap.add_argument("--catalog", default=CATALOG)
    ap.add_argument("--marketplace", default=MARKETPLACE, help="kept in step with the catalog until it is removed")
    ap.add_argument("--base", help="a pull request's base ref: folders changed since it are exempt from the staleness check")
    ap.add_argument("--fix", action="store_true", help="rewrite stale pins in both catalog files, then stop")
    args = ap.parse_args(argv)
    with open(args.catalog) as f:
        doc = json.load(f)
    market = args.marketplace if os.path.exists(args.marketplace) else None
    changed = []
    if args.base and not args.fix:
        changed = (git_out("diff", "--name-only", f"{args.base}...HEAD") or "").splitlines()
    if args.fix:
        stale = stale_pins(doc.get("agents", []))
        fix_pins(stale, args.catalog, market)
        for n, pin, want in stale:
            print(f"fixed {n}: {pin[:7]} -> {want[:7]}")
        print(repin_title(stale) if stale else "nothing to fix: every pin is current")
        return 0
    probs = {"catalog": catalog_problems(doc)}
    agents = doc.get("agents", []) if isinstance(doc.get("agents"), list) else []
    if market:
        with open(market) as f:
            probs["catalog files"] = agreement_problems(agents, json.load(f).get("plugins", []))
    if git_out("rev-parse", "--is-shallow-repository") == "true":
        probs["pins"] = ["the staleness check needs the full history (checkout with fetch-depth: 0)"]
    else:
        probs["pins"] = stale_messages(stale_pins(agents, changed))
    failed = False
    for title, ps in probs.items():
        for pr in ps:
            print(f"FAIL {title}: {pr}")
            failed = True
    seen = set()
    for a in agents:
        ps = check_plugin(agent_to_plugin(a), seen) if isinstance(a, dict) and a.get("name") else []
        print(("FAIL " if ps else "ok   ") + str((a or {}).get("name", "?") if isinstance(a, dict) else "?"))
        for pr in ps:
            print("     - " + pr)
        failed |= bool(ps)
    return 1 if failed else 0


def catalog_selftest():
    ok = {"agents": [{"name": "a", "repo": "https://github.com/o/r.git", "sha": "a" * 40, "path": "agents/code/a"}]}
    assert catalog_problems(ok) == []
    assert catalog_problems({"agents": []}) == []
    assert len(catalog_problems([])) == 1 and len(catalog_problems({"plugins": []})) == 1
    bad = {"agents": [{"name": "A", "repo": "https://x/y.git", "sha": "a" * 40},
                      {"name": "a", "repo": "git@x:y", "sha": "abc", "path": "../x", "capabilities": "no"}, {"repo": "r"}]}
    assert len(catalog_problems(bad)) == 6
    plug = {"name": "a", "description": "d", "category": "code", "keywords": ["k"], "strict": False,
            "source": {"source": "git-subdir", "url": "https://github.com/o/r.git", "path": "agents/code/a",
                       "ref": "main", "sha": "a" * 40}}
    agent = plugin_to_agent(plug)
    assert agent == {"name": "a", "description": "d", "group": "code", "capabilities": ["k"],
                     "repo": "https://github.com/o/r.git", "path": "agents/code/a", "ref": "main", "sha": "a" * 40}
    assert agent_to_plugin(agent)["source"] == plug["source"] and agreement_problems([agent], [plug]) == []
    cred = [{"name": "o/src", "url": "https://github.com/o/src"}]
    assert catalog_problems({"agents": [{**ok["agents"][0], "credits": cred}]}) == []
    for badc in ([], [{"name": "o/src"}], [{"name": "", "url": "https://x"}], [{"name": "n", "url": "http://x"}],
                 [{"name": "n", "url": "https://x", "extra": 1}], "o/src", None,
                 [{"name": "n", "url": "https://github.com/o/r\n"}], [{"name": "n", "url": "https:///x"}]):
        assert len(catalog_problems({"agents": [{**ok["agents"][0], "credits": badc}]})) == 1, badc
    assert plugin_to_agent({**plug, "credits": cred})["credits"] == cred
    assert agent_to_plugin({**agent, "credits": cred})["credits"] == cred
    assert agreement_problems([{**agent, "credits": cred}], [plug]) == ["a: the catalog files disagree on credits"]
    assert agreement_problems([agent], [{**plug, "credits": None}]) == ["a: the catalog files disagree on credits"]
    assert agent_to_plugin({"name": "g", "repo": "https://github.com/o/g.git", "sha": "b" * 40})["source"]["source"] == "github"
    other = {**plug, "source": {**plug["source"], "sha": "b" * 40}}
    assert agreement_problems([agent], [other]) == ["a: the catalog files disagree on sha"]
    assert agreement_problems([agent], []) == ["a: in only one catalog file"]
    with tempfile.TemporaryDirectory() as d:
        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=d, check=True,
                           capture_output=True)

        def commit(path, text):
            os.makedirs(os.path.join(d, os.path.dirname(path)), exist_ok=True)
            with open(os.path.join(d, path), "w") as f:
                f.write(text)
            git("add", "-A")
            git("commit", "-q", "-m", path)
            return git_out("rev-parse", "HEAD", cwd=d)
        git("init", "-q")
        a1 = commit("agents/code/a/AGENTS.md", "1")
        b1 = commit("agents/code/b/AGENTS.md", "1")
        a2 = commit("agents/code/a/AGENTS.md", "2")
        commit("README.md", "unrelated")  # a commit outside every folder never makes a pin stale
        repo = f"https://github.com/{THIS_REPO}.git"
        cat = [{"name": "a", "repo": repo, "path": "agents/code/a", "sha": a1},
               {"name": "b", "repo": repo, "path": "agents/code/b", "sha": b1},
               {"name": "ext", "repo": "https://github.com/o/r.git", "path": "x", "sha": "c" * 40}]
        assert stale_pins(cat, cwd=d) == [("a", a1, a2)]  # a moved on; b is current; others are not checked
        assert stale_pins(cat, changed=["agents/code/a/AGENTS.md"], cwd=d) == []  # exempt: this PR changes a
        assert stale_pins(cat, changed=["agents/code/ab/x"], cwd=d) == [("a", a1, a2)]  # a prefix is not a folder
        assert stale_pins([{**cat[0], "sha": a2}, cat[1]], cwd=d) == []
        msg = stale_messages(stale_pins(cat, cwd=d))
        assert len(msg) == 1 and "a: stale pin" in msg[0] and a2 in msg[0]
        cpath, mpath = os.path.join(d, "catalog.json"), os.path.join(d, "market.json")
        plugs = [{**plug, "name": n, "source": {**plug["source"], "url": repo, "path": f"agents/code/{n}", "sha": s}}
                 for n, s in (("a", a1), ("b", b1))]
        both = [plugin_to_agent(x) for x in plugs]
        assert agreement_problems(both, plugs) == []
        with open(cpath, "w") as f:
            f.write(dump({"agents": both}))
        with open(mpath, "w") as f:
            f.write(dump({"plugins": plugs}))
        fix_pins(stale_pins(both, cwd=d), cpath, mpath)
        with open(cpath) as f:
            fixed = json.load(f)["agents"]
        with open(mpath) as f:
            fixed_m = json.load(f)["plugins"]
        assert [x["sha"] for x in fixed] == [a2, b1] and [x["source"]["sha"] for x in fixed_m] == [a2, b1]
        assert agreement_problems(fixed, fixed_m) == [] and stale_pins(fixed, cwd=d) == []
        assert repin_title([("a", a1, a2)]) == f"Re-pin a to {a2[:7]}"
        assert repin_title([("a", a1, a2), ("b", b1, "d" * 40)]) == "Re-pin a, b to their latest commits"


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
    catalog_selftest()
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        sys.exit(main(sys.argv[1:]))

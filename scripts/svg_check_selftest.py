#!/usr/bin/env python3
"""Self-test for the shared SVG draft check (scripts/svg_check.py copies).

Fails if a known overlap, a known contrast failure or SMIL gets through, and if
the two per-helper copies drift apart. Run: python3 scripts/svg_check_selftest.py
"""
import importlib.util
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPIES = [
    os.path.join(ROOT, "agents/apps/frontend-ui-agent/skills/pengupool-ui-design/scripts/svg_check.py"),
    os.path.join(ROOT, "agents/apps/motion-video-agent/skills/motion-video/scripts/svg_check.py"),
]

BAD = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="a" x="10" y="10" width="120" height="60" fill="#0d9488"/>
<rect id="b" x="80" y="40" width="120" height="60" fill="#e5e7eb"/>
<text id="label" x="20" y="45" font-size="14" fill="#ffffff">fails aa</text>
<animate attributeName="opacity" values="0;1" dur="1s"/>
</svg>"""

GOOD = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="a" x="10" y="10" width="120" height="60" fill="#ffffff"/>
<rect id="b" x="200" y="10" width="120" height="60" fill="#e5e7eb"/>
<text id="label" x="20" y="45" font-size="14" fill="#000000">clean</text>
</svg>"""


def load(path):
    spec = importlib.util.spec_from_file_location("svg_check_%d" % abs(hash(path)), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write(text):
    fd, path = tempfile.mkstemp(suffix=".svg")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    return path


def main():
    assert open(COPIES[0], "rb").read() == open(COPIES[1], "rb").read(), \
        "the two svg_check.py copies differ; keep them byte-identical"

    check = load(COPIES[0]).check
    bad = check(write(BAD))
    good = check(write(GOOD))
    blob = "\n".join(bad)
    assert any("overlap" in p for p in bad), "known overlap not caught: %s" % blob
    assert any("contrast" in p for p in bad), "known contrast failure not caught: %s" % blob
    assert any("SMIL" in p for p in bad), "SMIL not caught: %s" % blob
    assert not any("overlap" in p or "contrast" in p or "SMIL" in p for p in good), \
        "clean fixture wrongly flagged: %s" % "\\n".join(good)
    print("ok: self-test caught %d known problems in the bad draft, clean draft passed" % len(bad))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Self-test for the shared SVG draft check (scripts/svg_check.py copies).

Fails if a known overlap, contrast failure, text overflow, video safe-area
violation, unresolved colour or SMIL gets through, and if the two per-helper
copies drift apart. Run: python3 scripts/svg_check_selftest.py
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
<animateMotion dur="1s" path="M0,0 L10,0"/>
</svg>"""

OVERFLOW = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<text id="long" x="20" y="100" font-size="16" fill="#000000">%s</text>
</svg>""" % ("a line far too long for the frame " * 3)

VIDEO = """<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844">
<rect id="edge" x="10" y="300" width="100" height="100" fill="#e5e7eb"/>
<text id="mid" x="195" y="422" font-size="16" fill="#000000" text-anchor="middle">ok</text>
</svg>"""

VAR = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="bg" x="0" y="0" width="400" height="200" fill="var(--panel)"/>
</svg>"""

UNRESOLVED = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="bg" x="0" y="0" width="400" height="200" fill="#ffffff"/>
<text id="t" x="20" y="40" font-size="14" fill="whitesmoke">named</text>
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
    assert any("overlap" in p for p in bad), "known overlap not caught: %s" % bad
    assert any("contrast" in p for p in bad), "known contrast failure not caught: %s" % bad
    assert any("SMIL" in p for p in bad), "animateMotion not caught: %s" % bad

    over = check(write(OVERFLOW))
    assert any("text overflow" in p for p in over), "text overflow not caught: %s" % over

    video = check(write(VIDEO), video=True)
    assert any("safe area" in p for p in video), "--video safe area not caught: %s" % video
    assert not any("safe area" in p for p in check(write(VIDEO), video=False)), \
        "safe area checked without --video"

    assert any("var()" in p for p in check(write(VAR))), "var() fill not caught"
    assert any("contrast unchecked" in p for p in check(write(UNRESOLVED))), \
        "unresolved colour was assumed black instead of reported"

    good = check(write(GOOD))
    assert not any(k in p for p in good for k in
                   ("overlap", "contrast", "SMIL", "overflow", "safe area")), \
        "clean fixture wrongly flagged: %s" % good
    print("ok: self-test caught the known overlap, contrast, overflow, safe-area, var() and SMIL "
          "problems; clean draft passed")


if __name__ == "__main__":
    main()

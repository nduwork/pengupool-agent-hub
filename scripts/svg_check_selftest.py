#!/usr/bin/env python3
"""Self-test for the shared SVG draft check (scripts/svg_check.py copies).

Fails if a known overlap, contrast failure, text overflow, video safe-area
violation, unresolved colour or SMIL gets through, and if the two per-helper
copies drift apart. Run: python3 scripts/svg_check_selftest.py
"""
import importlib.util
import os
import shutil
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

INLINE = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="bg" x="0" y="0" width="400" height="200" fill="#ffffff"/>
<text id="ok" x="20" y="45" font-size="14" fill="#000000">readable inline pair</text>
</svg>"""

STYLERULE = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<style>text{fill:#fefefe}</style>
<text id="s" x="20" y="45" font-size="14" fill="#111111">rule beats attribute</text>
</svg>"""

GROUPFILL = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<g fill="#9a9a9a"><rect id="r" x="10" y="10" width="200" height="100" fill="#ffffff"/>
<text id="g" x="20" y="50" font-size="14">inherits the group</text></g>
</svg>"""

BOXOVER = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="box" x="10" y="10" width="60" height="40" fill="#ffffff"/>
<text id="bt" x="15" y="30" font-size="16" fill="#000000">overflowing label</text>
</svg>"""

MIDDLE = """<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844">
<text id="top" x="195" y="80" font-size="12" fill="#000000" text-anchor="middle">top band</text>
</svg>"""

LARGE = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect x="0" y="0" width="400" height="200" fill="#ffffff"/>
<text id="t18" x="10" y="40" font-size="18" fill="#0d9488">normal 18px</text>
<text id="t19" x="10" y="80" font-size="19" font-weight="bold" fill="#0d9488">bold 19px</text>
</svg>"""

MASK = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="m" x="10" y="10" width="100" height="100" fill="#ffffff" mask="url(#nope)"/>
</svg>"""

STROKE = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
<rect id="box" x="10" y="10" width="300" height="100" fill="none" stroke="#000000"/>
<text id="st" x="20" y="50" font-size="14" fill="#000000">on a stroked box</text>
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
    assert any("runs past the frame" in p for p in over), "frame overflow not caught: %s" % over
    boxover = check(write(BOXOVER))
    assert any("runs past #box" in p for p in boxover), "box overflow not caught: %s" % boxover

    inline = check(write(INLINE))
    assert not any("contrast" in p for p in inline), "inline readable pair wrongly flagged: %s" % inline
    rule = check(write(STYLERULE))
    assert any("stylesheet fill rule" in p for p in rule), \
        "stylesheet fill rule not reported: %s" % rule
    group = check(write(GROUPFILL))
    assert any("put fill on the element itself" in p for p in group), \
        "fill on a container not reported: %s" % group

    video = check(write(VIDEO), video=True)
    assert any("safe area" in p for p in video), "--video safe area not caught: %s" % video
    assert not any("safe area" in p for p in check(write(VIDEO), video=False)), \
        "safe area checked without --video"
    middle = check(write(MIDDLE), video=True)
    assert any("middle 75%" in p for p in middle), "portrait middle-75%% not caught: %s" % middle

    large = check(write(LARGE))
    assert any("contrast" in p and "#t18" in p for p in large), \
        "18px normal text wrongly treated as large: %s" % large
    assert not any("contrast" in p and "#t19" in p for p in large), \
        "bold 19px text wrongly treated as normal: %s" % large

    if shutil.which("resvg"):  # a missing resvg is itself reported; only warn-rule needs the binary
        masked = check(write(MASK))
        assert any("resvg warning" in p for p in masked), "resvg stderr not turned into a problem: %s" % masked

    assert any("var()" in p for p in check(write(VAR))), "var() fill not caught"
    assert any("background 'none'" in p for p in check(write(STROKE))), \
        "fill=none background passed silently"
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

#!/usr/bin/env python3
"""Self-test for the shared SVG draft check (scripts/svg_check.py copies).

Every fixture below is a known failure (or a clean control). The test fails if a
check is removed: pixel contrast, not-visible text, text size, overflow, safe
area, SMIL, var(), resvg stderr, or drift between the two copies.
Run: python3 scripts/svg_check_selftest.py
"""
import importlib.util
import os
import shutil
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPIES = [
    os.path.join(ROOT, "agents/apps/frontend-ui-agent/skills/pengupool-ui-design/scripts/svg_check.py"),
    os.path.join(ROOT, "agents/apps/motion-video-agent/skills/motion-video/scripts/svg_check.py"),
]


def svg(body, w=400, h=200):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d">%s</svg>' % (w, h, w, h, body))


WHITE = '<rect x="0" y="0" width="400" height="200" fill="#ffffff"/>'

BAD = svg(
    '<rect id="a" x="10" y="10" width="120" height="60" fill="#0d9488"/>'
    '<rect id="b" x="80" y="40" width="120" height="60" fill="#e5e7eb"/>'
    '<text id="label" x="20" y="45" font-size="14" fill="#ffffff">fails aa</text>'
    '<animateMotion dur="1s" path="M0,0 L10,0"/>')
OVERFLOW = svg('<text id="long" x="20" y="100" font-size="16" fill="#000000">%s</text>'
               % ("a line far too long for the frame " * 3))
BOXOVER = svg('<rect id="box" x="10" y="10" width="60" height="40" fill="#ffffff"/>'
              '<text id="bt" x="15" y="30" font-size="16" fill="#000000">overflowing label</text>')
VIDEO = ('<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844">'
         '<rect id="edge" x="10" y="300" width="100" height="100" fill="#e5e7eb"/>'
         '<text id="mid" x="195" y="422" font-size="16" fill="#000000" text-anchor="middle">ok</text></svg>')
MIDDLE = ('<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844">'
          '<text id="top" x="195" y="80" font-size="12" fill="#000000" text-anchor="middle">top band</text></svg>')
LARGE = svg(WHITE + '<text id="t18" x="10" y="40" font-size="18" fill="#0d9488">normal 18px</text>'
            '<text id="t19" x="10" y="80" font-size="19" font-weight="bold" fill="#0d9488">bold 19px</text>')
VAR = svg('<rect x="0" y="0" width="400" height="200" fill="var(--panel)"/>')
MASK = svg('<rect id="m" x="10" y="10" width="100" height="100" fill="#ffffff" mask="url(#nope)"/>')

STYLEFILL = svg(WHITE + '<text id="s" x="20" y="60" font-size="20" fill="#111111" '
                'style="fill:#fefefe">style beats attribute</text>')
ALPHA0 = svg(WHITE + '<text id="a" x="20" y="60" font-size="20" fill="#000000" '
             'fill-opacity="0">invisible</text>')
PATHBG = svg('<path d="M0 0 H400 V200 H0 Z" fill="#111111"/>'
             '<text id="p" x="20" y="60" font-size="20" fill="#111111">same as path</text>')
TSPAN = svg(WHITE + '<text id="ts" x="20" y="60" font-size="20" fill="#111111">'
            '<tspan fill="#fefefe">pale tspan</tspan></text>')
STROKE = svg(WHITE + '<text id="st" x="20" y="60" font-size="20" fill="none" '
             'stroke="#fefefe">stroked</text>')
HIDDEN = svg('<text id="h" x="20" y="60" font-size="20" fill="#111111">under a rect</text>'
             '<rect x="0" y="0" width="400" height="200" fill="#111111"/>')
SIZERULE = svg('<style>.h{font-size:48px}</style>' + WHITE +
               '<text class="h" id="sr" x="380" y="100" fill="#000000">'
               'this caption is long and will run off the frame</text>')
DEFAULT16 = svg(WHITE + '<text id="d" x="20" y="100" fill="#000000">'
                'this default-size caption is long enough to run past the frame edge</text>')
SANE = svg(WHITE + '<style>.ok{fill:#000000}</style>'
           '<text class="ok" id="ok" x="20" y="60" font-size="16">style fills are fine now</text>')
GOOD = svg('<rect id="a" x="10" y="10" width="120" height="60" fill="#ffffff"/>'
           '<rect id="b" x="200" y="10" width="120" height="60" fill="#e5e7eb"/>'
           '<text id="label" x="20" y="45" font-size="14" fill="#000000">clean</text>')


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

    def problems(text, video=False):
        return check(write(text), video=video)

    bad = problems(BAD)
    assert any("overlap" in p for p in bad), "known overlap not caught: %s" % bad
    assert any("contrast" in p for p in bad), "known contrast failure not caught: %s" % bad
    assert any("SMIL" in p for p in bad), "SMIL not caught: %s" % bad

    assert any("runs past the frame" in p for p in problems(OVERFLOW)), "frame overflow not caught"
    assert any("runs past #box" in p for p in problems(BOXOVER)), "box overflow not caught"

    assert any("safe area" in p for p in problems(VIDEO, video=True)), "--video safe area not caught"
    assert not any("safe area" in p for p in problems(VIDEO, video=False)), "safe area without --video"
    assert any("middle 75%" in p for p in problems(MIDDLE, video=True)), "portrait middle-75%% not caught"

    large = problems(LARGE)
    assert any("contrast" in p and "#t18" in p for p in large), "18px normal treated as large: %s" % large
    assert not any("contrast" in p and "#t19" in p for p in large), "bold 19px treated as normal: %s" % large

    assert any("var()" in p for p in problems(VAR)), "var() fill not caught"
    if shutil.which("resvg"):
        assert any("resvg warning" in p for p in problems(MASK)), "resvg stderr not a problem"

    assert any("contrast" in p for p in problems(STYLEFILL)), "style fill ignored"
    assert any("not visible" in p for p in problems(ALPHA0)), "zero opacity passed"
    assert any("not visible" in p for p in problems(PATHBG)), "same-colour path background passed"
    assert any("contrast" in p for p in problems(TSPAN)), "tspan fill ignored"
    assert any("contrast" in p for p in problems(STROKE)), "stroke-only text ignored"
    assert any("not visible" in p for p in problems(HIDDEN)), "text under a rect passed"
    assert any("overflow" in p for p in problems(SIZERULE)), "font-size from a style rule read as 0"
    assert any("overflow" in p for p in problems(DEFAULT16)), "default font-size read as 0"

    sane = problems(SANE)
    assert not any(k in p for p in sane for k in ("contrast", "not visible", "overflow")), \
        "valid style-filled draft wrongly flagged: %s" % sane
    good = problems(GOOD)
    assert not any(k in p for p in good for k in
                   ("overlap", "contrast", "SMIL", "overflow", "safe area")), \
        "clean fixture wrongly flagged: %s" % good
    print("ok: pixel contrast, not-visible, size, overflow, safe-area, SMIL and var() checks all bite")


if __name__ == "__main__":
    main()

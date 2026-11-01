#!/usr/bin/env python3
"""Self-test for the shared SVG draft check (scripts/svg_check.py copies).

Every fixture below is a known failure (or a clean control), and the unit checks
pin the maths. The test fails if a check is removed: pixel contrast, not-visible
text, tspan/gradient scoring, text size, overflow on every edge, safe area,
SMIL, var(), no-opaque-background, resvg stderr/return/missing, PNG decoding, or
drift between the two copies.

Run: python3 scripts/svg_check_selftest.py
"""
import importlib.util
import os
import shutil
import struct
import tempfile
import types
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPIES = [
    os.path.join(ROOT, "agents/apps/frontend-ui-agent/skills/pengupool-ui-design/scripts/svg_check.py"),
    os.path.join(ROOT, "agents/apps/motion-video-agent/skills/motion-video/scripts/svg_check.py"),
]
WHITE = '<rect x="0" y="0" width="400" height="200" fill="#ffffff"/>'


def svg(body, w=400, h=200):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d">%s</svg>' % (w, h, w, h, body))


# --- fixtures ---------------------------------------------------------------

BAD = svg(WHITE +
          '<rect id="a" x="10" y="10" width="120" height="60" fill="#0d9488"/>'
          '<rect id="b" x="80" y="40" width="120" height="60" fill="#e5e7eb"/>'
          '<text id="label" x="20" y="45" font-size="14" fill="#ffffff">fails aa</text>'
          '<animateMotion dur="1s" path="M0,0 L10,0"/>')
OVERFLOW = svg(WHITE + '<text id="long" x="20" y="100" font-size="16" fill="#000000">%s</text>'
               % ("a line far too long for the frame " * 3))
BOXOVER = svg(WHITE + '<rect id="box" x="10" y="10" width="60" height="40" fill="#ffffff"/>'
              '<text id="bt" x="15" y="30" font-size="16" fill="#000000">overflowing label</text>')
VIDEO = svg('<rect x="0" y="0" width="390" height="844" fill="#ffffff"/>'
            '<rect id="edge" x="10" y="300" width="100" height="100" fill="#e5e7eb"/>'
            '<text id="mid" x="195" y="422" font-size="16" fill="#000000" text-anchor="middle">ok</text>',
            w=390, h=844)
MIDDLE = svg('<rect x="0" y="0" width="390" height="844" fill="#ffffff"/>'
             '<text id="top" x="195" y="80" font-size="12" fill="#000000" text-anchor="middle">top band</text>',
             w=390, h=844)
LARGE = svg(WHITE + '<text id="t18" x="10" y="40" font-size="18" fill="#0d9488">normal 18px</text>'
            '<text id="t19" x="10" y="80" font-size="19" font-weight="bold" fill="#0d9488">bold 19px</text>')
VAR = svg(WHITE + '<rect x="10" y="10" width="100" height="50" fill="var(--panel)"/>')
MASK = svg(WHITE + '<rect id="m" x="10" y="10" width="100" height="100" fill="#ffffff" mask="url(#nope)"/>')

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

# blocking round 6: one readable part must not rescue an unreadable one
PRICE = svg(WHITE + '<text id="p" x="20" y="80" font-size="16" fill="#111111">$49 '
            '<tspan fill="#cccccc">per month billed yearly</tspan></text>')
GRADIENT = svg('<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="0">'
               '<stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#000000"/>'
               '</linearGradient></defs><rect x="0" y="0" width="400" height="200" fill="url(#g)"/>'
               '<text id="gt" x="10" y="80" font-size="10" fill="#ffffff" textLength="380">'
               'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA</text>')
PALEDOT = svg(WHITE + '<text id="d" x="20" y="80" font-size="16" fill="#fefefe">'
              'Pale words <tspan fill="#000000">.</tspan></text>')
TSPAN_OK = svg(WHITE + '<text id="tk" x="20" y="80" font-size="16" fill="#111111">$49 '
              '<tspan fill="#111111">per month</tspan></text>')

NO_BG = svg('<text id="t" x="20" y="60" font-size="20" fill="#111111">no background rect</text>')
NESTED = svg('<rect id="outer" x="0" y="0" width="400" height="200" fill="#ffffff"/>'
             '<rect id="inner" x="50" y="50" width="100" height="50" fill="#e5e7eb"/>')
EDGE_R = svg(WHITE.replace('width="400" height="200"', 'width="1280" height="720"') +
             '<rect id="r" x="1200" y="300" width="100" height="100" fill="#e5e7eb"/>', 1280, 720)
EDGE_B = svg(WHITE.replace('width="400" height="200"', 'width="1280" height="720"') +
             '<rect id="b" x="600" y="640" width="100" height="100" fill="#e5e7eb"/>', 1280, 720)
EDGE_T = svg(WHITE.replace('width="400" height="200"', 'width="1280" height="720"') +
             '<rect id="t" x="600" y="10" width="100" height="50" fill="#e5e7eb"/>', 1280, 720)
ANCHOR_END = svg(WHITE + '<text id="e" x="390" y="100" font-size="16" fill="#000000" '
                'text-anchor="end">a caption that ends at the right edge</text>')
ANCHOR_MID = svg(WHITE + '<text id="m" x="200" y="100" font-size="16" fill="#000000" '
                'text-anchor="middle">a caption centred in the frame</text>')
TX = svg(WHITE + '<g transform="translate(180,0)">'
         '<rect id="g1" x="10" y="10" width="120" height="60" fill="#e5e7eb"/></g>'
         '<rect id="r2" x="80" y="40" width="120" height="60" fill="#eeeeee"/>')
SMIL_SET = svg(WHITE + '<text id="s" x="20" y="60" font-size="16" fill="#000000">x'
               '<set attributeName="fill" to="#000"/></text>')
SIZE_UNK = svg('<style>.a .b{font-size:48px}</style>' + WHITE +
               '<text class="b" id="su" x="20" y="80" fill="#000000">x</text>')
WEIGHT_UNK = svg('<style>.a .b{font-weight:bold}</style>' + WHITE +
                 '<text class="b" id="wu" x="20" y="80" font-size="16" fill="#000000">x</text>')
ANCHOR_UNK = svg('<style>.a .b{text-anchor:end}</style>' + WHITE +
                 '<text class="b" id="au" x="20" y="80" font-size="16" fill="#000000">x</text>')

GOOD = svg(WHITE + '<rect id="a" x="10" y="10" width="120" height="60" fill="#ffffff"/>'
           '<rect id="b" x="200" y="10" width="120" height="60" fill="#e5e7eb"/>'
           '<text id="label" x="20" y="45" font-size="14" fill="#000000">clean</text>')


# --- helpers ----------------------------------------------------------------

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


def craft_png(w, h, rows):
    raw = b"".join(bytes([f]) + data for f, data in rows)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def main():
    assert open(COPIES[0], "rb").read() == open(COPIES[1], "rb").read(), \
        "the two svg_check.py copies differ; keep them byte-identical"
    mod = load(COPIES[0])
    check = mod.check

    def problems(text, video=False):
        return check(write(text), video=video)

    def has(ps, word):
        return any(word in p for p in ps)

    # maths pinned: mutations of luminance / alpha compositing fail here
    assert abs(mod.contrast((255, 0, 0), (255, 255, 255)) - 3.998) < 0.01, "luminance changed"
    assert abs(mod.contrast((0, 0, 255), (255, 255, 255)) - 8.59) < 0.02, "luminance changed"
    assert mod.pixel(bytes([0, 0, 0, 128]), 4, 0) == (127, 127, 127), "alpha compositing changed"

    bad = problems(BAD)
    assert has(bad, "overlap") and has(bad, "contrast") and has(bad, "SMIL"), "BAD: %s" % bad
    assert has(problems(OVERFLOW), "runs past the frame"), "frame overflow"
    assert has(problems(BOXOVER), "runs past #box"), "box overflow"

    assert has(problems(VIDEO, video=True), "safe area"), "--video safe area"
    assert not has(problems(VIDEO, video=False), "safe area"), "safe area without --video"
    assert has(problems(MIDDLE, video=True), "middle 75%"), "portrait middle 75%%"
    assert has(problems(EDGE_R, video=True), "safe area"), "right safe-area edge"
    assert has(problems(EDGE_B, video=True), "safe area"), "bottom safe-area edge"
    assert has(problems(EDGE_T, video=True), "safe area"), "top safe-area edge"

    large = problems(LARGE)
    assert has(large, "#t18") and has(large, "contrast"), "18px normal treated as large"
    assert not has(large, "#t19"), "bold 19px treated as normal"

    assert has(problems(VAR), "var()"), "var()"
    if shutil.which("resvg"):
        assert has(problems(MASK), "resvg warning"), "resvg stderr"

    # round 5 false-cleans
    assert has(problems(STYLEFILL), "contrast"), "style fill ignored"
    assert has(problems(ALPHA0), "not visible"), "zero opacity"
    assert has(problems(PATHBG), "not visible"), "same-colour path"
    assert has(problems(TSPAN), "contrast"), "tspan fill"
    assert has(problems(STROKE), "contrast"), "stroke-only text"
    assert has(problems(HIDDEN), "not visible"), "text under a rect"
    assert has(problems(SIZERULE), "overflow"), "style font-size"
    assert has(problems(DEFAULT16), "overflow"), "default font-size"
    assert not has(problems(SANE), "contrast"), "valid style fill"

    # blocking round 6: a readable part must not rescue the text
    assert has(problems(PRICE), "contrast"), "pale tspan rescued by the price"
    assert has(problems(GRADIENT), "contrast"), "gradient rescued by the dark half"
    assert has(problems(PALEDOT), "contrast"), "pale words rescued by the dot"
    assert not has(problems(TSPAN_OK), "contrast"), "uniform tspan wrongly flagged"

    # should-fix round 6
    assert has(problems(NO_BG), "no opaque background"), "translucent background"
    assert not has(problems(NESTED), "overlap"), "nested rect flagged as overlap"
    assert not has(problems(ANCHOR_END), "overflow"), "anchor=end ignored"
    assert not has(problems(ANCHOR_MID), "overflow"), "anchor=middle ignored"
    assert has(problems(TX), "overlap"), "translate ignored"
    assert has(problems(SMIL_SET), "SMIL"), "<set> not caught"
    assert has(problems(SIZE_UNK), "font size unknown"), "size unknown not reported"
    assert has(problems(WEIGHT_UNK), "font weight unknown"), "weight unknown not reported"
    assert has(problems(ANCHOR_UNK), "text anchor unknown"), "anchor unknown not reported"

    # PNG filter 3 (Average): decode must reconstruct the raw pixels
    png = craft_png(1, 2, [(0, bytes([100, 150, 200, 255])), (3, bytes([0, 241, 226, 128]))])
    path = tempfile.mkstemp(suffix=".png")[1]
    open(path, "wb").write(png)
    w, h, ch, raw = mod.decode_png(path)
    assert (w, h, ch) == (1, 2, 4) and mod.pixel(raw, ch, 0) == (100, 150, 200) \
        and mod.pixel(raw, ch, 1) == (50, 60, 70), "PNG Average filter"

    # resvg failure / absence branches
    orig_render = mod.render
    mod.render = lambda p: (p, types.SimpleNamespace(returncode=1, stderr="boom"))
    try:
        assert has(problems(GOOD), "resvg failed"), "resvg return code ignored"
    finally:
        mod.render = orig_render
    orig_which = mod.shutil.which
    mod.shutil.which = lambda _: None
    try:
        assert has(problems(GOOD), "resvg not found"), "resvg-missing branch"
    finally:
        mod.shutil.which = orig_which

    good = problems(GOOD)
    assert not any(k in p for p in good for k in
                   ("overlap", "contrast", "SMIL", "overflow", "safe area", "opaque")), \
        "clean fixture wrongly flagged: %s" % good
    print("ok: contrast/tspan/gradient, not-visible, size, overflow, safe-area, SMIL, var(), "
          "opaque, resvg and PNG checks all bite")


if __name__ == "__main__":
    main()

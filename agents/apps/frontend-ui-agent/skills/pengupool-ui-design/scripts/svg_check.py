#!/usr/bin/env python3
"""Check a hand-written SVG draft before showing it to the owner for review.

SVG has no layout engine: boxes collide and text overruns silently, and a draft
palette can fail WCAG AA without anyone noticing. This renders the draft with
resvg (deterministic) and checks the source:

  - resvg exits 0 and prints nothing on stderr (it falls back to black on any
    value it cannot parse, so a warning means the review PNG is not your draft)
  - no fill uses var(); resvg cannot resolve it or :root, so drafts carry literal
    hex copied from index.css with the token name beside it (data-token="--x")
  - no two labelled rects partially overlap (nesting is fine)
  - no text overruns the box it sits in, or the frame when it has no box
  - every text/background pair meets AA contrast (4.5:1, or 3:1 for large text:
    24 px, or 18.66 px when bold); an unresolved colour is reported, never
    assumed black
  - --video: nothing labelled within 60 px of an edge; for portrait, key text
    stays in the middle 75 % vertically
  - no SMIL (animate/animateTransform/animateMotion/animateColor/set): static
    checkers ignore it and render.mjs seeks CSS/Web Animations

Drafts set fill inline (literal hex, data-token beside it); a `<style>` block is
for fonts and layout only. The checker trusts an inline fill; it resolves a
stylesheet rule only when its selector is simple (`.x`, `#x`, `tag`), and
reports `contrast unchecked` when a combinator or compound rule (`h1 .label`,
`rect.panel`) could touch the element. Group `transform="translate(...)"`
offsets are honoured.

Usage: python3 scripts/svg_check.py draft.svg [--video]
Exit 0 clean; exit 1 with one line per problem.

A byte-identical copy lives in motion-video-agent's skill scripts directory;
the two skills install from separate subdirectories, so it cannot be shared
across them. Keep them in sync (ponytail: accepted duplication).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

LARGE_PX = 24.0
LARGE_BOLD_PX = 18.66
EDGE_PX = 60.0
CHAR_W = 0.6  # rough advance per character, in em
SMIL = {"animate", "animateTransform", "animateMotion", "animateColor", "set"}


def local(tag):
    return tag.rsplit("}", 1)[-1]


def colour(value):
    """(rgb, None) for a parseable literal colour, (None, reason) otherwise."""
    if value is None:
        return None, None
    v = value.strip()
    if not v:
        return None, None
    if v.lower() in ("none", "transparent"):
        return None, "none"
    if "var(" in v:
        return None, "var()"
    m = re.fullmatch(r"#([0-9a-fA-F]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)), None
    m = re.fullmatch(r"rgba?\(([^)]+)\)", v)
    if m:
        parts = [p.strip() for p in m.group(1).replace("/", ",").split(",")]
        try:
            return tuple(int(float(p)) for p in parts[:3]), None
        except ValueError:
            return None, v
    if v.lower() == "currentcolor":
        return None, "currentColor"
    return None, v


def luminance(rgb):
    def chan(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def num(value, default=0.0):
    try:
        return float(re.match(r"[-+]?[\d.]+", value.strip()).group(0))
    except (AttributeError, TypeError):
        return default


def decls(text):
    out = {}
    for part in text.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def style_rules(style):
    rules = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", style):
        rules.append((m.group(1).strip(), decls(m.group(2))))
    return rules


SIMPLE = re.compile(r"^(?:[a-zA-Z][\w-]*|\.[\w-]+|#[\w-]+)$")
UNSURE = object()  # a stylesheet rule we cannot evaluate safely


def simple_matches(part, tag, classes, eid):
    if part.startswith("."):
        return part[1:] in classes
    if part.startswith("#"):
        return part[1:] == eid
    return part == tag


def could_touch(part, tag, classes, eid):
    # The rule might apply to this element, but its ancestors decide whether it
    # does. Take the target segment and require its tag/id/classes to fit.
    toks = re.split(r"[>+~]", part)
    last = re.sub(r"::?[\w-]+(?:\([^)]*\))?", "", toks[-1].split()[-1] if toks and toks[-1].split() else "")
    m = re.fullmatch(r"([a-zA-Z][\w-]*)?((?:[.#][\w-]+)*)", last)
    if not m:
        return False
    stag, rest = m.group(1), m.group(2)
    if stag and stag != tag:
        return False
    ids = re.findall(r"#([\w-]+)", rest)
    want = re.findall(r"\.([\w-]+)", rest)
    if ids and eid not in ids:
        return False
    return all(c in classes for c in want)


def element_fill(el, rules):
    tag, classes, eid = local(el.tag), (el.get("class") or "").split(), el.get("id")
    inline = el.get("fill") or decls(el.get("style", "")).get("fill")
    if inline is not None:  # inline wins over any stylesheet rule, so trust it
        return inline
    chosen = None
    for selector, props in rules:
        if "fill" not in props:
            continue
        for part in (p.strip() for p in selector.split(",")):
            if not part:
                continue
            if SIMPLE.match(part):
                if simple_matches(part, tag, classes, eid):
                    chosen = props["fill"]
            elif could_touch(part, tag, classes, eid):
                return UNSURE  # a combinator/compound rule may change it; do not guess
    return chosen


def walk(root):
    """Yield (element, tx, ty) with group translate offsets accumulated."""
    def visit(el, tx, ty):
        m = re.fullmatch(r"\s*translate\(\s*([-\d.]+)(?:[ ,]+([-\d.]+))?\s*\)\s*",
                         el.get("transform") or "")
        if m:
            tx += float(m.group(1))
            ty += float(m.group(2) or 0)
        yield el, tx, ty
        for child in el:
            yield from visit(child, tx, ty)
    return visit(root, 0.0, 0.0)


def collect(root):
    style = "".join(el.text for el in root.iter() if local(el.tag) == "style" and el.text)
    rules = style_rules(style)
    canvas = {"w": num(root.get("width")), "h": num(root.get("height"))}
    if not canvas["w"] or not canvas["h"] or "%" in (root.get("width") or "") + (root.get("height") or ""):
        vb = root.get("viewBox", "0 0 0 0").split()
        if len(vb) == 4:
            canvas = {"w": num(vb[2]), "h": num(vb[3])}
    rects, texts, smil = [], [], []
    for el, tx, ty in walk(root):
        tag = local(el.tag)
        if tag in SMIL:
            smil.append(el.get("id") or tag)
        if tag == "rect":
            rects.append({"id": el.get("id", ""), "x": num(el.get("x")) + tx,
                          "y": num(el.get("y")) + ty, "w": num(el.get("width")),
                          "h": num(el.get("height")), "raw": element_fill(el, rules)})
        elif tag == "text":
            props = decls(el.get("style", ""))
            weight = (el.get("font-weight") or props.get("font-weight") or "400").lower()
            texts.append({
                "id": el.get("id", ""), "x": num(el.get("x")) + tx, "y": num(el.get("y")) + ty,
                "size": num(el.get("font-size") or props.get("font-size") or 16),
                "anchor": el.get("text-anchor") or props.get("text-anchor") or "start",
                "bold": weight in ("bold", "bolder") or num(weight) >= 700,
                "raw": element_fill(el, rules),
                "content": "".join(el.itertext()).strip(),
            })
    def resolve(item):
        if item["raw"] is UNSURE:
            item["rgb"], item["why"] = None, "unresolved stylesheet selector"
        elif item["raw"] is None:
            item["rgb"], item["why"] = (0, 0, 0), None
        else:
            item["rgb"], item["why"] = colour(item["raw"])

    for r in rects:
        resolve(r)
    for t in texts:
        resolve(t)
    return canvas, rects, texts, smil


def text_box(t):
    w = len(t["content"]) * t["size"] * CHAR_W
    x = t["x"] - w / 2 if t["anchor"] == "middle" else t["x"] - w if t["anchor"] == "end" else t["x"]
    return x, t["y"] - t["size"], w, t["size"] * 1.15


def contains(a, b):
    return (a["x"] <= b["x"] + 0.5 and a["y"] <= b["y"] + 0.5
            and a["x"] + a["w"] >= b["x"] + b["w"] - 0.5
            and a["y"] + a["h"] >= b["y"] + b["h"] - 0.5)


def innermost(x, y, rects):
    hits = [r for r in rects if r["w"] > 0 and r["h"] > 0
            and r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]]
    return min(hits, key=lambda r: r["w"] * r["h"]) if hits else None


def check(path, video=False):
    problems = []
    try:
        svg = ET.parse(path).getroot()
    except ET.ParseError as e:
        return ["not valid SVG/XML: %s" % e]
    canvas, rects, texts, smil = collect(svg)

    if re.search(r"fill\s*[:=]\s*[\"']?[^\"'};]*var\(", open(path, encoding="utf-8").read()):
        problems.append("var() in a fill: resvg renders it black; use literal hex with data-token")
    if not shutil.which("resvg"):
        problems.append("resvg not found; install it (brew install resvg)")
    else:
        out = os.path.join(tempfile.mkdtemp(), "draft.png")
        r = subprocess.run(["resvg", path, out], capture_output=True, text=True)
        if r.returncode != 0:
            problems.append("resvg failed: %s" % (r.stderr.strip() or "exit %d" % r.returncode))
        elif r.stderr.strip():
            problems.append("resvg warning (it may render black): %s" % r.stderr.strip().splitlines()[0])

    labelled = [r for r in rects if r["id"] and r["w"] > 0 and r["h"] > 0]
    for i, a in enumerate(labelled):
        for b in labelled[i + 1:]:
            if contains(a, b) or contains(b, a):
                continue
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ox > 2 and oy > 2:
                problems.append("overlap: #%s x #%s (%dx%d px)" % (a["id"], b["id"], ox, oy))

    for t in texts:
        if not t["content"]:
            continue
        x, y, w, h = text_box(t)
        box = innermost(t["x"], t["y"], rects)
        if box and (x < box["x"] - 2 or y < box["y"] - 2
                    or x + w > box["x"] + box["w"] + 2 or y + h > box["y"] + box["h"] + 2):
            problems.append("text overflow: #%s runs past #%s" % (t["id"] or t["content"][:16], box["id"]))
        if canvas["w"] and canvas["h"] and (x < -1 or y < -1
                                            or x + w > canvas["w"] + 1 or y + h > canvas["h"] + 1):
            problems.append("text overflow: #%s runs past the frame" % (t["id"] or t["content"][:16]))
        if t["why"] and t["why"] != "none":
            problems.append("contrast unchecked: #%s fill '%s'" % (t["id"] or t["content"][:16], t["why"]))
            continue
        if box:
            if box["why"]:
                problems.append("contrast unchecked: #%s background '%s'"
                                % (t["id"] or t["content"][:16], box["why"]))
                continue
            bg = box["rgb"]
        else:
            bg = next((r["rgb"] for r in rects if not r["id"] and r["w"] >= canvas["w"]
                       and r["h"] >= canvas["h"] and r["rgb"]), (255, 255, 255))
        if t["rgb"] is None or bg is None:
            continue
        ratio = contrast(t["rgb"], bg)
        need = 3.0 if t["size"] >= LARGE_PX or (t["bold"] and t["size"] >= LARGE_BOLD_PX) else 4.5
        if ratio < need:
            problems.append("contrast %.2f < %.1f: #%s" % (ratio, need, t["id"] or t["content"][:16]))

    if video and canvas["w"] and canvas["h"]:
        portrait = canvas["h"] > canvas["w"]
        boxes = [(r["id"], r["x"], r["y"], r["w"], r["h"]) for r in labelled]
        boxes += [(t["id"], *text_box(t)) for t in texts if t["id"] and t["content"]]
        for eid, x, y, w, h in boxes:
            if w >= canvas["w"] and h >= canvas["h"]:
                continue
            if x < EDGE_PX or y < EDGE_PX or x + w > canvas["w"] - EDGE_PX or y + h > canvas["h"] - EDGE_PX:
                problems.append("safe area: #%s within %.0fpx of an edge" % (eid, EDGE_PX))
            if portrait and not canvas["h"] * 0.125 <= y + h / 2 <= canvas["h"] * 0.875:
                problems.append("safe area: #%s outside middle 75%% vertically" % eid)

    if smil:
        problems.append("SMIL in draft: %s" % ", ".join(smil))
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("svg")
    ap.add_argument("--video", action="store_true", help="apply video safe-area rules")
    args = ap.parse_args()
    problems = check(args.svg, video=args.video)
    for p in problems:
        print(p)
    if problems:
        sys.exit(1)
    print("clean: %s" % args.svg)


if __name__ == "__main__":
    main()

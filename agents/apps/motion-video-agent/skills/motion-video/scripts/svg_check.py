#!/usr/bin/env python3
"""Check a hand-written SVG draft before showing it to the owner for review.

SVG has no layout engine: boxes collide and text overruns silently, and a draft
palette can fail WCAG AA without anyone noticing. This renders the draft with
resvg (deterministic) and checks the source:

  - resvg exits 0 (the file actually renders)
  - no two labelled rects partially overlap (nesting is fine)
  - no text overruns the box it sits in (estimated width)
  - every text/background pair meets AA contrast (4.5:1, or 3:1 for large text)
  - --video: nothing labelled within 60 px of an edge; for portrait, key text
    stays in the middle 75 % vertically
  - no SMIL (animate/animateTransform/set): static checkers ignore it and
    render.mjs seeks CSS/Web Animations, so a draft must not carry it

CSS var() fills are resolved from the draft's own <style> --name: value pairs,
so a draft styled with real tokens is checked against the same values.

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

LARGE_PX = 18.0
EDGE_PX = 60.0
CHAR_W = 0.6  # rough advance per character, in em


def local(tag):
    return tag.rsplit("}", 1)[-1]


def parse_color(value, variables):
    if not value:
        return None
    value = value.strip()
    m = re.match(r"var\(\s*--([\w-]+)", value)
    if m:
        return parse_color(variables.get(m.group(1)), variables)
    if value in ("none", "transparent", "currentColor"):
        return None
    m = re.fullmatch(r"#([0-9a-fA-F]{3,8})", value)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(([^)]+)\)", value)
    if m:
        parts = [p.strip() for p in m.group(1).split(",")]
        try:
            return tuple(int(float(p)) for p in parts[:3])
        except ValueError:
            return None
    return None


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


def collect(root):
    variables, style = {}, ""
    for el in root.iter():
        if local(el.tag) == "style" and el.text:
            style += el.text
        variables.update(re.findall(r"--([\w-]+)\s*:\s*([^;]+)", style))
    canvas = {"w": num(root.get("width", "0")), "h": num(root.get("height", "0"))}
    if not canvas["w"] or not canvas["h"]:
        vb = root.get("viewBox", "0 0 0 0").split()
        if len(vb) == 4:
            canvas = {"w": num(vb[2]), "h": num(vb[3])}
    rects, texts, smil = [], [], []
    for el in root.iter():
        tag = local(el.tag)
        if tag in ("animate", "animateTransform", "set"):
            smil.append(el.get("id") or tag)
        if tag == "rect":
            rects.append({
                "id": el.get("id", ""),
                "x": num(el.get("x")), "y": num(el.get("y")),
                "w": num(el.get("width")), "h": num(el.get("height")),
                "fill": parse_color(el.get("fill") or el.get("style", "").split("fill:")[-1].split(";")[0], variables),
            })
        elif tag == "text":
            texts.append({
                "id": el.get("id", ""),
                "x": num(el.get("x")), "y": num(el.get("y")),
                "size": num(el.get("font-size") or 16),
                "fill": parse_color(el.get("fill") or el.get("style", "").split("fill:")[-1].split(";")[0], variables) or (0, 0, 0),
                "content": "".join(el.itertext()).strip(),
            })
    return canvas, variables, rects, texts, smil


def contains(a, b):
    return (a["x"] <= b["x"] + 0.5 and a["y"] <= b["y"] + 0.5
            and a["x"] + a["w"] >= b["x"] + b["w"] - 0.5
            and a["y"] + a["h"] >= b["y"] + b["h"] - 0.5)


def innermost_rect(x, y, rects):
    hits = [r for r in rects
            if r["w"] > 0 and r["h"] > 0
            and r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]]
    return min(hits, key=lambda r: r["w"] * r["h"]) if hits else None


def check(path, video=False):
    problems = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return ["not valid SVG/XML: %s" % e]
    canvas, variables, rects, texts, smil = collect(root)

    if not shutil.which("resvg"):
        problems.append("resvg not found; install it (brew install resvg)")
    else:
        out = os.path.join(tempfile.mkdtemp(), "draft.png")
        result = subprocess.run(["resvg", path, out], capture_output=True, text=True)
        if result.returncode != 0:
            problems.append("resvg failed: %s" % (result.stderr.strip() or "exit %d" % result.returncode))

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
        box = innermost_rect(t["x"], t["y"], rects)
        if box and box["w"] > 0:
            est = len(t["content"]) * t["size"] * CHAR_W
            if est > box["w"] - 8:
                problems.append("text overflow: #%s est %.0fpx in %.0fpx box"
                                % (t["id"] or t["content"][:16], est, box["w"]))
            bg = box["fill"]
        else:
            bg = next((r["fill"] for r in rects if not r["id"] and r["fill"]), (255, 255, 255))
        if bg is None or t["fill"] is None:
            continue
        ratio = contrast(t["fill"], bg)
        need = 3.0 if t["size"] >= LARGE_PX else 4.5
        if ratio < need:
            problems.append("contrast %.2f < %.1f: #%s" % (ratio, need, t["id"] or t["content"][:16]))

    if video and canvas["w"] and canvas["h"]:
        portrait = canvas["h"] > canvas["w"]
        for r in labelled + [t for t in texts if t["id"]]:
            w = r.get("w", 0)
            h = r.get("h", 0)
            if w >= canvas["w"] and h >= canvas["h"]:
                continue  # a full-canvas background is meant to reach every edge
            if (r["x"] < EDGE_PX or r["y"] < EDGE_PX
                    or r["x"] + w > canvas["w"] - EDGE_PX or r["y"] + h > canvas["h"] - EDGE_PX):
                problems.append("safe area: #%s within %.0fpx of an edge" % (r["id"], EDGE_PX))
            if portrait and "content" in r:
                if not canvas["h"] * 0.125 <= r["y"] <= canvas["h"] * 0.875:
                    problems.append("safe area: #%s outside middle 75%% vertically" % r["id"])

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

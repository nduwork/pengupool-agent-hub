#!/usr/bin/env python3
"""Check a hand-written SVG draft before showing it to the owner for review.

Contrast is measured from the PNG the owner actually sees, not from parsing
paint. For each text (and each <tspan>) the check renders the text's row band
once with it and once without it; pixels that change are its visible glyphs, and
their contrast against the same pixels without it is the real contrast. A low
percentile of the per-column best contrast is scored, so one readable part
cannot rescue an unreadable one (a pale tspan, white text over a gradient). A
text that changes no pixel is "not visible". This follows the cascade, opacity,
colour alpha, images, paths, tspans, inheritance and paint order.

Also checked:
  - resvg exits 0 and prints nothing on stderr
  - no fill uses var() (resvg cannot resolve it)
  - the draft has an opaque background (no pixel is translucent), since the
    review page shows it on light or dark
  - no two labelled rects partially overlap (nesting is fine)
  - no text overruns its box, or the frame when it has no box (font-size from a
    style attribute, a matching simple stylesheet rule, or the attribute)
  - --video: nothing labelled within 60 px of an edge; for portrait, key text
    stays in the middle 75 % vertically
  - no SMIL (animate/animateTransform/animateMotion/animateColor/set)

Usage: python3 scripts/svg_check.py draft.svg [--video]
Exit 0 clean; exit 1 with one line per problem.

A byte-identical copy lives in motion-video-agent's skill scripts directory;
the two skills install from separate subdirectories, so it cannot be shared
across them. Keep them in sync (ponytail: accepted duplication).
"""
import argparse
import copy
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zlib

LARGE_PX = 24.0
LARGE_BOLD_PX = 18.66
EDGE_PX = 60.0
CHAR_W = 0.6  # rough advance per character, in em
SMIL = {"animate", "animateTransform", "animateMotion", "animateColor", "set"}
SIMPLE = re.compile(r"^(?:[a-zA-Z][\w-]*|\.[\w-]+|#[\w-]+)$")
ET.register_namespace("", "http://www.w3.org/2000/svg")


def local(tag):
    return tag.rsplit("}", 1)[-1]


def num(value, default=0.0):
    try:
        return float(re.match(r"[-+]?[\d.]+", value.strip()).group(0))
    except (AttributeError, TypeError):
        return default


def px(value):
    """A px length, or None when the value is missing or not a plain px number."""
    if value is None:
        return None
    m = re.fullmatch(r"\s*([\d.]+)\s*(?:px)?\s*", value)
    return float(m.group(1)) if m else None


def decls(text):
    out = {}
    for part in text.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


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


def simple_match(part, el):
    if part.startswith("."):
        return part[1:] in (el.get("class") or "").split()
    if part.startswith("#"):
        return part[1:] == el.get("id")
    return part == local(el.tag)


def could_touch(part, el):
    toks = re.split(r"[>+~]", part)
    tail = toks[-1].split() if toks and toks[-1].split() else []
    last = re.sub(r"::?[\w-]+(?:\([^)]*\))?", "", tail[-1] if tail else "")
    m = re.fullmatch(r"([a-zA-Z][\w-]*)?((?:[.#][\w-]+)*)", last)
    if not m:
        return False
    stag, rest = m.group(1), m.group(2)
    if stag and stag != local(el.tag):
        return False
    ids = re.findall(r"#([\w-]+)", rest)
    want = re.findall(r"\.([\w-]+)", rest)
    if ids and el.get("id") not in ids:
        return False
    return all(c in (el.get("class") or "").split() for c in want)


def metric(el, rules, prop):
    """(value, unsure): inline style, then matching simple rules, then attribute."""
    inline = decls(el.get("style", "")).get(prop)
    if inline is not None:
        return inline, False
    chosen, unsure = None, False
    for selector, props in rules:
        if prop not in props:
            continue
        for part in (p.strip() for p in selector.split(",")):
            if not part:
                continue
            if SIMPLE.match(part):
                if simple_match(part, el):
                    chosen = props[prop]
            elif could_touch(part, el):
                unsure = True
    if unsure:
        return None, True
    return (chosen if chosen is not None else el.get(prop)), False


def style_rules(style):
    return [(m.group(1).strip(), decls(m.group(2)))
            for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", style)]


def collect(root):
    style = "".join(el.text for el in root.iter() if local(el.tag) == "style" and el.text)
    rules = style_rules(style)
    vb = root.get("viewBox", "").split()
    if len(vb) == 4 and "%" not in (root.get("width") or "") + (root.get("height") or ""):
        canvas = {"x": num(vb[0]), "y": num(vb[1]), "w": num(vb[2]), "h": num(vb[3])}
    else:
        canvas = {"x": 0.0, "y": 0.0, "w": num(root.get("width")), "h": num(root.get("height"))}
    if len(vb) == 4 and (not canvas["w"] or not canvas["h"]):
        canvas = {"x": num(vb[0]), "y": num(vb[1]), "w": num(vb[2]), "h": num(vb[3])}
    rects, texts, smil = [], [], []
    for el, tx, ty in walk(root):
        tag = local(el.tag)
        if tag in SMIL:
            smil.append(el.get("id") or tag)
        if tag == "rect":
            rects.append({"id": el.get("id", ""), "x": num(el.get("x")) + tx,
                          "y": num(el.get("y")) + ty, "w": num(el.get("width")),
                          "h": num(el.get("height"))})
        elif tag == "text":
            raw, unsure = metric(el, rules, "font-size")
            size = None if unsure else px(raw if raw is not None else "16")
            wraw, wunsure = metric(el, rules, "font-weight")
            arw, aunsure = metric(el, rules, "text-anchor")
            i = len(texts)
            el.set("data-check", "t%d" % i)
            tspans = []
            for ts in el.iter():
                if local(ts.tag) == "tspan" and "".join(ts.itertext()).strip():
                    marker = "t%d-%d" % (i, len(tspans))
                    ts.set("data-check", marker)
                    tspans.append((marker, "".join(ts.itertext()).strip()))
            texts.append({
                "el": el, "marker": "t%d" % i, "tspans": tspans,
                "id": el.get("id", ""), "x": num(el.get("x")) + tx,
                "y": num(el.get("y")) + ty, "size": size, "unsure": unsure,
                "weight_unsure": wunsure, "anchor_unsure": aunsure,
                "bold": (wraw or "").lower() in ("bold", "bolder") or num(wraw or "0") >= 700,
                "anchor": "middle" if (arw or "").strip() == "middle"
                          else "end" if (arw or "").strip() == "end" else "start",
                "content": "".join(el.itertext()).strip(),
            })
    return canvas, rects, texts, smil, style


def text_box(t):
    w = len(t["content"]) * (t["size"] or 0) * CHAR_W
    if t["anchor"] == "middle":
        x = t["x"] - w / 2
    elif t["anchor"] == "end":
        x = t["x"] - w
    else:
        x = t["x"]
    size = t["size"] or 0
    return x, t["y"] - size, w, size * 1.15


def band_for(canvas, t):
    """The row band around a text, generous enough for any glyph width."""
    x0, y0, w, h = text_box(t)
    size = t["size"] or 16
    x = max(canvas["x"], x0 - 2 * size)
    x2 = min(canvas["x"] + canvas["w"], x0 + w * 1.3 + 2 * size)
    y = max(canvas["y"], y0 - size)
    y2 = min(canvas["y"] + canvas["h"], y0 + h + size)
    return {"x": x, "y": y, "w": max(1.0, x2 - x), "h": max(1.0, y2 - y)}


def contains(a, b):
    return (a["x"] <= b["x"] + 0.5 and a["y"] <= b["y"] + 0.5
            and a["x"] + a["w"] >= b["x"] + b["w"] - 0.5
            and a["y"] + a["h"] >= b["y"] + b["h"] - 0.5)


def innermost(x, y, rects):
    hits = [r for r in rects if r["w"] > 0 and r["h"] > 0
            and r["x"] <= x <= r["x"] + r["w"] and r["y"] <= y <= r["y"] + r["h"]]
    return min(hits, key=lambda r: r["w"] * r["h"]) if hits else None


# --- PNG decode (stdlib zlib; resvg writes 8-bit, non-interlaced) ------------

def decode_png(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, ihdr = 8, b"", None
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        typ, chunk = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if typ == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
    if ihdr is None:
        raise ValueError("no IHDR")
    w, h, depth, ctype, _, _, interlace = ihdr
    if depth != 8 or interlace or ctype == 3:
        raise ValueError("unsupported PNG (depth %s, type %s, interlace %s)" % (depth, ctype, interlace))
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw, stride, prev, p = zlib.decompress(idat), w * ch, bytearray(w * ch), 0
    out = bytearray()
    for _ in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if f == 1:
            for i in range(ch, stride):
                line[i] = (line[i] + line[i - ch]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out.extend(line)
        prev = line
    return w, h, ch, bytes(out)


def pixel(raw, ch, i):
    o = i * ch
    if ch == 4:
        r, g, b, a = raw[o], raw[o + 1], raw[o + 2], raw[o + 3]
    elif ch == 3:
        r, g, b, a = raw[o], raw[o + 1], raw[o + 2], 255
    elif ch == 2:
        r = g = b = raw[o]
        a = raw[o + 1]
    else:
        r = g = b = raw[o]
        a = 255
    if a == 255:
        return (r, g, b)
    return ((r * a + 255 * (255 - a)) // 255,
            (g * a + 255 * (255 - a)) // 255,
            (b * a + 255 * (255 - a)) // 255)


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


def band_score(full, without):
    """Low percentile of the per-column best contrast over changed pixels.

    Returns None when the removal changed no pixel (the text is not visible).
    The percentile keeps one readable part (a dark dot, the readable third of a
    gradient) from rescuing an unreadable one.
    """
    fw, fh, fch, fraw = full
    ww, wh, wch, wraw = without
    if (fw, fh) != (ww, wh):
        return None
    changed = {}
    for r in range(fh):
        fo = r * fw * fch
        wo = r * ww * wch
        if fch == wch and fraw[fo:fo + fw * fch] == wraw[wo:wo + ww * wch]:
            continue
        for c in range(fw):
            a, b = pixel(fraw, fch, r * fw + c), pixel(wraw, wch, r * ww + c)
            if a != b:
                changed[(r, c)] = contrast(a, b)
    if not changed:
        return None
    # One score per connected glyph: an anti-aliased edge belongs to its glyph,
    # so a glyph scores its best pixel and a pale glyph cannot hide behind a
    # neighbouring readable one.
    comps, seen = [], set()
    for start in changed:
        if start in seen:
            continue
        stack, best = [start], 0.0
        seen.add(start)
        while stack:
            r, c = stack.pop()
            best = max(best, changed[(r, c)])
            for q in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if q in changed and q not in seen:
                    seen.add(q)
                    stack.append(q)
        comps.append(best)
    comps.sort()
    return comps[max(0, int(round(0.10 * (len(comps) - 1))))]


def has_transparency(full):
    ch, raw = full[2], full[3]
    if ch == 4:
        return min(raw[3::4]) < 255
    if ch == 2:
        return min(raw[1::2]) < 255
    return False


def render(path):
    out = os.path.join(tempfile.mkdtemp(), "r.png")
    return out, subprocess.run(["resvg", path, out], capture_output=True, text=True)


def render_band(root, band, remove=None):
    tree = copy.deepcopy(root)
    if remove is not None:
        for parent in tree.iter():
            for child in list(parent):
                if child.get("data-check") == remove:
                    parent.remove(child)
                    break
    tree.set("width", "%.0f" % band["w"])
    tree.set("height", "%.0f" % band["h"])
    tree.set("viewBox", "%g %g %g %g" % (band["x"], band["y"], band["w"], band["h"]))
    path = os.path.join(tempfile.mkdtemp(), "band.svg")
    ET.ElementTree(tree).write(path, encoding="utf-8", xml_declaration=True)
    return render(path)[0]


def check(path, video=False):
    problems = []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as e:
        return ["not valid SVG/XML: %s" % e]
    canvas, rects, texts, smil, style = collect(root)

    if re.search(r"fill\s*[:=]\s*[\"']?[^\"'};]*var\(", open(path, encoding="utf-8").read()):
        problems.append("var() in a fill: resvg renders it black; use literal hex with data-token")
    if smil:
        problems.append("SMIL in draft: %s" % ", ".join(smil))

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
        name = "#" + t["id"] if t["id"] else "'" + t["content"][:16] + "'"
        if t["unsure"] or (t["size"] is None and t["content"]):
            problems.append("font size unknown: %s (put font-size inline or in a simple rule)" % name)
        if t["weight_unsure"]:
            problems.append("font weight unknown: %s" % name)
        if t["anchor_unsure"]:
            problems.append("text anchor unknown: %s" % name)
        if not t["content"] or t["size"] is None:
            continue
        x, y, w, h = text_box(t)
        box = innermost(t["x"], t["y"], rects)
        if box and (x < box["x"] - 2 or y < box["y"] - 2
                    or x + w > box["x"] + box["w"] + 2 or y + h > box["y"] + box["h"] + 2):
            problems.append("text overflow: %s runs past %s"
                            % (name, "#" + box["id"] if box["id"] else "its box"))
        if canvas["w"] and canvas["h"] and (x < -1 or y < -1
                                            or x + w > canvas["w"] + 1 or y + h > canvas["h"] + 1):
            problems.append("text overflow: %s runs past the frame" % name)

    if video and canvas["w"] and canvas["h"]:
        portrait = canvas["h"] > canvas["w"]
        boxes = [(r["id"], r["x"], r["y"], r["w"], r["h"]) for r in labelled]
        boxes += [(t["id"] or t["content"][:16], *text_box(t))
                  for t in texts if t["content"] and t["size"]]
        for eid, x, y, w, h in boxes:
            if w >= canvas["w"] and h >= canvas["h"]:
                continue
            left, top = x - canvas["x"], y - canvas["y"]
            right, bottom = canvas["x"] + canvas["w"] - (x + w), canvas["y"] + canvas["h"] - (y + h)
            if left < EDGE_PX or top < EDGE_PX or right < EDGE_PX or bottom < EDGE_PX:
                problems.append("safe area: #%s within %.0fpx of an edge" % (eid, EDGE_PX))
            if portrait and not canvas["y"] + canvas["h"] * 0.125 <= y + h / 2 <= canvas["y"] + canvas["h"] * 0.875:
                problems.append("safe area: #%s outside middle 75%% vertically" % eid)

    if not shutil.which("resvg"):
        problems.append("resvg not found; install it (brew install resvg)")
        return problems
    full_png, r = render(path)
    if r.returncode != 0:
        return problems + ["resvg failed: %s" % (r.stderr.strip() or "exit %d" % r.returncode)]
    if r.stderr.strip():
        problems.append("resvg warning (it may render black): %s" % r.stderr.strip().splitlines()[0])
    try:
        full = decode_png(full_png)
    except (ValueError, OSError) as e:
        return problems + ["PNG decode failed: %s" % e]
    if has_transparency(full):
        problems.append("no opaque background: the draft is translucent; the review page shows "
                        "light or dark, so contrast is unknown")

    for t in texts:
        if not t["content"]:
            continue
        name = "#" + t["id"] if t["id"] else "'" + t["content"][:16] + "'"
        band = band_for(canvas, t)
        try:
            with_text = decode_png(render_band(root, band))
        except (ValueError, OSError) as e:
            problems.append("PNG decode failed: %s" % e)
            continue
        passes = [(t["marker"], name, t["content"])] + [
            (marker, "%s tspan '%s'" % (name, text[:16]), text) for marker, text in t["tspans"]]
        need = 3.0 if (t["size"] or 0) >= LARGE_PX or (t["bold"] and (t["size"] or 0) >= LARGE_BOLD_PX) else 4.5
        for marker, part, _ in passes:
            try:
                without = decode_png(render_band(root, band, remove=marker))
            except (ValueError, OSError) as e:
                problems.append("PNG decode failed: %s" % e)
                break
            score = band_score(with_text, without)
            if score is None:
                problems.append("text not visible: %s" % part)
            elif score < need:
                problems.append("contrast %.2f < %.1f: %s" % (score, need, part))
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

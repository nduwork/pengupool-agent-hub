"""facts.json, the fact sheet: one row per claim, each number typed once. Its form is in ../references/templates.md.

The scene takes its sizes from here, and make_checks.py turns every row into a fact for check-3d.
"""
import json
import os
import re

SHOWN = ("true", "simplified", "not to scale")
KEYS = {"claim", "source", "quote", "title", "shown", "note", "part", "measure", "number", "unit", "drawn", "words", "check"}
AXIS = {"height": "Z", "length": "X", "width": "X", "depth": "Y", "radius": "max", "diameter": "max"}

KINDS = {  # what each kind of check needs, and what it may have; the meaning is in check-3d's references/facts.md
    "count": ({"match", "equals"}, set()), "order": ({"names"}, {"along", "from", "size"}), "ratio": ({"of", "equals"}, {"size", "from", "tolerance"}),
    "inside": ({"inner", "outer"}, {"opening"}), "crosses": ({"names", "at", "along"}, {"equals"}), "moves": ({"object"}, {"way", "towards"}),
    "turns": ({"object", "about", "sense"}, set()), "orbits": ({"object", "about", "sense", "around"}, set()),
    "rate": ({"of", "about", "equals"}, {"around", "tolerance"}), "sequence": ({"names"}, {"on"}), "returns": ({"names"}, set())}


class Sheet:
    def __init__(self, path):
        self.path = path
        try:
            with open(path, encoding="utf-8") as f:
                self.rows = json.load(f)
        except FileNotFoundError:
            raise ValueError(f"no fact sheet: write {path}, one row per claim")
        except json.JSONDecodeError as e:
            raise ValueError(f"facts.json, line {e.lineno}: not valid JSON ({e.msg}). Look for a missing comma or quote just before it")
        if not isinstance(self.rows, list) or not self.rows:
            raise ValueError("facts.json must be a list with at least one row: [ {...}, {...} ]")
        for n, r in enumerate(self.rows, 1):
            self._row(n, r)

    def _row(self, n, r):
        def bad(what):
            raise ValueError(f"facts.json, row {n} ({str(r.get('claim', 'no claim'))[:50]!r}): {what}")
        if set(r) - KEYS:
            bad(f"unknown key {sorted(set(r) - KEYS)[0]!r}. The keys are: {', '.join(sorted(KEYS))}")
        if "plain" in str(r.get("check")) and r.get("words"):
            return
        if r.get("check") == "note":  # it only says what differs from life, so no page has to say it
            if r.get("shown") not in SHOWN[1:] or not r.get("note"):
                bad("a 'note' row needs 'shown', which is 'simplified' or 'not to scale', and in 'note' what differs from life")
            if {"part", "number", "measure"} & set(r) or re.search(r"\d", json.dumps(r.get("words", ""))):
                bad("a 'note' row makes no claim: no part, no number. Give what the viewer should learn its own row, with a source")
            return
        for key in ("claim", "source", "quote", "shown"):
            if not r.get(key):
                bad(f"{key!r} is missing")
        if len(str(r["quote"]).split()) < 3:
            bad("quote must be a short passage copied exactly from the source page, not a word or two")
        for url in [r["source"]] if isinstance(r["source"], str) else r["source"]:
            if not str(url).startswith(("https://", "http://")):
                bad(f"source must be the link of a page you opened, not {url!r}")
        if r["shown"] not in SHOWN:
            bad(f"shown is one of: {', '.join(SHOWN)}")
        if r["shown"] != "true" and not r.get("note"):
            bad(f"it is {r['shown']}: say in 'note' what differs from life")
        if ("number" in r) and not {"part", "measure", "unit"} <= set(r):
            bad("a number also needs 'part' (whose), 'measure' (such as height) and 'unit'")
        if "number" in r and not (isinstance(r["number"], (int, float)) and r["number"] > 0):
            bad("number must be a plain number above 0, with no unit in it")
        if "number" in r and r["measure"] not in AXIS:
            bad(f"measure is one of: {', '.join(AXIS)}. Put any other number in the claim only")
        if "drawn" in r and r["shown"] != "not to scale":
            bad("'drawn' makes it another size than in life, so shown must be 'not to scale'")

    def sized(self, measure=None):
        """{part: row} for the rows with a number; one measure and unit, or a plain message."""
        rows = [r for r in self.rows if "number" in r and measure in (None, r["measure"])]
        if len({(r["measure"], r["unit"]) for r in rows}) > 1:
            raise ValueError("facts.json: the numbers use several measures or units: " +
                             ", ".join(sorted({f"{r['measure']} in {r['unit']}" for r in rows})) + ". Turn them all into one")
        return {r["part"]: r for r in rows}

    def size(self, part, measure=None):
        """The number to draw this part at: 'drawn' when the sheet gives one, else the true 'number'."""
        rows = self.sized(measure)
        if part not in rows:
            raise ValueError(f"facts.json has no row with \"part\": {part!r} and a \"number\". Parts with a number: {', '.join(rows) or 'none'}")
        return rows[part].get("drawn", rows[part]["number"])

    def words(self, part):
        """The words on this part's label: the row's 'words', or the part's own name."""
        for r in self.rows:
            if r.get("part") == part and r.get("words"):
                return r["words"] if isinstance(r["words"], str) else r["words"][0]
        return part


def load(folder):
    return Sheet(os.path.join(folder, "facts.json"))


def sound(c, shot, bad):
    """Stop, in plain words, on a check that the checker could not read."""
    kind = c.get("kind")
    if kind not in KINDS:
        bad(f"check kind {kind!r} is not one of: {', '.join(KINDS)}")
    must, may = KINDS[kind]
    for key in sorted(must - set(c)):
        bad(f"a {kind!r} check needs {key!r}")
    extra = sorted(set(c) - must - may - {"kind", "step", "frame", "frames"})
    if extra:
        bad(f"a {kind!r} check has no key {extra[0]!r}. It takes: {', '.join(sorted(must | may | {'step'}))}")
    if kind == "moves" and not {"way", "towards"} & set(c):
        bad("a 'moves' check needs 'way', such as [0, 0, 1] for up, or 'towards', a part")
    for key in ("along", "about", "way"):
        if key in c and not (isinstance(c[key], list) and len(c[key]) == 3 and all(isinstance(x, (int, float)) for x in c[key]) and any(c[key])):
            bad(f"{key!r} is a direction in three numbers: [1, 0, 0] right, [0, 1, 0] away from the camera, [0, 0, 1] up; not {c[key]!r}")
    for key in ("names", "of"):
        if key in c and not (isinstance(c[key], list) and len(c[key]) >= (2 if key == "of" or kind in ("order", "sequence") else 1)):
            bad(f"{key!r} must be a list of part names")
    named = c.get("names", []) + c.get("of", []) + [c[k] for k in ("object", "from", "towards", "around", "inner", "outer", "at", "on") if k in c]
    for n in named:
        if n not in shot.nodes:
            bad(f"the check names {n!r}, but no part of the scene has that name. Parts: {', '.join(k for k, v in shot.nodes.items() if v.role in ('', 'sign') and k in shot.origin and shot.origin[k] != 'template')[:300]}")


def facts(sheet, shot):
    """The sheet's rows as the facts list of checks.json, and the labels that claim nothing."""
    texts = {}
    for name, node in shot.nodes.items():
        if node.role == "label" and name.endswith(".text"):
            texts.setdefault(" ".join(node.text.split()), []).append(name[:-5])
    out, plain, told, sized, shot.rows = [], [], set(), sheet.sized(), {}
    top = max(sized, key=lambda p: sized[p].get("drawn", sized[p]["number"])) if sized else None
    for n, r in enumerate(sheet.rows, 1):
        words = [r["words"]] if isinstance(r.get("words"), str) else r.get("words", [])
        labels = []
        for w in words:
            found = texts.get(" ".join(w.split()))
            if not found:
                raise ValueError(f"facts.json, row {n}: no label says {w!r}. On screen: {'; '.join(texts) or 'nothing'}")
            labels += found
        told |= set(labels)
        shot.rows.update({k: n for k in labels})
        if r.get("check") == "plain":
            plain += labels
            continue
        if r["shown"] == "not to scale" and "Note" in shot.nodes:
            labels.append("Note")
            told.add("Note")
            shot.rows.setdefault("Note", n)
        check = r.get("check")
        if check is None and "number" in r and r["part"] in shot.nodes and r["shown"] != "not to scale" and len(sized) > 1:
            other = top if r["part"] != top else next((p for p in sized if p != top and sized[p]["shown"] != "not to scale"), None)
            if other and other in shot.nodes:
                a, b = (sized[p].get("drawn", sized[p]["number"]) for p in (r["part"], other))
                check = {"kind": "ratio", "of": [r["part"], other], "equals": round(a / b, 5), "size": shot.axes.get(r["measure"], AXIS[r["measure"]]), "tolerance": 0.03}
        if isinstance(check, str) and check not in ("look", "note"):
            if check not in shot.offers:
                raise ValueError(f"facts.json, row {n}: check {check!r} is not known here. This template offers: {', '.join(shot.offers) or 'none'}; or 'look'")
            check = shot.offers[check]
        if isinstance(check, dict):
            def bad(what, n=n):
                raise ValueError(f"facts.json, row {n}: {what}")
            sound(check, shot, bad)
        if isinstance(check, dict) and "step" in check:  # steps change length with the voice; frames follow them
            f0, f1 = shot.step(check["step"])
            check = {k: v for k, v in check.items() if k != "step"}
            check.update({"frames": [f0, f1]} if check["kind"] in ("moves", "turns", "orbits", "rate") else {"frame": f1 - 6})
        fact = {"id": f"row {n}", "from": f"facts.json, row {n}", "claim": r.get("claim", r.get("note")), "shown": r["shown"]}
        if check != "note":
            fact.update(source=[{"title": r.get("title", ""), "url": u} for u in ([r["source"]] if isinstance(r["source"], str) else r["source"])], quote=r["quote"])
        if "number" in r:
            fact["number"] = f"{r['number']} {r['unit']}"
        if r.get("note"):
            fact["note"] = r["note"]
        out.append({**fact, "check": "eye" if check in (None, "look") else check, **({"labels": labels} if labels else {})})
    for text, names in texts.items():
        if set(names) - told:
            raise ValueError(f"the screen says {text!r}, but no row of facts.json has it under 'words'. Add it to the row that proves it; "
                             "for a title or a name that claims nothing, add {\"words\": [...], \"check\": \"plain\"}")
    return out, plain

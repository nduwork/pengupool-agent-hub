#!/usr/bin/env python3
"""Run every exact rule on one shot: physics, contacts and facts.

Usage: check.py checks.json samples.json [--muted samples-muted.json]
Exit 0: no rule broke. 1: a rule broke. 2: a declaration or sample is missing or wrong.
"""
import argparse
import itertools
import json
import sys

import advice
import contacts
import facts
import physics


def needed(checks):
    """What a reader must sample: (names of objects whose surface is measured, pairs of solids, (inner, outer) pairs)."""
    missing = [k for k in physics.SECTIONS if k not in checks]
    if missing:
        raise physics.BadInput(f"checks: {missing} missing (an empty list is a decision; a missing key is not)")
    free = {frozenset(p) for p in checks["may_touch"]}
    pairs = [p for p in itertools.combinations(checks["solids"], 2) if frozenset(p) not in free]
    names = {e["object"] for k in ("falling", "liquid") for e in checks[k]} | {n for p in pairs for n in p}
    return names | contacts.names(checks) | facts.names(checks), pairs, facts.nests(checks)


def judge(checks, samples, muted=None):
    return physics.judge(checks, samples, muted) + contacts.judge(checks, samples) + facts.judge(checks, samples)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("checks")
    ap.add_argument("samples")
    ap.add_argument("--muted")
    a = ap.parse_args()
    try:
        data = [json.load(open(p, encoding="utf-8")) if p else None for p in (a.checks, a.samples, a.muted)]
        found = judge(*data)
    except (physics.BadInput, KeyError, OSError, ValueError) as e:
        print("\n".join(advice.error(str(e) if isinstance(e, physics.BadInput) else f"{type(e).__name__}: {e}")))
        return 2
    print("\n".join(physics.report(found, data[0])) or "PASS: no exact rule broke")
    return 1 if any(x[0] == "FAIL" for x in found) else 0


if __name__ == "__main__":
    sys.exit(main())

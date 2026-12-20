#!/usr/bin/env python3
"""Fail when a slice's diff leaves its declared Owns paths, or when wave slices overlap."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def covers(owner, path):
    owner = owner.strip("/")
    return path == owner or path.startswith(owner + "/")


def violations(changed, owns, report=None, shared=()):
    """Changed paths that are shared, or neither owned nor the slice report."""
    bad = []
    for path in changed:
        if path == report:
            continue
        if any(covers(s, path) for s in shared):
            bad.append((path, "shared file: record a request in the slice report instead"))
        elif not any(covers(o, path) for o in owns):
            bad.append((path, "not owned by this slice"))
    return bad


def overlaps(wave):
    """Pairs of slices in one wave whose Owns share a file or an ancestor/descendant path."""
    found = []
    names = sorted(wave)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for x in wave[a]:
                for y in wave[b]:
                    if covers(x, y.strip("/")) or covers(y, x.strip("/")):
                        found.append((a, b, x, y))
    return found


def changed_files(repo, base):
    out = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", f"{base}...HEAD"],
                         capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(f"git diff failed: {out.stderr.strip()}")
    return [line for line in out.stdout.splitlines() if line]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=".")
    p.add_argument("--base", help="base ref; the diff is <base>...HEAD")
    p.add_argument("--owns", nargs="*", default=[], help="paths the slice owns")
    p.add_argument("--report", help="the slice's handoff report path (always allowed)")
    p.add_argument("--shared", nargs="*", default=[], help="shared files no slice may edit")
    p.add_argument("--wave", help="JSON {slice: [owned paths]}; checks the slices are disjoint")
    a = p.parse_args(argv)
    failed = False
    if a.wave:
        wave = json.loads(Path(a.wave).read_text(encoding="utf-8"))
        for s1, s2, x, y in overlaps(wave):
            print(f"FAIL {s1} owns {x} and {s2} owns {y}: overlapping ownership")
            failed = True
    if a.base:
        for path, why in violations(changed_files(a.repo, a.base), a.owns, a.report, a.shared):
            print(f"FAIL {path}: {why}")
            failed = True
    elif not a.wave:
        p.error("give --base and/or --wave")
    if not failed:
        print("PASS slice ownership")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

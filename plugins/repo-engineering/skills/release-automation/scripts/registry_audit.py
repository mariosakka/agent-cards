#!/usr/bin/env python3
"""Audit npm packages on the registry: publish order, `latest`, and one shared version across a family.

Usage: registry_audit.py <package> [<package> ...] [--registry https://registry.npmjs.org] [--expect-version X.Y.Z] [--no-family]

Checks per package: `latest` exists and is the highest stable version; no version was published after a higher one
(a rollback by order); with --expect-version, `latest` equals it. With several packages (unless --no-family): every `latest`
is the same and every package lists the same versions. Reads the registry directly with no-cache headers, so a stale
`npm view` packument cannot hide a fresh publish. Exit 0 clean, 1 problems."""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request


def key(version: str):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+.*)?", version)
    if not m:
        raise ValueError(f"not a semver version: {version!r}")
    pre = [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in m.group(4).split(".")] if m.group(4) else None
    # a release sorts above its own prereleases
    return (int(m[1]), int(m[2]), int(m[3]), 1 if pre is None else 0, pre or [])


def fetch(registry: str, name: str) -> dict:
    url = f"{registry.rstrip('/')}/{urllib.parse.quote(name, safe='@')}"
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "Accept": "application/json", "User-Agent": "registry-audit"})
    with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 - the registry URL is the caller's choice
        return json.load(r)


def audit_one(name: str, doc: dict, expect: str | None = None) -> list[str]:
    out = []
    versions = [v for v in doc.get("versions", {})]
    latest = doc.get("dist-tags", {}).get("latest")
    if not latest or latest not in versions:
        return [f"{name}: no usable `latest` dist-tag"]
    stable = [v for v in versions if "-" not in v]
    if stable and max(stable, key=key) != latest:
        out.append(f"{name}: latest is {latest} but the highest stable version is {max(stable, key=key)}")
    times = doc.get("time", {})
    timed = sorted((v for v in versions if v in times), key=lambda v: times[v])
    seen_max = None
    for v in timed:
        if seen_max is not None and key(v) < key(seen_max):
            out.append(f"{name}: {v} was published after {seen_max} (published lower after higher)")
        if seen_max is None or key(v) > key(seen_max):
            seen_max = v
    if expect and latest != expect:
        out.append(f"{name}: latest is {latest}, expected {expect}")
    return out


def audit(docs: dict[str, dict], expect: str | None = None, family: bool = True) -> list[str]:
    out = [p for name, doc in docs.items() for p in audit_one(name, doc, expect)]
    if family and len(docs) > 1:
        latests = {n: d.get("dist-tags", {}).get("latest") for n, d in docs.items()}
        if len(set(latests.values())) > 1:
            out.append("family: `latest` differs: " + ", ".join(f"{n}={v}" for n, v in latests.items()))
        sets = {n: frozenset(d.get("versions", {})) for n, d in docs.items()}
        base = next(iter(sets.values()))
        for n, s in sets.items():
            if s != base:
                out.append(f"family: {n} lists different versions (missing {sorted(base - s, key=key)}, extra {sorted(s - base, key=key)})")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("packages", nargs="+")
    ap.add_argument("--registry", default="https://registry.npmjs.org")
    ap.add_argument("--expect-version")
    ap.add_argument("--no-family", action="store_true")
    a = ap.parse_args(argv)
    docs = {}
    for name in a.packages:
        try:
            docs[name] = fetch(a.registry, name)
        except Exception as e:  # network or 404: report it as a finding
            print(f"FAIL {name}: {e}")
            return 1
    problems = audit(docs, a.expect_version, not a.no_family)
    for p in problems:
        print("FAIL", p)
    if not problems:
        print(f"PASS {len(docs)} package(s): order, latest" + (", family" if len(docs) > 1 and not a.no_family else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

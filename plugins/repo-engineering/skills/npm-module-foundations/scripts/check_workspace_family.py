#!/usr/bin/env python3
"""Check a multi-package npm repository (core + node + framework wrappers).

Usage: check_workspace_family.py <repo-root> [--independent]

Reads the root `workspaces` and checks each public package: one scope, one
version (unless --independent), internal dependencies use `*` or `workspace:`,
LICENSE and README present, `files` allowlist (not for ng-packagr packages, which publish `dist/`), `publishConfig.access` for scoped
names, a `check:pack` script, and, when release-please-config.json exists, that its
`extra-files` bump every package version. Standard library only. Exit 1 on failure.
"""
import argparse
import json
import sys
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def workspace_dirs(root):
    ws = load(root / "package.json").get("workspaces") or []
    ws = ws.get("packages", []) if isinstance(ws, dict) else ws
    dirs = []
    for pattern in ws:
        if pattern.endswith("/*"):
            dirs += sorted(p for p in (root / pattern[:-2]).glob("*") if (p / "package.json").is_file())
        elif (root / pattern / "package.json").is_file():
            dirs.append(root / pattern)
    return dirs


def check(root, independent=False):
    dirs = workspace_dirs(root)
    if not dirs:
        return ["no workspace packages found"]
    pkgs = {d: load(d / "package.json") for d in dirs}
    public = {d: p for d, p in pkgs.items() if not p.get("private")}
    names = {p["name"] for p in public.values()}
    errors = []
    scopes = {n.split("/")[0] for n in names if n.startswith("@")}
    if len(scopes) > 1 or (scopes and any(not n.startswith("@") for n in names)):
        errors.append(f"packages must share one scope, found: {sorted(names)}")
    versions = {p.get("version") for p in public.values()}
    if not independent and len(versions) > 1:
        errors.append(f"versions differ (lockstep expected): {sorted(map(str, versions))}")
    for d, p in public.items():
        label = p["name"]
        for f in ("LICENSE", "README.md"):
            if not (d / f).is_file():
                errors.append(f"{label}: {f} missing")
        built = (d / "ng-package.json").is_file()  # ng-packagr publishes dist/, which carries its own file list
        if not p.get("files") and not built:
            errors.append(f"{label}: 'files' allowlist missing")
        if p["name"].startswith("@") and (p.get("publishConfig") or {}).get("access") != "public":
            errors.append(f"{label}: publishConfig.access must be 'public' for a scoped package")
        if "check:pack" not in (p.get("scripts") or {}):
            errors.append(f"{label}: 'check:pack' script missing")
        for section in ("dependencies", "peerDependencies"):
            for dep, spec in (p.get(section) or {}).items():
                if dep in names and not (spec == "*" or spec.startswith("workspace:")):
                    errors.append(f"{label}: internal {section[:-12] or 'dependency'} '{dep}' is '{spec}', use '*' or 'workspace:*'")
    cfg = root / "release-please-config.json"
    if cfg.is_file() and not independent:
        covered = {e.get("path") for pk in load(cfg).get("packages", {}).values() for e in pk.get("extra-files", []) if isinstance(e, dict)}
        for d in public:
            rel = f"{d.relative_to(root).as_posix()}/package.json"
            if rel not in covered:
                errors.append(f"release-please extra-files misses {rel}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root")
    parser.add_argument("--independent", action="store_true", help="packages version separately")
    args = parser.parse_args()
    root = Path(args.root)
    if not (root / "package.json").is_file():
        parser.error(f"no package.json in {root}")
    errors = check(root, args.independent)
    print(f"{'FAIL' if errors else 'PASS'} workspace family")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

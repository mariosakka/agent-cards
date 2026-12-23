#!/usr/bin/env python3
"""Enforce npm-module-foundations rules on a package directory.

Usage: check_npm_package.py <package-dir> [--skip-foundations]

Step 1 (gate): the sibling repo-foundations skill must be installed, and its
foundations_gate.py must pass. Nothing else runs until
they do, so repo-foundations always comes first. Set REPO_FOUNDATIONS_DIR to use
another copy of the skill.
Step 2: package.json, exports, files, engines, lockfile and peer-dependency rules,
and the README (present, and identical to the repository README).
Standard library only. Exit 1 on any failure.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REQUIRED_FIELDS = ("name", "version", "description", "license", "repository", "homepage", "bugs", "keywords", "author")
OPTIONAL_PEERS = ("react", "react-dom", "vue", "svelte", "preact", "solid-js")


def foundations_dir():
    override = os.environ.get("REPO_FOUNDATIONS_DIR")
    return Path(override) if override else Path(__file__).resolve().parents[2] / "repo-foundations"


def run_gate(repo):
    """Run the repo-foundations gate script; return a list of failures."""
    skill = foundations_dir()
    path = skill / "scripts" / "foundations_gate.py"
    if not path.is_file():
        return [f"repo-foundations skill not found at {skill}: install and apply it first (foundations_gate.py missing)"]
    result = subprocess.run([sys.executable, str(path), str(repo)], capture_output=True, text=True)
    if result.returncode == 0:
        return []
    lines = [line.strip("- ").strip() for line in result.stdout.splitlines() if line.startswith("  - ")]
    return ["repo-foundations gate failed: " + "; ".join(lines or [result.stdout.strip()])]


def type_first(conditions, path):
    errors = []
    if isinstance(conditions, dict):
        keys = list(conditions)
        if "types" in keys and keys[0] != "types":
            errors.append(f"exports {path}: 'types' must be the first condition")
        for key, value in conditions.items():
            errors += type_first(value, f"{path}.{key}")
    return errors


def check_package(directory):
    errors = []
    manifest = directory / "package.json"
    if not manifest.is_file():
        return ["package.json missing"]
    pkg = json.loads(manifest.read_text(encoding="utf-8"))
    errors += [f"package.json: '{f}' missing" for f in REQUIRED_FIELDS if not pkg.get(f)]
    if not pkg.get("exports"):
        errors.append("package.json: 'exports' map missing")
    else:
        errors += type_first(pkg["exports"], "")
    if not pkg.get("files"):
        errors.append("package.json: 'files' allowlist missing")
    if (directory / ".npmignore").exists():
        errors.append(".npmignore present: use the 'files' allowlist instead")
    if not (pkg.get("engines") or {}).get("node"):
        errors.append("package.json: 'engines.node' missing")
    if pkg.get("type") not in ("module", "commonjs"):
        errors.append("package.json: 'type' must be explicit ('module' or 'commonjs')")
    if not (pkg.get("scripts") or {}).get("test"):
        errors.append("package.json: scripts.test missing (registries such as npm.io flag packages with no tests)")
    if pkg.get("type") == "module":
        errors += [f"package.json: top-level '{f}' missing (registries such as npm.io read it; keep it next to 'exports')" for f in ("main", "module", "types") if not pkg.get(f)]
    if not (directory / "package-lock.json").is_file():
        errors.append("package-lock.json missing: commit the lockfile and use npm ci")
    meta = pkg.get("peerDependenciesMeta") or {}
    for peer in (pkg.get("peerDependencies") or {}):
        if peer in OPTIONAL_PEERS and not (meta.get(peer) or {}).get("optional"):
            errors.append(f"peer '{peer}' should be optional (peerDependenciesMeta.{peer}.optional)")
    return errors


def find_readme(directory):
    return next((p for p in sorted(directory.iterdir()) if p.is_file() and p.name.lower() == "readme.md"), None)


def repo_root(directory):
    for parent in (directory, *directory.resolve().parents):
        if (parent / ".git").exists():
            return parent
    return directory.resolve()


def check_readme(directory, root=None):
    """The package README must exist and equal the repository README."""
    readme = find_readme(directory)
    if not readme:
        return ["README.md missing in the package directory"]
    root = Path(root) if root else repo_root(directory)
    if root.resolve() == directory.resolve():
        return []
    repo_readme = find_readme(root)
    if repo_readme and readme.read_bytes().replace(b"\r\n", b"\n") != repo_readme.read_bytes().replace(b"\r\n", b"\n"):
        return [f"package README differs from the repository README ({repo_readme.name}): "
                "copy it in prepack, commit the copy, and keep one source"]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    parser.add_argument("--skip-foundations", action="store_true", help="skip the repo-foundations gate (tests only)")
    args = parser.parse_args()
    directory = Path(args.directory)
    if not directory.is_dir():
        parser.error(f"not a directory: {directory}")
    if not args.skip_foundations:
        gate = run_gate(directory)
        if gate:
            print("FAIL repo-foundations gate")
            for failure in gate:
                print(f"  - {failure}")
            return 1
        print("PASS repo-foundations gate")
    errors = check_package(directory) + check_readme(directory)
    print(f"{'FAIL' if errors else 'PASS'} npm package rules")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

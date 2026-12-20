#!/usr/bin/env python3
"""Local release preparation: bump versions and CHANGELOG from conventional commits.

release_prepare.py [patch|minor|major] [--dry-run] [--check]; the bump is inferred when omitted.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

GROUPS = {"feat": "New", "perf": "Improved", "refactor": "Improved", "fix": "Fixed"}
COMMIT = re.compile(r"^(\w+)(?:\(([^)]*)\))?(!)?:\s*(.+)$")


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def commits_since_release(repo):
    tag = git(repo, "describe", "--tags", "--abbrev=0", check=False).strip()
    rng = [f"{tag}..HEAD"] if tag else []
    return tag, [s for s in git(repo, "log", *rng, "--format=%s%x1f%b%x1e").split("\x1e") if s.strip()]


def classify(raw):
    """-> (group or None, text, breaking) for one 'subject\\x1fbody' record."""
    subject, _, body = raw.strip().partition("\x1f")
    m = COMMIT.match(subject)
    if not m:
        return None, subject, False
    kind, scope, bang, text = m.groups()
    breaking = bool(bang) or "BREAKING CHANGE" in body
    return GROUPS.get(kind), (f"{scope}: {text}" if scope else text), breaking


def infer_bump(records):
    if any(classify(r)[2] for r in records):
        return "major"
    matches = (COMMIT.match(r.split("\x1f")[0].strip()) for r in records)
    return "minor" if any(m and m.group(1) == "feat" for m in matches) else "patch"


def bump_version(version, bump):
    major, minor, patch = (int(x) for x in version.split("."))
    return {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0"}.get(bump, f"{major}.{minor}.{patch + 1}")


def manifests(repo):
    found = [repo / "VERSION"] if (repo / "VERSION").exists() else []
    return found + [p for p in (repo / "package.json",) if p.exists()]


def read_version(path):
    return path.read_text(encoding="utf-8").strip() if path.name == "VERSION" else json.loads(
        path.read_text(encoding="utf-8"))["version"]


def write_version(path, version):
    if path.name == "VERSION":
        path.write_text(version + "\n", encoding="utf-8")
    else:
        path.write_text(re.sub(r'("version"\s*:\s*")[^"]+', rf"\g<1>{version}",
                               path.read_text(encoding="utf-8"), count=1), encoding="utf-8")


def parity(repo):
    versions = {p.name: read_version(p) for p in manifests(repo)}
    return versions if len(set(versions.values())) <= 1 else None, versions


def notes(records, version, today):
    sections = {}
    for record in records:
        group, text, _ = classify(record)
        if group:
            sections.setdefault(group, []).append(text)
    lines = [f"## {version} ({today})", ""]
    for group in ("New", "Improved", "Fixed"):
        if group in sections:
            lines += [f"### {group}", *(f"- {t}" for t in sections[group]), ""]
    return "\n".join(lines)


def prepare(repo, bump=None, dry_run=False, today=None):
    repo = Path(repo)
    ok, versions = parity(repo)
    if ok is None:
        raise SystemExit(f"version manifests disagree: {versions}")
    if not versions:
        raise SystemExit("no VERSION or package.json manifest found")
    tag, records = commits_since_release(repo)
    if not records:
        raise SystemExit("no commits since the last release")
    new = bump_version(next(iter(versions.values())), bump or infer_bump(records))
    changelog = repo / "CHANGELOG.md"
    existing = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n"
    if git(repo, "tag", "--list", f"v{new}").strip() or re.search(rf"^## \[?{re.escape(new)}\b", existing, re.M):
        raise SystemExit(f"version {new} already exists; refusing to duplicate it")
    entry = notes(records, new, today or datetime.date.today().isoformat())
    if not dry_run:
        for path in manifests(repo):
            write_version(path, new)
        head, _, rest = existing.partition("\n")
        changelog.write_text(f"{head}\n\n{entry}\n{rest.lstrip()}", encoding="utf-8")
        if parity(repo)[0] is None:
            raise SystemExit("version parity check failed after update")
    return new, entry


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bump", nargs="?", choices=["patch", "minor", "major"])
    p.add_argument("--repo", default=".")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", action="store_true", help="only verify manifest version parity")
    a = p.parse_args(argv)
    if a.check:
        ok, versions = parity(Path(a.repo))
        print(("PASS" if ok else "FAIL") + f" version parity {versions}")
        return 0 if ok else 1
    new, entry = prepare(a.repo, a.bump, a.dry_run)
    print(("DRY RUN " if a.dry_run else "") + f"{new}\n\n{entry}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

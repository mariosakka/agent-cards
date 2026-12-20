#!/usr/bin/env python3
"""Docs-and-indexes check: folder hygiene, index completeness, link integrity, tools index, known issues.

Code-to-doc inventories (modules, components, public API, generated docs) are project specific:
add them next to this script. Exit 1 when any invariant fails.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKIP = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".verify"}
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
KI_DEF = re.compile(r"^(?:#+\s*|\|\s*)(KI-\d+)\b", re.M)
KI_REF = re.compile(r"\bKI-\d+\b")
LOOSE_OK = {"index.md", "readme.md"}


def walk(root):
    for path in sorted(root.rglob("*")):
        if path.is_file() and not SKIP & set(path.relative_to(root).parts):
            yield path


def rel(root, path):
    return path.relative_to(root).as_posix()


def read(path):
    return path.read_text(encoding="utf-8", errors="ignore")


def links(path):
    for target in LINK.findall(FENCE.sub("", read(path))):
        if not target.startswith(("http:", "https:", "mailto:", "#")):
            yield target.split("#")[0]


def check_hygiene(root, files):
    out = []
    for f in files:
        r = rel(root, f).split("/")
        if len(r) == 2 and r[0] == "docs" and r[1].lower() not in LOOSE_OK:
            out.append(f"loose file under docs/: {r[1]}")
        if len(r) == 2 and r[0] == "scripts" and r[1].lower() not in {"readme.md"}:
            out.append(f"loose script under scripts/: {r[1]}")
    return out


def check_indexes(root, files):
    out = []
    docs = [f for f in files if rel(root, f).startswith("docs/") and f.suffix == ".md"]
    for folder in sorted({f.parent for f in docs if f.parent != root / "docs"}):
        siblings = [f for f in docs if f.parent == folder and f.name.lower() != "readme.md"]
        readme = folder / "README.md"
        if not readme.exists():
            out.append(f"{rel(root, folder)}/ has no README.md index")
            continue
        text = read(readme)
        out += [f"{rel(root, readme)} does not list {s.name}" for s in siblings if s.name not in text]
    index = next((root / "docs" / n for n in ("index.md", "README.md") if (root / "docs" / n).exists()), None)
    if index:
        linked = {(index.parent / t).resolve() for t in links(index)}
        wanted = [f for f in docs if f != index]
        wanted += [f for f in files if f.name.lower() == "readme.md" and f.parent != root
                   and not rel(root, f).startswith("docs/")]
        out += [f"{rel(root, index)} does not link {rel(root, f)}" for f in wanted if f.resolve() not in linked]
    return out


def check_links(root, files):
    out = []
    for f in files:
        r = rel(root, f)
        if f.suffix != ".md" or not (r.startswith("docs/") or "/" not in r):
            continue
        for target in links(f):
            resolved = (f.parent / target).resolve()
            if not target or root.resolve() not in (resolved, *resolved.parents) or not resolved.exists():
                out.append(f"{r}: broken link {target or '(empty)'}")
    return out


def check_tools_index(root, files):
    index = next((f for f in files if f.name.lower() == "dev-tools.md"), None)
    if not index:
        return []
    text = read(index)
    names = [f.name for f in files if rel(root, f).startswith("scripts/") and f.suffix in
             {".py", ".sh", ".ps1", ".ts", ".js", ".mjs"} and not f.name.startswith(("test_", "__"))]
    package = root / "package.json"
    if package.exists():
        names += list(json.loads(read(package)).get("scripts", {}))
    return [f"{rel(root, index)} does not document {n}" for n in sorted(set(names)) if n not in text]


def check_known_issues(root, files):
    register = next((f for f in files if f.name.lower() in {"known-issues.md", "known_issues.md"}), None)
    if not register:
        return []
    ids = KI_DEF.findall(read(register))
    out = [f"duplicate known-issue ID {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for f in files:
        if f == register or f.suffix in {".png", ".jpg", ".pdf", ".zip", ".pyc"}:
            continue
        if rel(root, f).startswith(("src/", "scripts/", "docs/")):
            out += [f"{rel(root, f)}: dangling reference {i}" for i in sorted(set(KI_REF.findall(read(f)))) if i not in ids]
    return out


def run(root):
    root = Path(root).resolve()
    files = list(walk(root))
    return (check_hygiene(root, files) + check_indexes(root, files) + check_links(root, files)
            + check_tools_index(root, files) + check_known_issues(root, files))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", nargs="?", default=".")
    errors = run(p.parse_args(argv).repo)
    print("\n".join(f"FAIL {e}" for e in errors) or "PASS docs and indexes")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

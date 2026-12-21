#!/usr/bin/env python3
"""Check a repository's public open-source surface.

Usage: check_open_source_files.py <repo>

Requires LICENSE, README.md, CONTRIBUTING.md, SECURITY.md, CODE_OF_CONDUCT.md,
an issue template and a PR template, a .gitignore covering agent working folders,
and (when the repo is a git checkout) that no agent working-state folder is tracked.
Standard library only. Exit 1 on any failure.
"""
import subprocess
import sys
from pathlib import Path

FILES = ("LICENSE", "README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md")
AGENT_DIRS = (".claude", ".codex", ".gemini", ".cursor", ".windsurf", ".superpowers")


def exists_any(repo, *names):
    return any((repo / n).exists() for n in names)


def check(repo):
    errors = []
    for name in FILES:
        stem = name.removesuffix(".md")
        if not exists_any(repo, name, f".github/{name}", f"docs/{name}", f"{stem}.md", f"{stem}.txt", "COPYING" if stem == "LICENSE" else name):
            errors.append(f"{name} missing")
    if not exists_any(repo, ".github/ISSUE_TEMPLATE", ".github/ISSUE_TEMPLATE.md"):
        errors.append("issue template missing (.github/ISSUE_TEMPLATE/)")
    if not exists_any(repo, ".github/pull_request_template.md", ".github/PULL_REQUEST_TEMPLATE.md", "pull_request_template.md"):
        errors.append("pull request template missing (.github/pull_request_template.md)")
    ignore = repo / ".gitignore"
    text = ignore.read_text(encoding="utf-8", errors="ignore") if ignore.is_file() else ""
    if not ignore.is_file():
        errors.append(".gitignore missing")
    else:
        missing = [d for d in AGENT_DIRS if d not in text]
        if missing:
            errors.append(f".gitignore does not cover agent folders: {', '.join(missing)}")
    if (repo / ".git").exists():
        out = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True)
        tracked = sorted({p.split("/")[0] for p in out.stdout.splitlines() if p.split("/")[0] in AGENT_DIRS})
        if tracked:
            errors.append(f"agent working state is tracked: {', '.join(tracked)} (git rm -r --cached, with authorization)")
    return errors


def main(argv):
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print(__doc__)
        return 2
    errors = check(Path(argv[1]))
    print(f"{'FAIL' if errors else 'PASS'} open-source files")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

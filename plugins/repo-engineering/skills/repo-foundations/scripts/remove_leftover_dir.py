#!/usr/bin/env python3
"""Remove a leftover folder (typically an agent worktree's `node_modules`) without following links out of it.

Usage: remove_leftover_dir.py <dir> --inside <root> [--delete]

Dry run by default: lists the links (symlinks, Windows junctions) and where they point. It refuses when the folder is not
inside --inside, is still a registered git worktree, or contains a link whose target is outside the folder; deleting
through such a link could remove real files. With --delete it unlinks every link first, then removes the rest.
Exit 0 done or dry-run clean, 1 refused."""
import argparse
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path


def is_link(p: str) -> bool:
    if os.path.islink(p):
        return True
    try:
        return bool(os.lstat(p).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)  # Windows junctions and symlinks
    except AttributeError:
        return False


def find_links(root: Path) -> list[Path]:
    found = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in dirnames + filenames:
            p = os.path.join(dirpath, name)
            if is_link(p):
                found.append(Path(p))
        dirnames[:] = [d for d in dirnames if not is_link(os.path.join(dirpath, d))]
    return found


def inside(child: Path, parent: Path) -> bool:
    return child == parent or parent in child.parents


def registered_worktrees(cwd: Path) -> set[Path]:
    out = subprocess.run(["git", "-C", str(cwd), "worktree", "list", "--porcelain"], capture_output=True, text=True, encoding="utf-8")
    return {Path(line[9:]).resolve() for line in out.stdout.splitlines() if line.startswith("worktree ")} if out.returncode == 0 else set()


def plan(target: Path, root: Path) -> tuple[list[Path], list[str]]:
    """(links to unlink first, reasons to refuse)."""
    target, root = target.resolve(), root.resolve()
    if not target.is_dir():
        return [], [f"{target} is not a directory"]
    refuse = []
    if target == root or not inside(target, root):
        refuse.append(f"{target} is not inside {root}")
    if target in registered_worktrees(target):
        refuse.append(f"{target} is still a registered git worktree: run `git worktree remove` first")
    links = find_links(target)
    for link in links:
        dest = Path(os.path.realpath(link))
        if not inside(dest, target):
            refuse.append(f"{link} points outside the folder, to {dest}")
    return links, refuse


def remove(target: Path, links: list[Path]) -> None:
    for link in links:  # unlink the link itself, never its target
        if os.path.islink(link) or not os.path.isdir(link):
            os.unlink(link)
        else:
            os.rmdir(link)  # a junction: rmdir removes the link without touching the target
    shutil.rmtree(target)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--inside", required=True)
    ap.add_argument("--delete", action="store_true")
    a = ap.parse_args(argv)
    target = Path(a.dir)
    links, refuse = plan(target, Path(a.inside))
    for r in refuse:
        print("REFUSE", r)
    if refuse:
        return 1
    print(f"{len(links)} link(s), all pointing inside {target}")
    if not a.delete:
        print("DRY RUN: add --delete to remove")
        return 0
    remove(target.resolve(), links)
    print(f"REMOVED {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

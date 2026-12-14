#!/usr/bin/env python3
"""Worktree lifecycle for parallel agents: new, sync, verify, clean (clean refuses unsafe removal)."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


class WorktreeError(Exception):
    pass


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise WorktreeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def default_base(repo):
    out = git(repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD", check=False).strip()
    if out:
        return out
    for name in ("main", "master"):
        if git(repo, "rev-parse", "--verify", "-q", name, check=False).strip():
            return name
    raise WorktreeError("cannot detect the base branch; pass --base")


def locate(repo, name, root=None):
    repo = Path(repo).resolve()
    root = Path(root) if root else repo.parent / f"{repo.name}.worktrees"
    return repo, root / name, f"slice/{name}"


def active_process(path):
    """True when a process uses the folder. shortcut: macOS has neither /proc nor a rename lock, so it is blind there."""
    path = Path(path).resolve()
    proc = Path("/proc")
    if proc.is_dir():
        for d in proc.iterdir():
            if not d.name.isdigit() or int(d.name) == os.getpid():
                continue
            try:
                cwd = Path(os.readlink(d / "cwd"))
            except OSError:
                continue
            if cwd == path or path in cwd.parents:
                return True
        return False
    probe = path.with_name(path.name + ".probe")  # Windows refuses to rename a folder in use
    try:
        os.rename(path, probe)
        os.rename(probe, path)
        return False
    except OSError:
        return True


def problems(repo, wt, branch, base, inspected=False):
    found = []
    if active_process(wt):
        found.append("a process is still using the worktree")
    status = git(wt, "status", "--porcelain", "--ignored").splitlines()
    tracked = [s for s in status if not s.startswith(("??", "!!"))]
    loose = [s for s in status if s.startswith(("??", "!!"))]
    if tracked:
        found.append(f"uncommitted changes: {len(tracked)} file(s)")
    if loose and not inspected:
        found.append(f"untracked/ignored files not inspected ({len(loose)}): "
                     + ", ".join(s[3:] for s in loose[:5]) + "; inspect, then pass --inspected")
    ahead = int(git(repo, "rev-list", "--count", f"{base}..{branch}").strip() or 0)
    if ahead:
        found.append(f"{ahead} commit(s) on {branch} are not in {base}")
    return found


def new(repo, name, base=None, root=None):
    repo, wt, branch = locate(repo, name, root)
    wt.parent.mkdir(parents=True, exist_ok=True)
    git(repo, "worktree", "add", "-b", branch, str(wt), base or default_base(repo))
    return wt


def sync(repo, name, base=None, root=None):
    repo, wt, _ = locate(repo, name, root)
    if git(wt, "status", "--porcelain", "--untracked-files=no").strip():
        raise WorktreeError("worktree has uncommitted changes; commit first")
    git(wt, "merge", "--no-edit", base or default_base(repo))


def verify(repo, name, base=None, root=None, inspected=False):
    repo, wt, branch = locate(repo, name, root)
    return problems(repo, wt, branch, base or default_base(repo), inspected)


def clean(repo, name, base=None, root=None, inspected=False):
    repo, wt, branch = locate(repo, name, root)
    found = problems(repo, wt, branch, base or default_base(repo), inspected)
    if found:
        raise WorktreeError("refusing to remove: " + "; ".join(found))
    git(repo, "worktree", "remove", *(["--force"] if inspected else []), str(wt))
    notes = [git(repo, "worktree", "prune", "--dry-run", "--verbose").strip()]
    git(repo, "worktree", "prune")
    if wt.exists():
        try:
            wt.rmdir()
        except OSError:
            notes.append(f"empty folder {wt} is locked (common on Windows); remove it later")
    return [n for n in notes if n]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["new", "sync", "verify", "clean"])
    p.add_argument("name")
    p.add_argument("--repo", default=".")
    p.add_argument("--base")
    p.add_argument("--root", help="worktree root; default <repo>.worktrees beside the repo")
    p.add_argument("--inspected", action="store_true",
                   help="I inspected the untracked/ignored files; allow their removal")
    a = p.parse_args(argv)
    try:
        if a.command == "new":
            print(new(a.repo, a.name, a.base, a.root))
        elif a.command == "sync":
            sync(a.repo, a.name, a.base, a.root)
        elif a.command == "verify":
            found = verify(a.repo, a.name, a.base, a.root, a.inspected)
            print("\n".join(f"FAIL {f}" for f in found) or "PASS safe to clean")
            return 1 if found else 0
        else:
            print("\n".join(clean(a.repo, a.name, a.base, a.root, a.inspected)) or "removed")
    except WorktreeError as error:
        print(f"FAIL {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "remove_leftover_dir.py"
spec = importlib.util.spec_from_file_location("remove_leftover_dir", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def link(target: Path, at: Path):
    """A directory link: a symlink on POSIX, a junction on Windows."""
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", str(at), str(target)], capture_output=True, text=True)
        if r.returncode:
            pytest.skip("cannot create a junction here")
    else:
        os.symlink(target, at, target_is_directory=True)


def test_removes_a_folder_whose_links_stay_inside(tmp_path):
    root = tmp_path / "worktrees"; (root / "w" / "node_modules" / "pkg").mkdir(parents=True); (root / "w" / "packages").mkdir()
    (root / "w" / "packages" / "a.txt").write_text("x")
    link(root / "w" / "packages", root / "w" / "node_modules" / "pkg" / "self")
    assert mod.main([str(root / "w"), "--inside", str(root)]) == 0  # dry run
    assert (root / "w").exists()
    assert mod.main([str(root / "w"), "--inside", str(root), "--delete"]) == 0
    assert not (root / "w").exists() and root.exists()


def test_refuses_a_link_that_points_outside_and_never_touches_the_target(tmp_path):
    root = tmp_path / "worktrees"; (root / "w").mkdir(parents=True)
    precious = tmp_path / "precious"; precious.mkdir(); (precious / "keep.txt").write_text("keep")
    link(precious, root / "w" / "out")
    assert mod.main([str(root / "w"), "--inside", str(root), "--delete"]) == 1
    assert (precious / "keep.txt").read_text() == "keep" and (root / "w").exists()


def test_refuses_outside_the_root_and_the_root_itself(tmp_path):
    root = tmp_path / "worktrees"; root.mkdir(); other = tmp_path / "other"; other.mkdir()
    assert mod.main([str(other), "--inside", str(root), "--delete"]) == 1
    assert mod.main([str(root), "--inside", str(root), "--delete"]) == 1
    assert other.exists() and root.exists()


def test_refuses_a_registered_git_worktree(tmp_path):
    repo = tmp_path / "repo"; repo.mkdir()
    git = lambda *a, cwd=repo: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True)
    git("init", "-q"); git("-c", "user.email=a@b", "-c", "user.name=n", "commit", "--allow-empty", "-qm", "init")
    root = tmp_path / "worktrees"; root.mkdir()
    git("worktree", "add", "-q", str(root / "w"), "-b", "wt")
    assert mod.main([str(root / "w"), "--inside", str(root), "--delete"]) == 1
    assert (root / "w").exists()

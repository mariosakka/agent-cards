import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # importlib mode does not add it
from rf_support import git, repo  # noqa: E402,F401  (also puts scripts/ on sys.path)
import pytest

import worktree


@pytest.fixture
def slice_(repo, tmp_path):
    root = tmp_path / "wts"
    wt = worktree.new(repo, "s1", "main", root)
    git(wt, "config", "user.email", "t@example.com")
    git(wt, "config", "user.name", "t")
    return repo, root, wt


def call(fn, repo, root, **kw):
    return fn(repo, "s1", "main", root, **kw)


def test_new_creates_worktree_outside_the_repo(slice_):
    repo, root, wt = slice_
    assert wt.is_dir() and repo not in wt.parents


def test_clean_removes_a_safe_worktree(slice_):
    repo, root, wt = slice_
    call(worktree.clean, repo, root)
    assert not wt.exists()


def test_clean_refuses_uncommitted_changes(slice_):
    repo, root, wt = slice_
    (wt / "a.txt").write_text("changed", encoding="utf-8")
    with pytest.raises(worktree.WorktreeError, match="uncommitted"):
        call(worktree.clean, repo, root)
    assert wt.exists()


def test_clean_refuses_unmerged_commits(slice_):
    repo, root, wt = slice_
    (wt / "n.txt").write_text("n", encoding="utf-8")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "work")
    with pytest.raises(worktree.WorktreeError, match="not in main"):
        call(worktree.clean, repo, root, inspected=True)
    assert wt.exists()


def test_clean_refuses_uninspected_untracked_files_until_authorized(slice_):
    repo, root, wt = slice_
    (wt / "scratch.txt").write_text("keep?", encoding="utf-8")
    with pytest.raises(worktree.WorktreeError, match="not inspected"):
        call(worktree.clean, repo, root)
    assert (wt / "scratch.txt").exists()
    call(worktree.clean, repo, root, inspected=True)
    assert not wt.exists()


def test_clean_refuses_when_a_process_is_active(slice_, monkeypatch):
    repo, root, wt = slice_
    monkeypatch.setattr(worktree, "active_process", lambda path: True)
    with pytest.raises(worktree.WorktreeError, match="process"):
        call(worktree.clean, repo, root)
    assert wt.exists()


def test_sync_merges_base_and_refuses_dirty_tree(slice_):
    repo, root, wt = slice_
    (repo / "b.txt").write_text("b", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base moves")
    call(worktree.sync, repo, root)
    assert (wt / "b.txt").exists()
    (wt / "a.txt").write_text("dirty", encoding="utf-8")
    with pytest.raises(worktree.WorktreeError):
        call(worktree.sync, repo, root)

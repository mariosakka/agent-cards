import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # importlib mode does not add it
from rf_support import git, repo  # noqa: E402,F401  (also puts scripts/ on sys.path)
import check_slice_ownership as cso


def test_violations_flag_unowned_and_shared_paths_but_allow_report():
    bad = cso.violations(["src/a/x.py", "src/b/y.py", "lock.json", "docs/s.md"],
                         owns=["src/a"], report="docs/s.md", shared=["lock.json"])
    assert [p for p, _ in bad] == ["src/b/y.py", "lock.json"]


def test_owner_prefix_must_match_whole_folder():
    assert cso.violations(["src/ab/x.py"], owns=["src/a"])


def test_overlapping_wave_slices_are_found_but_siblings_are_not():
    assert cso.overlaps({"a": ["src/x"], "b": ["src/x/y.py"]})
    assert cso.overlaps({"a": ["src/x/y.py"], "b": ["src/x"]})
    assert not cso.overlaps({"a": ["src/x"], "b": ["src/xy"]})


def test_cli_checks_git_diff_against_base(repo, capsys):
    git(repo, "switch", "-q", "-c", "slice")
    (repo / "own").mkdir()
    (repo / "own" / "f.txt").write_text("1", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "x")
    assert cso.main(["--repo", str(repo), "--base", "main", "--owns", "own"]) == 0
    (repo / "other.txt").write_text("1", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "y")
    assert cso.main(["--repo", str(repo), "--base", "main", "--owns", "own"]) == 1
    assert "other.txt" in capsys.readouterr().out

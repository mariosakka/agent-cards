import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # importlib mode does not add it
from rf_support import git, repo  # noqa: E402,F401  (also puts scripts/ on sys.path)
import pytest

import release_prepare as rp


def commit(repo, message):
    (repo / "f.txt").write_text(message, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def released(repo):
    (repo / "VERSION").write_text("1.2.3\n", encoding="utf-8")
    (repo / "package.json").write_text('{\n  "version": "1.2.3"\n}\n', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "chore: release 1.2.3")
    git(repo, "tag", "v1.2.3")
    return repo


def test_bump_inferred_from_commits(released):
    commit(released, "fix(core): crash")
    assert rp.infer_bump(rp.commits_since_release(released)[1]) == "patch"
    commit(released, "feat: add thing")
    assert rp.infer_bump(rp.commits_since_release(released)[1]) == "minor"
    commit(released, "refactor!: drop api")
    assert rp.infer_bump(rp.commits_since_release(released)[1]) == "major"


def test_prepare_updates_manifests_and_changelog_grouped(released):
    commit(released, "feat(ui): new panel")
    commit(released, "fix: crash on save")
    commit(released, "chore: tidy")
    new, entry = rp.prepare(released, today="2026-01-01")
    assert new == "1.3.0"
    assert "### New\n- ui: new panel" in entry and "### Fixed\n- crash on save" in entry and "tidy" not in entry
    assert (released / "VERSION").read_text(encoding="utf-8").strip() == "1.3.0"
    assert '"version": "1.3.0"' in (released / "package.json").read_text(encoding="utf-8")
    assert "## 1.3.0 (2026-01-01)" in (released / "CHANGELOG.md").read_text(encoding="utf-8")
    assert rp.parity(released)[0]


def test_dry_run_changes_nothing(released):
    commit(released, "feat: x")
    rp.prepare(released, dry_run=True)
    assert (released / "VERSION").read_text(encoding="utf-8").strip() == "1.2.3"
    assert not (released / "CHANGELOG.md").exists()


def test_duplicate_version_is_refused(released):
    (released / "CHANGELOG.md").write_text("# Changelog\n\n## 1.2.4 (2025-01-01)\n", encoding="utf-8")
    commit(released, "fix: a")
    with pytest.raises(SystemExit, match="already exists"):
        rp.prepare(released)


def test_disagreeing_manifests_are_refused(released):
    (released / "VERSION").write_text("9.9.9\n", encoding="utf-8")
    commit(released, "fix: a")
    with pytest.raises(SystemExit, match="disagree"):
        rp.prepare(released)

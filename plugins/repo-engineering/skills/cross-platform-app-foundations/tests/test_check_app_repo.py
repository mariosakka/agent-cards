from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_app_repo.py"


def test_clean_repo_passes(py, git_repo):
    result = py(SCRIPT, git_repo.path)
    assert result.returncode == 0, result.stdout


def test_reports_keystore_forbidden_file_and_non_executable_script(py, git_repo):
    for name in ("release.JKS", "export.csv", "build.sh"):
        (git_repo.path / name).write_text("x")
        git_repo("add", name)
    result = py(SCRIPT, git_repo.path, "--forbid", "*.csv")
    assert result.returncode == 1
    for needle in ("release.JKS: must not be tracked", "export.csv: must not be tracked", "build.sh: not executable"):
        assert needle in result.stdout


def test_executable_script_passes(py, git_repo):
    (git_repo.path / "build.sh").write_text("x")
    git_repo("add", "build.sh")
    git_repo("update-index", "--chmod=+x", "build.sh")
    result = py(SCRIPT, git_repo.path)
    assert result.returncode == 0, result.stdout


def test_non_repository_fails(py, tmp_path):
    result = py(SCRIPT, tmp_path)
    assert result.returncode == 1 and "not a git repository" in result.stdout

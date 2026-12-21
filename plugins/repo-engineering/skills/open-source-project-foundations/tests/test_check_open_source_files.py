import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_open_source_files.py"
FILES = ["LICENSE", "README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
         ".github/ISSUE_TEMPLATE/bug.yml", ".github/pull_request_template.md"]
IGNORE = ".claude/\n.codex/\n.gemini/\n.cursor/\n.windsurf/\n.superpowers/\n"


def repo(tmp_path, skip=(), ignore=IGNORE):
    for f in FILES:
        if f not in skip:
            (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / f).write_text("x", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(ignore, encoding="utf-8")
    return tmp_path


def run(root):
    return subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)


def test_complete_surface_passes(tmp_path):
    r = run(repo(tmp_path))
    assert r.returncode == 0, r.stdout


def test_missing_files_and_templates_are_reported(tmp_path):
    out = run(repo(tmp_path, skip=("SECURITY.md", "LICENSE", ".github/pull_request_template.md"))).stdout
    assert "SECURITY.md missing" in out and "LICENSE missing" in out and "pull request template" in out


def test_gitignore_must_cover_agent_folders(tmp_path):
    assert ".claude" in run(repo(tmp_path, ignore="node_modules\n")).stdout


def test_tracked_agent_state_is_reported(tmp_path):
    root = repo(tmp_path)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".claude").mkdir()
    (root / ".claude" / "x.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "-f", ".claude/x.json"], check=True)
    assert "agent working state is tracked: .claude" in run(root).stdout

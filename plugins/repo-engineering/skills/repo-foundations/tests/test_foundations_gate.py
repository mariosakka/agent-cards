from pathlib import Path
import subprocess
import sys

import rf_support  # noqa: F401  (puts scripts/ on sys.path)
import foundations_gate as GATE

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "foundations_gate.py"


def test_bare_repo_fails_with_audit_and_governance_findings(tmp_path):
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    found = GATE.failures(tmp_path)
    assert any(line.startswith("audit:") for line in found)
    assert any("governance (SECURITY.md)" in line for line in found)


def test_cli_exit_code_and_output(tmp_path):
    result = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], capture_output=True, text=True)
    assert result.returncode == 1
    assert "FAIL repo-foundations gate" in result.stdout


def test_this_repository_passes_the_gate():
    root = Path(__file__).resolve().parents[5]
    assert GATE.failures(root) == []

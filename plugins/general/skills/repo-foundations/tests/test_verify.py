import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # importlib mode does not add it
from rf_support import git  # noqa: E402,F401  (also puts scripts/ on sys.path)
import json
import sys

import verify

PY = sys.executable


def write_config(tmp_path, checks, **extra):
    path = tmp_path / "verify.json"
    path.write_text(json.dumps({"report": str(tmp_path / "r" / "report.md"), "checks": checks, **extra}),
                    encoding="utf-8")
    return str(path)


def ok(name, **kw):
    return {"name": name, "cmd": [PY, "-c", "print('3 passed')"], **kw}


def bad(name):
    return {"name": name, "cmd": [PY, "-c", "raise SystemExit(1)"]}


def test_fail_fast_marks_later_checks_not_run(tmp_path, capsys):
    cfg = write_config(tmp_path, [bad("lint"), ok("unit")])
    assert verify.main(["--config", cfg]) == 1
    out = capsys.readouterr().out
    assert "| lint | FAIL" in out and "| unit | NOT RUN" in out


def test_keep_going_runs_everything_and_writes_report(tmp_path, capsys):
    cfg = write_config(tmp_path, [bad("lint"), ok("unit", counts=r"(\d+ passed)")])
    assert verify.main(["--config", cfg, "--keep-going"]) == 1
    out = capsys.readouterr().out
    assert "| unit | PASS" in out and "3 passed" in out
    assert (tmp_path / "r" / "report.md").read_text(encoding="utf-8").startswith("| Check")


def test_e2e_is_skipped_with_a_reason_never_passed(tmp_path, capsys):
    cfg = write_config(tmp_path, [ok("e2e", e2e=True)])
    assert verify.main(["--config", cfg, "--no-e2e"]) == 0
    assert "SKIP (--no-e2e)" in capsys.readouterr().out


def test_e2e_skipped_when_no_relevant_paths_changed():
    cfg = {"base": "origin/main", "e2e_paths": ["src/", "tests/"]}
    assert "no changes under" in verify.e2e_skip_reason(cfg, False, ["docs/a.md"])
    assert verify.e2e_skip_reason(cfg, False, ["src/a.py"]) is None
    assert verify.e2e_skip_reason(cfg, False, None) is None


def test_pr_section_is_replaced_not_duplicated():
    section = "### Verification evidence\n\nNEW\n"
    body = "Intro\n\n### Verification evidence\n\nOLD\n\n### Notes\n\nkeep\n"
    once = verify.replace_section(body, section)
    assert once.count("### Verification evidence") == 1 and "OLD" not in once and "keep" in once
    assert verify.replace_section(once, section) == once
    assert verify.replace_section("Intro", section).count("### Verification evidence") == 1
    dup = verify.replace_section(body + "\n### Verification evidence\n\nOLD2\n", section)
    assert dup.count("### Verification evidence") == 1 and "OLD2" not in dup

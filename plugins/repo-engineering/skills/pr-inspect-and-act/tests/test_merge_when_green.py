import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "merge_when_green.py"
spec = importlib.util.spec_from_file_location("merge_when_green", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

run = lambda name, status="completed", conclusion="success": {"name": name, "status": status, "conclusion": conclusion}


def test_verdict_table():
    assert mod.verdict([]) == ("none", [])
    assert mod.verdict([run("a"), run("b", conclusion="skipped")]) == ("green", [])
    assert mod.verdict([run("a"), run("b", "in_progress", None)]) == ("pending", ["b"])
    assert mod.verdict([run("a", conclusion="failure"), run("b", "in_progress", None)]) == ("fail", ["a"])
    assert mod.verdict([run("a", conclusion="cancelled")])[0] == "fail"


def drive(monkeypatch, shas, runs_by_call, argv=()):
    calls, shas, runs_by_call = [], list(shas), list(runs_by_call)
    monkeypatch.setattr(mod, "head_sha", lambda r, p: shas.pop(0) if len(shas) > 1 else shas[0])
    monkeypatch.setattr(mod, "check_runs", lambda r, s: runs_by_call.pop(0) if len(runs_by_call) > 1 else runs_by_call[0])
    monkeypatch.setattr(mod, "gh", lambda *a: calls.append(a) or "")
    clock = iter(range(0, 100000, 20))
    code = mod.main(["o/r", "7", *argv], sleep=lambda s: None, now=lambda: next(clock))
    return code, calls


def test_merges_only_when_green_and_pins_the_head_commit(monkeypatch):
    code, calls = drive(monkeypatch, ["abc123def"], [[run("ci", "in_progress", None)], [run("ci")]])
    assert code == 0
    merge = [c for c in calls if c[:2] == ("pr", "merge")][0]
    assert "--rebase" in merge and "--match-head-commit" in merge and "abc123def" in merge and "--delete-branch" in merge


def test_a_failing_check_blocks_the_merge(monkeypatch):
    code, calls = drive(monkeypatch, ["abc"], [[run("ci", conclusion="failure")]])
    assert code == 1 and not calls


def test_pending_at_the_deadline_and_no_checks_do_not_merge(monkeypatch):
    assert drive(monkeypatch, ["abc"], [[run("ci", "queued", None)]], ["--wait", "30"]) == (2, [])
    assert drive(monkeypatch, ["abc"], [[]], ["--wait", "30"]) == (3, [])


def test_allow_no_checks_merges_and_no_merge_only_reports(monkeypatch):
    code, calls = drive(monkeypatch, ["abc"], [[]], ["--allow-no-checks", "--method", "squash", "--keep-branch"])
    assert code == 0 and "--squash" in calls[0] and "--delete-branch" not in calls[0]
    assert drive(monkeypatch, ["abc"], [[run("ci")]], ["--no-merge"]) == (0, [])


def test_a_push_during_the_wait_is_judged_again(monkeypatch):
    # head moves from old to new between reading the checks and merging: the new commit's checks decide
    code, calls = drive(monkeypatch, ["old", "new", "new", "new"], [[run("ci")], [run("ci", conclusion="failure")]])
    assert code == 1 and not calls

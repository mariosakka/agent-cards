from pathlib import Path
import json
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rf_support import git, repo  # noqa: E402,F401
import trace_work as T  # noqa: E402

SCRIPT = Path(T.__file__)


def pr(**changes):
    return {"title": "t", "body": "", "bot": False, "assignees": ["ana"], "issues": ["#1"], **changes}


ISSUES = {"#1": {"title": "Login", "assignees": ["ana"]}, "#2": {"title": "Export", "assignees": []}}


@pytest.mark.parametrize("text, expected", [
    ("Closes #12", ["#12"]),
    ("fixes: #1, #2 and #3", ["#1", "#2", "#3"]),
    ("Refs PROJ-7", ["PROJ-7"]),
    ("Part of other/repo#4", ["other/repo#4"]),
    ("Resolves me/app#5 and closes #5", ["#5"]),
    ("See #9, step #2", []),
    ("<!-- Closes #1 -->", []),
    ("write `Closes #1` here", []),
    ("prefixes #3", []),
    (None, []),
])
def test_linked_issues(text, expected):
    assert T.linked_issues(text, "me/app") == expected


def test_pr_with_assigned_issue_passes():
    assert T.check_pr(pr(), ISSUES.get) == ([], None)


@pytest.mark.parametrize("changes, gap", [
    ({"assignees": []}, "pull request has no assignee"),
    ({"issues": []}, "no linked issue"),
    ({"issues": ["#2"]}, "#2 has no assignee"),
    ({"issues": ["#99"]}, "#99 does not exist"),
    ({"issues": [], "body": "Issue-Not-Required:"}, "no linked issue"),
    ({"issues": [], "body": "<!-- Issue-Not-Required: reason -->"}, "no linked issue"),
])
def test_pr_gaps(changes, gap):
    gaps, _ = T.check_pr(pr(**changes), ISSUES.get)
    assert len(gaps) == 1 and gap in gaps[0]


def test_reasoned_bypass_still_needs_an_assignee():
    body = "Issue-Not-Required: typo"
    assert T.check_pr(pr(issues=[], body=body), ISSUES.get) == ([], "no issue needed: typo")
    assert T.check_pr(pr(issues=[], body=body, assignees=[]), ISSUES.get)[0]


def test_bots_are_exempt():
    assert T.check_pr(pr(bot=True, issues=[], assignees=[]), ISSUES.get)[0] == []


def commit(root, message):
    git(root, "commit", "-q", "--allow-empty", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def run_log(root, data, *args):
    path = root.parent / "facts.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), "log", "HEAD~3..HEAD", "--data", str(path), *args],
                          cwd=root, capture_output=True, text=True, encoding="utf-8")


def test_log_groups_by_issue_and_reports_gaps(repo):  # noqa: F811
    one = commit(repo, "feat: login | form")
    two = commit(repo, "fix: login\n\nRefs #1")
    three = commit(repo, "chore: loose")
    data = {"prs": {"7": {"title": "Login", "assignees": ["ana"], "issues": ["#1"], "commits": [one]}},
            "issues": ISSUES}
    result = run_log(repo, data, "--check")
    assert result.returncode == 1
    assert f"| #1 | Login | ana | #7 | {two[:7]}, {one[:7]} |" in result.stdout
    assert f"commit {three[:7]} (chore: loose): no pull request and no linked issue" in result.stdout
    assert result.stdout.count("  - ") == 1
    assert run_log(repo, data).returncode == 0  # a report without --check never fails
    assert run_log(repo, data).stdout == run_log(repo, data).stdout


def test_direct_commit_bypass_and_out_file(repo):  # noqa: F811
    for number in range(3):
        commit(repo, f"chore: a | b {number}\n\nIssue-Not-Required: generated")
    out = repo.parent / "log.md"
    result = run_log(repo, {}, "--check", "--out", str(out))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "| none | chore: a \\| b 2 | nobody | none |" in out.read_text(encoding="utf-8")


def test_unreadable_facts_exit_2(repo):  # noqa: F811
    result = subprocess.run([sys.executable, str(SCRIPT), "pr", "1", "--data", "missing.json"],
                            cwd=repo, capture_output=True, text=True)
    assert result.returncode == 2 and "ERROR" in result.stderr


def test_github_facts(monkeypatch):
    answers = {
        ("gh", "pr"): {"title": "t", "body": "Refs #1", "author": {"login": "ana", "is_bot": False},
                       "assignees": [{"login": "ana"}],
                       "closingIssuesReferences": [
                           {"number": 3, "repository": {"name": "app", "owner": {"login": "Me"}}},
                           {"number": 4, "repository": {"name": "lib", "owner": {"login": "me"}}}]},
        ("gh", "api"): [{"number": 9, "merged_at": None}, {"number": 8, "merged_at": "2026-01-01"}],
    }
    monkeypatch.setattr(T, "run", lambda *c: subprocess.CompletedProcess(c, 0, json.dumps(answers[c[:2]]), ""))
    hub = T.GitHub("me/app")
    assert hub.pr(1)["issues"] == ["#1", "#3", "me/lib#4"]
    assert hub.commit_prs("abc") == [8]


def test_github_errors_are_not_mistaken_for_missing_issues(monkeypatch):
    reply = subprocess.CompletedProcess([], 1, "", "gh: Not Found (HTTP 404)")
    monkeypatch.setattr(T, "run", lambda *c: reply)
    assert T.GitHub("me/app").issue("#1") is None
    reply.stderr = "gh: API rate limit exceeded (HTTP 403)"
    with pytest.raises(T.FactsError):
        T.GitHub("me/app").issue("#1")

#!/usr/bin/env python3
"""Trace commits to pull requests, pull requests to issues, and issues to the people assigned.

Usage:
  trace_work.py pr NUMBER [--repo OWNER/NAME] [--data FILE]
  trace_work.py log [RANGE] [--repo OWNER/NAME] [--data FILE] [--out FILE] [--check]

`pr` is the merge gate: the pull request needs an assignee and at least one linked
issue, and every linked issue needs an assignee.
`log` lists each issue with its assignees, pull requests and commits for a git range
(default: HEAD, the whole history). `--check` fails when a commit cannot be traced.

A link is a closing keyword or "Refs"/"Part of" plus "#12" in the pull request body, or in
the message of a commit pushed without a pull request. Bots are exempt. Anything else
needs a line "Issue-Not-Required: <reason>" in the same place, which is printed.

Facts come from the GitHub CLI. For another host or tracker, pass the same facts as JSON
with --data (format in references/traceability.md).
Exit codes: 0 traced, 1 gaps found, 2 the facts could not be read.
"""
import argparse
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ISSUE = r"(?:[\w.-]+/[\w.-]+)?#\d+|[A-Z][A-Z0-9]+-\d+"
LINK = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?|part of)\b:?[ \t]+"
                  rf"((?:{ISSUE})(?:(?:[ \t]*,[ \t]*|[ \t]+and[ \t]+)(?:{ISSUE}))*)(?![\w-])", re.I)
BYPASS = re.compile(r"^[ \t]*Issue-Not-Required:[ \t]*(\S.*?)[ \t]*$", re.M)
IGNORED = re.compile(r"<!--.*?-->|```.*?```|`[^`\n]*`", re.S)


class FactsError(Exception):
    pass


def linked_issues(text, repo=""):
    """Issue ids named after a link keyword, in order. '#12' and 'this/repo#12' are the same id."""
    found = []
    for match in LINK.finditer(IGNORED.sub(" ", text or "")):
        for issue in re.findall(ISSUE, match.group(1)):
            if repo and issue.lower().startswith(repo.lower() + "#"):
                issue = issue[len(repo):]
            if issue not in found:
                found.append(issue)
    return found


def bypass_reason(text):
    match = BYPASS.search(IGNORED.sub(" ", text or ""))
    return match.group(1) if match else None


def run(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        raise FactsError(f"{command[0]} is not installed")


class GitHub:
    """Facts from the GitHub CLI."""

    def __init__(self, repo):
        self.repo = repo or self._current()

    @staticmethod
    def _current():
        result = run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner")
        if result.returncode:
            raise FactsError(result.stderr.strip())
        return result.stdout.strip()

    def _api(self, path):
        """The parsed answer, or None when GitHub says it does not exist."""
        result = run("gh", "api", path)
        if result.returncode == 0:
            return json.loads(result.stdout)
        if re.search(r"HTTP (404|410|422)", result.stderr):
            return None
        raise FactsError(result.stderr.strip() or f"gh api {path} failed")

    def pr(self, number):
        result = run("gh", "pr", "view", str(number), "--repo", self.repo, "--json",
                     "title,body,author,assignees,closingIssuesReferences")
        if result.returncode:
            raise FactsError(result.stderr.strip())
        data = json.loads(result.stdout)
        issues = linked_issues(data["body"], self.repo)
        for ref in data["closingIssuesReferences"]:  # also covers issues linked in the sidebar
            home = f"{ref['repository']['owner']['login']}/{ref['repository']['name']}"
            issue = f"#{ref['number']}" if home.lower() == self.repo.lower() else f"{home}#{ref['number']}"
            if issue not in issues:
                issues.append(issue)
        return {"title": data["title"], "body": data["body"], "bot": bool(data["author"].get("is_bot")),
                "assignees": [person["login"] for person in data["assignees"]], "issues": issues}

    def issue(self, issue):
        home, _, number = issue.rpartition("#")
        if not number.isdigit():
            raise FactsError(f"{issue} is not a GitHub issue; pass its facts with --data")
        data = self._api(f"repos/{home or self.repo}/issues/{number}")
        if data is None or "pull_request" in data:
            return None
        return {"title": data["title"], "assignees": [person["login"] for person in data["assignees"]]}

    def commit_prs(self, sha):
        """Works for squash, rebase and merge commits. Only merged pull requests count."""
        pulls = self._api(f"repos/{self.repo}/commits/{sha}/pulls") or []
        return sorted(pull["number"] for pull in pulls if pull["merged_at"])


class Exported:
    """The same facts from a JSON file, for any other host or tracker."""

    def __init__(self, path, repo):
        self.repo = repo or ""
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise FactsError(f"{path}: {error}")
        self.prs, self.issues = data.get("prs", {}), data.get("issues", {})

    def pr(self, number):
        if str(number) not in self.prs:
            raise FactsError(f"pull request {number} is not in the data file")
        pr = {"title": "", "body": "", "bot": False, "assignees": [], **self.prs[str(number)]}
        listed = pr.get("issues", [])
        return {**pr, "issues": listed + [i for i in linked_issues(pr["body"], self.repo) if i not in listed]}

    def issue(self, issue):
        found = self.issues.get(issue)
        return found and {"title": "", "assignees": [], **found}

    def commit_prs(self, sha):
        return sorted(int(number) for number, pr in self.prs.items()
                      if any(sha.startswith(commit) for commit in pr.get("commits", [])))


def check_issues(issues, get_issue):
    gaps = []
    for issue in issues:
        found = get_issue(issue)
        if not found:
            gaps.append(f"{issue} does not exist or is not an issue")
        elif not found["assignees"]:
            gaps.append(f"{issue} has no assignee")
    return gaps


def check_pr(pr, get_issue):
    """(gaps, note) for one pull request."""
    if pr["bot"]:
        return [], "opened by a bot"
    gaps = [] if pr["assignees"] else ["the pull request has no assignee"]
    if pr["issues"]:
        return gaps + check_issues(pr["issues"], get_issue), None
    reason = bypass_reason(pr["body"])
    if reason:
        return gaps, f"no issue needed: {reason}"
    return gaps + ["no linked issue (write 'Closes #12' or 'Refs #12' in the description)"], None


def read_commits(revision):
    result = run("git", "log", "--format=%H%x1f%an%x1f%s%x1f%B%x1e", revision, "--")
    if result.returncode:
        raise FactsError(result.stderr.strip())
    return [dict(zip(("sha", "author", "subject", "message"), record.strip("\n").split("\x1f")))
            for record in result.stdout.split("\x1e") if record.strip()]


def trace(commits, facts):
    """(rows, gaps): one row per issue, or per pull request or commit without one, newest first."""
    with ThreadPoolExecutor(8) as pool:
        numbers = list(pool.map(lambda commit: facts.commit_prs(commit["sha"]), commits))
        unique = sorted({number for found in numbers for number in found})
        prs = dict(zip(unique, pool.map(facts.pr, unique)))
        direct = [[] if found else linked_issues(commit["message"], facts.repo)
                  for commit, found in zip(commits, numbers)]
        wanted = sorted({i for pr in prs.values() for i in pr["issues"]} | {i for found in direct for i in found})
        issues = dict(zip(wanted, pool.map(facts.issue, wanted)))

    rows, gaps = {}, []

    def add(key, title, people, commit, number=None):
        row = rows.setdefault(key, {"title": title, "assignees": people, "prs": [], "commits": []})
        if number and number not in row["prs"]:
            row["prs"].append(number)
        if commit["sha"][:7] not in row["commits"]:
            row["commits"].append(commit["sha"][:7])

    for number, pr in prs.items():
        gaps += [f"PR {number}: {gap}" for gap in check_pr(pr, issues.get)[0]]
    for commit, found, named in zip(commits, numbers, direct):
        for number in found:
            pr = prs[number]
            for issue in pr["issues"]:
                known = issues[issue] or {"title": "(not found)", "assignees": []}
                add(issue, known["title"], known["assignees"], commit, number)
            if not pr["issues"]:
                add(f"PR {number}", pr["title"], pr["assignees"], commit, number)
        for issue in named:
            known = issues[issue] or {"title": "(not found)", "assignees": []}
            add(issue, known["title"], known["assignees"], commit)
        if not found and not named:
            add(commit["sha"], commit["subject"], [], commit)
        if not found and not commit["author"].endswith("[bot]") and (named or not bypass_reason(commit["message"])):
            missing = check_issues(named, issues.get) if named else ["no pull request and no linked issue"]
            gaps += [f"commit {commit['sha'][:7]} ({commit['subject']}): {gap}" for gap in missing]
    return rows, gaps


def render(rows):
    def cell(text):
        return re.sub(r"\s+", " ", text).replace("\\", "\\\\").replace("|", "\\|")

    lines = ["# Work log", "", "| Issue | What | Assigned to | Pull requests | Commits |", "|---|---|---|---|---|"]
    for key, row in rows.items():
        issue = "none" if key.startswith("PR ") or re.fullmatch(r"[0-9a-f]{40,64}", key) else key
        lines.append(f"| {issue} | {cell(row['title'])} | {', '.join(row['assignees']) or 'nobody'} | "
                     f"{', '.join(f'#{n}' for n in row['prs']) or 'none'} | {', '.join(row['commits'])} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    pr_parser = commands.add_parser("pr", help="check one pull request")
    pr_parser.add_argument("number", type=int)
    log_parser = commands.add_parser("log", help="list issues, pull requests and commits")
    log_parser.add_argument("range", nargs="?", default="HEAD")
    log_parser.add_argument("--out", type=Path)
    log_parser.add_argument("--check", action="store_true")
    for sub in (pr_parser, log_parser):
        sub.add_argument("--repo", help="OWNER/NAME; default: the current repository")
        sub.add_argument("--data", help="read the facts from this JSON file instead of GitHub")
    args = parser.parse_args()
    if args.command == "log" and args.range.startswith("-"):
        parser.error("RANGE must be a git revision or range")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    try:
        facts = Exported(args.data, args.repo) if args.data else GitHub(args.repo)
        if args.command == "pr":
            gaps, note = check_pr(facts.pr(args.number), facts.issue)
            print(f"{'FAIL' if gaps else 'PASS'} pull request {args.number}{f' ({note})' if note else ''}")
        else:
            rows, gaps = trace(read_commits(args.range), facts)
            if args.out:
                args.out.write_text(render(rows), encoding="utf-8", newline="\n")
            else:
                print(render(rows))
            print(f"{len(rows)} entries, {len(gaps)} gaps")
    except FactsError as error:
        print(f"ERROR {error}", file=sys.stderr)
        return 2
    for gap in gaps:
        print(f"  - {gap}")
    return 1 if gaps and (args.command == "pr" or args.check) else 0


if __name__ == "__main__":
    sys.exit(main())

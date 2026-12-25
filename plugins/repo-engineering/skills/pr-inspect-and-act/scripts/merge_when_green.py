#!/usr/bin/env python3
"""Wait for a pull request's checks on its CURRENT head commit, then merge only if every one passed.

Usage: merge_when_green.py <owner/repo> <pr> [--method rebase|squash|merge] [--wait 900] [--no-merge]
                           [--keep-branch] [--allow-no-checks]

Reads the check runs of the exact head commit (not "the latest run shown on the PR"), so a green run from before your last
push is never mistaken for the new one, and passes --match-head-commit to gh so a push during the wait cannot slip in.
Exit codes: 0 green (and merged unless --no-merge), 1 a check failed, 2 still pending at the deadline, 3 no checks found.
Set GH_BIN to use another gh executable."""
import argparse
import json
import os
import subprocess
import sys
import time

OK = {"success", "skipped", "neutral"}


def gh(*args: str) -> str:
    out = subprocess.run([os.environ.get("GH_BIN", "gh"), *args], capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)} failed: {out.stderr.strip()}")
    return out.stdout


def head_sha(repo: str, pr: str) -> str:
    return json.loads(gh("pr", "view", pr, "-R", repo, "--json", "headRefOid"))["headRefOid"]


def check_runs(repo: str, sha: str) -> list[dict]:
    return json.loads(gh("api", f"repos/{repo}/commits/{sha}/check-runs?per_page=100"))["check_runs"]


def verdict(runs: list[dict]) -> tuple[str, list[str]]:
    """('none'|'pending'|'fail'|'green', names that explain it)."""
    if not runs:
        return "none", []
    failed = [r["name"] for r in runs if r["status"] == "completed" and r["conclusion"] not in OK]
    if failed:
        return "fail", failed
    waiting = [r["name"] for r in runs if r["status"] != "completed"]
    return ("pending", waiting) if waiting else ("green", [])


def main(argv=None, sleep=time.sleep, now=time.time) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("pr")
    ap.add_argument("--method", choices=["rebase", "squash", "merge"], default="rebase")
    ap.add_argument("--wait", type=int, default=900, help="seconds to wait for pending checks")
    ap.add_argument("--no-merge", action="store_true")
    ap.add_argument("--keep-branch", action="store_true")
    ap.add_argument("--allow-no-checks", action="store_true", help="merge a PR whose repository runs no checks on it")
    a = ap.parse_args(argv)
    deadline = now() + a.wait
    while True:
        sha = head_sha(a.repo, a.pr)
        state, names = verdict(check_runs(a.repo, sha))
        if state == "none" and a.allow_no_checks:
            state = "green"
        if state == "green":
            if head_sha(a.repo, a.pr) != sha:  # pushed while we looked: judge the new commit
                continue
            print(f"PASS all checks green on {sha[:9]}")
            if a.no_merge:
                return 0
            flags = ["--" + a.method, "--match-head-commit", sha] + ([] if a.keep_branch else ["--delete-branch"])
            gh("pr", "merge", a.pr, "-R", a.repo, *flags)
            print(f"MERGED #{a.pr} ({a.method})")
            return 0
        if state == "fail":
            print(f"FAIL {', '.join(names)} on {sha[:9]}; not merging")
            return 1
        if now() >= deadline:
            if state == "none":
                print(f"NO CHECKS found on {sha[:9]}; not merging (use --allow-no-checks if the repository runs none)")
                return 3
            print(f"PENDING {', '.join(names)} on {sha[:9]} at the deadline; not merging")
            return 2
        sleep(15)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""One-command verification from a JSON config: ordered checks, skip reporting, Markdown table, PR evidence.

Config (verify.json): {"base": "origin/main", "report": ".verify/report.md",
  "e2e_paths": ["src/", "tests/"],
  "checks": [{"name": "unit", "cmd": ["python", "-m", "pytest", "-q"], "counts": "(\\d+ passed)"},
             {"name": "e2e", "cmd": "npm run e2e", "e2e": true}]}
"""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HEADING = "### Verification evidence"


def changed_paths(base):
    r = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], capture_output=True, text=True)
    return None if r.returncode else r.stdout.split()


def e2e_skip_reason(config, no_e2e, changed):
    if no_e2e:
        return "--no-e2e"
    prefixes = config.get("e2e_paths")
    if prefixes and changed is not None and not any(p.startswith(tuple(prefixes)) for p in changed):
        return f"no changes under {', '.join(prefixes)} vs {config.get('base', 'base')}"
    return None  # unknown diff: run rather than skip


def run_check(check):
    start = time.monotonic()
    p = subprocess.run(check["cmd"], shell=isinstance(check["cmd"], str), capture_output=True, text=True)
    out = p.stdout + p.stderr
    counts = ""
    if check.get("counts"):
        m = re.search(check["counts"], out)
        counts = (m.group(1) if m and m.groups() else m.group(0)) if m else ""
    return ("PASS" if p.returncode == 0 else "FAIL"), time.monotonic() - start, counts, out


def table(rows):
    lines = ["| Check | Result | Duration | Key counts |", "| --- | --- | --- | --- |"]
    for name, result, seconds, counts in rows:
        lines.append(f"| {name} | {result} | {'' if seconds is None else f'{seconds:.1f}s'} | {counts} |")
    return "\n".join(lines)


def replace_section(body, section):
    """Replace the evidence section in place and drop duplicates; append it when absent."""
    pattern = re.compile(rf"^{re.escape(HEADING)}[ \t]*\n.*?(?=^#{{1,3}} |\Z)", re.S | re.M)
    seen = []

    def swap(_):
        seen.append(1)
        return section.rstrip() + "\n\n" if len(seen) == 1 else ""

    result = pattern.sub(swap, body or "")
    if not seen:
        result = (result.rstrip() + "\n\n" if result.strip() else "") + section.rstrip() + "\n"
    return result


def update_pr(section):
    body = subprocess.run(["gh", "pr", "view", "--json", "body", "-q", ".body"], capture_output=True,
                          text=True, check=True).stdout
    subprocess.run(["gh", "pr", "edit", "--body-file", "-"], input=replace_section(body, section),
                   text=True, check=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default="verify.json")
    p.add_argument("--keep-going", action="store_true", help="run every check and report all failures")
    p.add_argument("--no-e2e", action="store_true", help="skip checks marked e2e")
    p.add_argument("--pr", action="store_true", help="write the table into the PR description via gh")
    a = p.parse_args(argv)
    config = json.loads(Path(a.config).read_text(encoding="utf-8"))
    changed = changed_paths(config["base"]) if config.get("base") else None
    rows, stop = [], False
    for check in config["checks"]:
        if stop:
            rows.append((check["name"], "NOT RUN (earlier failure)", None, ""))
            continue
        reason = e2e_skip_reason(config, a.no_e2e, changed) if check.get("e2e") else None
        if reason:
            rows.append((check["name"], f"SKIP ({reason})", None, ""))
            continue
        result, seconds, counts, out = run_check(check)
        rows.append((check["name"], result, seconds, counts))
        if result == "FAIL":
            print("\n".join(out.splitlines()[-20:]), file=sys.stderr)
            stop = not a.keep_going
    text = table(rows)
    print(text)
    report = Path(config.get("report", ".verify/report.md"))
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text + "\n", encoding="utf-8")
    if a.pr:
        update_pr(f"{HEADING}\n\n{text}\n")
    return 1 if any(r[1] in ("FAIL",) or r[1].startswith("NOT RUN") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())

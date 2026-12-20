#!/usr/bin/env python3
"""Gate for specialization skills: the repo-foundations checks must pass first.

Usage: foundations_gate.py <repo>

Runs foundations_audit.py and check_governance.py on the repository and exits 1
with the failing checks when either fails. Specializations call this before
doing their own work so repo-foundations can never be skipped.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_governance  # noqa: E402
import foundations_audit  # noqa: E402


def failures(repo):
    found = [f"audit: {name}" for name, result, required in foundations_audit.audit_repo(repo)
             if required and result != "PASS"]
    for name, errors in check_governance.run(repo):
        found += [f"governance ({name}): {error}" for error in errors]
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    repo = Path(parser.parse_args().repo)
    if not repo.is_dir():
        parser.error(f"not a directory: {repo}")
    found = failures(repo)
    print("FAIL repo-foundations gate" if found else "PASS repo-foundations gate")
    for line in found:
        print(f"  - {line}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

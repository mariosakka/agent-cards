#!/usr/bin/env python3
"""Check a tracked app repository for signing material and non-executable shell scripts.

Usage: check_app_repo.py <repo> [--forbid GLOB]...

Flags tracked keys, keystores and provisioning profiles (plus any --forbid glob, such as
personal data exports), and `*.sh` or `.githooks/*` files whose index mode is not executable
(they run on Windows and exit 126 on Linux and macOS). The debug keystore is not exempt.
Standard library only. Exit 1 on any failure.
"""
import argparse
import subprocess
import sys
from fnmatch import fnmatch

SECRET_GLOBS = ("*.jks", "*.keystore", "*.p12", "*.pfx", "*.p8", "*.pem", "*.mobileprovision",
                "key.properties", "*/key.properties")


def tracked(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files", "-s", "-z"], capture_output=True, check=True).stdout
    for entry in filter(None, out.decode("utf-8", "replace").split("\0")):
        meta, path = entry.split("\t", 1)
        yield meta.split()[0], path


def check(repo, forbid=()):
    errors = []
    for mode, path in tracked(repo):
        if any(fnmatch(path.lower(), g.lower()) for g in (*SECRET_GLOBS, *forbid)):
            errors.append(f"{path}: must not be tracked")
        if (path.endswith(".sh") or path.startswith(".githooks/")) and mode == "100644" \
                and not path.endswith((".md", ".txt")):
            errors.append(f"{path}: not executable (git update-index --chmod=+x {path})")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo")
    parser.add_argument("--forbid", action="append", default=[])
    args = parser.parse_args()
    try:
        errors = check(args.repo, args.forbid)
    except subprocess.CalledProcessError as error:
        errors = [f"not a git repository: {error.stderr.decode(errors='replace').strip()}"]
    print("FAIL app repository:\n  - " + "\n  - ".join(errors) if errors else "PASS app repository")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

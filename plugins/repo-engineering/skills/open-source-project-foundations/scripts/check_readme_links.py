#!/usr/bin/env python3
"""Check that a README renders the same on GitHub and on a package registry.

Usage: check_readme_links.py <README.md>

Fails on relative image or link targets (they break on npm and PyPI; use
absolute https URLs), on fenced code blocks with no language tag, and on a
missing install, license or contributing mention. In-page `#anchors` and
`mailto:` links are fine. Standard library only. Exit 1 on any failure.
"""
import re
import sys
from pathlib import Path

MD = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)")
HTML = re.compile(r"<(?:img|a)\b[^>]*?\b(?:src|href)=[\"']([^\"']+)", re.I)
OK_PREFIX = ("http://", "https://", "#", "mailto:", "data:")


def check(text):
    errors = []
    body = re.sub(r"```.*?```", "", text, flags=re.S)  # ignore code samples
    for target in MD.findall(body) + HTML.findall(body):
        if not target.startswith(OK_PREFIX):
            errors.append(f"relative target '{target}': use an absolute https:// URL")
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*(`{3,})(.*)", line)
        if not m:
            continue
        if fence is None:
            fence = m.group(1)
            if not m.group(2).strip():
                errors.append(f"line {number}: code fence has no language tag")
        elif m.group(1).startswith(fence) and not m.group(2).strip():
            fence = None
    lower = text.lower()
    for word in ("install", "license", "contribut"):
        if word not in lower:
            errors.append(f"README never mentions '{word}'")
    return errors


def main(argv):
    if len(argv) != 2 or not Path(argv[1]).is_file():
        print(__doc__)
        return 2
    errors = check(Path(argv[1]).read_text(encoding="utf-8"))
    print(f"{'FAIL' if errors else 'PASS'} README links")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

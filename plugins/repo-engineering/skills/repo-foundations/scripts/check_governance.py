#!/usr/bin/env python3
"""Check repository governance files: SECURITY.md, CODEOWNERS and the label taxonomy.

Usage: check_governance.py <repo>

Fails (exit 1) when SECURITY.md or CODEOWNERS is missing or malformed, when
.github/labels.yml is missing, has an invalid entry, exceeds the size limit, or
when an issue template applies a label that is not defined there.
Standard library only; labels.yml uses a flat list of name/color/description.
"""
import argparse
import re
import sys
from pathlib import Path

LOCATIONS = ("", ".github/", "docs/")
LABEL_LIMIT = 25
AXES = ("type:", "area:", "priority:", "status:")
CONVENTIONAL = {"good first issue", "help wanted", "duplicate", "wontfix", "invalid",
                "breaking-change", "needs-repro", "upstream", "dependencies", "security"}
OWNER = re.compile(r"^(@[\w.-]+(/[\w.-]+)?|[^@\s]+@[^@\s]+\.[^@\s]+)$")


def find(repo, name):
    for prefix in LOCATIONS:
        path = repo / (prefix + name)
        if path.is_file():
            return path
    return None


def check_security(repo):
    path = find(repo, "SECURITY.md")
    if not path:
        return ["SECURITY.md missing (root, .github/ or docs/)"]
    text = path.read_text(encoding="utf-8", errors="ignore").lower()
    if "vulnerab" not in text or not any(w in text for w in ("private", "advisor", "mailto:", "@")):
        return ["SECURITY.md must say how to report a vulnerability privately"]
    return []


def check_codeowners(repo):
    path = find(repo, "CODEOWNERS")
    if not path:
        return ["CODEOWNERS missing (root, .github/ or docs/)"]
    errors, catch_all = [], False
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        pattern, *owners = line.split()
        if not owners:
            errors.append(f"CODEOWNERS line {number}: pattern '{pattern}' has no owner")
        errors += [f"CODEOWNERS line {number}: invalid owner '{o}'" for o in owners if not OWNER.match(o)]
        catch_all = catch_all or pattern == "*"
    if not catch_all:
        errors.append("CODEOWNERS needs a default '*' rule")
    return errors


def unquote(value):
    value = value.strip()
    return value[1:-1] if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'" else value


def parse_labels(text):
    labels, current = [], None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        start = re.match(r"^-\s+(\w+):\s*(.*)$", line)
        field = re.match(r"^\s+(\w+):\s*(.*)$", line)
        if start:
            current = {start.group(1): unquote(start.group(2))}
            labels.append(current)
        elif field and current is not None:
            current[field.group(1)] = unquote(field.group(2))
    return labels


def check_labels(repo):
    path = repo / ".github" / "labels.yml"
    if not path.is_file():
        return ["labels.yml missing (.github/labels.yml is the label source of truth)"], set()
    labels = parse_labels(path.read_text(encoding="utf-8"))
    errors, names = [], set()
    if len(labels) > LABEL_LIMIT:
        errors.append(f"{len(labels)} labels; keep it at {LABEL_LIMIT} or fewer")
    for label in labels:
        name = label.get("name", "")
        if not name:
            errors.append("label without a name")
            continue
        if name in names:
            errors.append(f"duplicate label '{name}'")
        names.add(name)
        if not re.fullmatch(r"[0-9a-fA-F]{6}", label.get("color", "")):
            errors.append(f"label '{name}': color must be 6 hex digits")
        if not label.get("description"):
            errors.append(f"label '{name}': description required")
        if not (name.startswith(AXES) or name in CONVENTIONAL):
            errors.append(f"label '{name}': use a type:/area:/priority:/status: prefix or a conventional name")
    return errors, names


def template_labels(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    inline = re.search(r"^labels:[ \t]*(.*)$", text, re.M)
    found = []
    if inline and inline.group(1).strip():
        found = [unquote(v) for v in re.split(r"[,\[\]]", inline.group(1)) if v.strip()]
        found = [v.strip("\"' ") for v in found if v.strip("\"' ")]
    elif inline:
        for line in text[inline.end():].splitlines()[1:]:
            item = re.match(r"^\s+-\s+(.*)$", line)
            if not item:
                break
            found.append(unquote(item.group(1)))
    return found


def check_templates(repo, names):
    errors = []
    folder = repo / ".github" / "ISSUE_TEMPLATE"
    for path in sorted(folder.glob("*")) if folder.is_dir() else []:
        if path.suffix in (".md", ".yml", ".yaml"):
            errors += [f"{path.name}: label '{label}' is not defined in labels.yml"
                       for label in template_labels(path) if label not in names]
    return errors


def run(repo):
    label_errors, names = check_labels(repo)
    return [("SECURITY.md", check_security(repo)), ("CODEOWNERS", check_codeowners(repo)),
            ("labels", label_errors), ("issue templates", check_templates(repo, names))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    repo = Path(parser.parse_args().repo)
    if not repo.is_dir():
        parser.error(f"not a directory: {repo}")
    failed = False
    for name, errors in run(repo):
        print(f"{'FAIL' if errors else 'PASS'} {name}")
        for error in errors:
            print(f"  - {error}")
        failed = failed or bool(errors)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

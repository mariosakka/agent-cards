#!/usr/bin/env python3
"""Check that every `types` target of a package is a built declaration file.

Usage: check_declarations.py <package-dir>

Fails when a `types`/`typings` field or an `exports` `types` condition points at
TypeScript source (`.ts`, `.tsx`) instead of `.d.ts`/`.d.cts`/`.d.mts`, or at a
file that does not exist (build first). A package whose types are source files
gets no "built-in TypeScript declarations" badge on npm and breaks consumers.
Standard library only. Exit 1 on any failure.
"""
import json
import sys
from pathlib import Path

DECLARATION = (".d.ts", ".d.cts", ".d.mts")


def type_targets(pkg):
    found = [("types", pkg[k]) for k in ("types", "typings") if isinstance(pkg.get(k), str)]

    def walk(node, path):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "types" and isinstance(value, str):
                    found.append((f"exports{path}.types", value))
                else:
                    walk(value, path if key == "." else f"{path}.{key}")

    walk(pkg.get("exports"), "")
    return found


def check(directory):
    manifest = directory / "package.json"
    if not manifest.is_file():
        return ["package.json missing"]
    pkg = json.loads(manifest.read_text(encoding="utf-8"))
    targets = type_targets(pkg)
    if not targets:
        return ["no `types` field or exports `types` condition: ship declaration files"]
    errors = []
    for where, target in targets:
        if not target.endswith(DECLARATION):
            errors.append(f"{where}: '{target}' is not a declaration file (.d.ts/.d.cts/.d.mts)")
        elif not (directory / target).is_file():
            errors.append(f"{where}: '{target}' does not exist (build first)")
    return errors


def main(argv):
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print(__doc__)
        return 2
    errors = check(Path(argv[1]))
    print(f"{'FAIL' if errors else 'PASS'} declaration files")
    for error in errors:
        print(f"  - {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

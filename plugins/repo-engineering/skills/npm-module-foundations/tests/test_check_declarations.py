import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_declarations.py"


def run(tmp_path, pkg, files=()):
    (tmp_path / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
    for f in files:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_text("", encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], capture_output=True, text=True)


def test_built_declarations_pass(tmp_path):
    r = run(tmp_path, {"types": "./dist/i.d.ts", "exports": {".": {"types": "./dist/i.d.ts"}}}, ["dist/i.d.ts"])
    assert r.returncode == 0, r.stdout


def test_typescript_source_is_rejected(tmp_path):
    r = run(tmp_path, {"exports": {".": {"types": "./src/index.ts", "import": "./dist/i.js"}}}, ["src/index.ts"])
    assert r.returncode == 1 and "is not a declaration file" in r.stdout


def test_missing_declaration_file_is_reported(tmp_path):
    r = run(tmp_path, {"types": "./dist/i.d.ts"})
    assert r.returncode == 1 and "does not exist" in r.stdout


def test_no_types_at_all_fails(tmp_path):
    assert "no `types` field" in run(tmp_path, {"exports": {".": "./i.js"}}).stdout


def test_nested_conditions_and_mts_are_checked(tmp_path):
    pkg = {"exports": {".": {"import": {"types": "./a.d.mts"}, "require": {"types": "./a.ts"}}}}
    out = run(tmp_path, pkg, ["a.d.mts", "a.ts"]).stdout
    assert "exports.require.types" in out and "exports.import.types" not in out

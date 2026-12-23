import json
import os
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "check_npm_package.py"

GOOD = {
    "name": "@me/pkg", "version": "1.0.0", "description": "d", "license": "MIT", "repository": "r",
    "homepage": "h", "bugs": "b", "keywords": ["k"], "author": "a", "type": "module", "scripts": {"test": "vitest run"},
    "engines": {"node": ">=20"}, "files": ["dist"], "main": "./dist/i.js", "module": "./dist/i.js", "types": "./dist/i.d.ts",
    "exports": {".": {"types": "./dist/i.d.ts", "import": "./dist/i.js"}},
}


def package(tmp_path, **changes):
    pkg = {**GOOD, **changes}
    pkg = {k: v for k, v in pkg.items() if v is not None}
    (tmp_path / "package.json").write_text(json.dumps(pkg), encoding="utf-8")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")
    (tmp_path / "README.md").write_bytes(b"# readme\n")
    return tmp_path


def run(directory, *args, env=None):
    return subprocess.run([sys.executable, str(SCRIPT), str(directory), *args], capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def test_valid_package_passes_without_gate(tmp_path):
    result = run(package(tmp_path), "--skip-foundations")
    assert result.returncode == 0, result.stdout
    assert "PASS npm package rules" in result.stdout


def test_missing_metadata_files_and_lockfile_are_reported(tmp_path):
    package(tmp_path, license=None, files=None, engines=None, type=None)
    (tmp_path / "package-lock.json").unlink()
    (tmp_path / ".npmignore").write_text("x", encoding="utf-8")
    out = run(tmp_path, "--skip-foundations").stdout
    for needle in ("'license' missing", "'files' allowlist", ".npmignore present", "engines.node", "'type' must be explicit", "package-lock.json"):
        assert needle in out, needle


def test_esm_package_needs_legacy_entry_fields(tmp_path):
    package(tmp_path, main=None, module=None, types=None)
    result = run(tmp_path, "--skip-foundations")
    assert result.returncode == 1
    for field in ("main", "module", "types"):
        assert f"top-level '{field}' missing" in result.stdout


def test_types_must_come_first_in_exports(tmp_path):
    package(tmp_path, exports={".": {"import": "./i.js", "types": "./i.d.ts"}})
    assert "'types' must be the first condition" in run(tmp_path, "--skip-foundations").stdout


def test_framework_peers_must_be_optional(tmp_path):
    package(tmp_path, peerDependencies={"react": "*", "vue": "*"}, peerDependenciesMeta={"react": {"optional": True}})
    out = run(tmp_path, "--skip-foundations").stdout
    assert "peer 'vue'" in out and "peer 'react'" not in out


def test_gate_fails_when_repo_foundations_is_not_installed(tmp_path):
    result = run(package(tmp_path), env={"REPO_FOUNDATIONS_DIR": str(tmp_path / "missing")})
    assert result.returncode == 1
    assert "repo-foundations skill not found" in result.stdout
    assert "npm package rules" not in result.stdout  # nothing else runs before the gate passes


def test_gate_runs_the_real_audit_and_blocks_a_bare_package(tmp_path):
    result = run(package(tmp_path))
    assert result.returncode == 1
    assert "FAIL repo-foundations gate" in result.stdout


def test_package_readme_must_exist(tmp_path):
    package(tmp_path)
    (tmp_path / "README.md").unlink()
    assert "README.md missing" in run(tmp_path, "--skip-foundations").stdout


def test_package_readme_must_match_the_repository_readme(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "README.md").write_bytes(b"# Project\r\nsame\r\n")
    sub = tmp_path / "packages" / "a"
    sub.mkdir(parents=True)
    pkg = package(sub)
    pkg.joinpath("README.md").write_bytes(b"# Project\nsame\n")  # line-ending differences are ignored
    ok = run(pkg, "--skip-foundations")
    assert ok.returncode == 0, ok.stdout
    pkg.joinpath("README.md").write_bytes(b"# Project\ndifferent\n")
    bad = run(pkg, "--skip-foundations")
    assert bad.returncode == 1 and "differs from the repository README" in bad.stdout


def test_a_package_without_a_test_script_fails(tmp_path):
    package(tmp_path, scripts=None)
    result = run(tmp_path, "--skip-foundations")
    assert result.returncode == 1 and "scripts.test missing" in result.stdout

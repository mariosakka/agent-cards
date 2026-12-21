import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_workspace_family.py"


def pkg(root, name, **extra):
    d = root / "packages" / name.split("/")[-1]
    d.mkdir(parents=True, exist_ok=True)
    base = {"name": name, "version": "1.0.0", "files": ["src"], "publishConfig": {"access": "public"},
            "scripts": {"check:pack": "x"}}
    (d / "package.json").write_text(json.dumps({k: v for k, v in {**base, **extra}.items() if v is not None}), encoding="utf-8")
    (d / "LICENSE").write_text("MIT", encoding="utf-8")
    (d / "README.md").write_text("# r", encoding="utf-8")
    return d


def repo(tmp_path, *packages, release=True):
    (tmp_path / "package.json").write_text(json.dumps({"private": True, "workspaces": ["packages/*"]}), encoding="utf-8")
    if release:
        extra = [{"type": "json", "path": f"packages/{n.split('/')[-1]}/package.json"} for n, _ in packages]
        (tmp_path / "release-please-config.json").write_text(json.dumps({"packages": {".": {"extra-files": extra}}}), encoding="utf-8")
    for name, extra in packages:
        pkg(tmp_path, name, **extra)
    return tmp_path


def run(root, *args):
    return subprocess.run([sys.executable, str(SCRIPT), str(root), *args], capture_output=True, text=True)


def test_consistent_family_passes(tmp_path):
    r = run(repo(tmp_path, ("@me/core", {}), ("@me/react", {"dependencies": {"@me/core": "*"}})))
    assert r.returncode == 0, r.stdout


def test_version_scope_and_internal_dependency_drift_are_reported(tmp_path):
    root = repo(tmp_path, ("@me/core", {}), ("@other/react", {"version": "2.0.0", "dependencies": {"@me/core": "^1.0.0"}}))
    out = run(root).stdout
    assert "share one scope" in out and "versions differ" in out


def test_internal_pinned_dependency_is_reported(tmp_path):
    out = run(repo(tmp_path, ("@me/core", {}), ("@me/vue", {"dependencies": {"@me/core": "^1.0.0"}}))).stdout
    assert "'@me/core' is '^1.0.0'" in out


def test_missing_files_access_script_and_release_config(tmp_path):
    root = repo(tmp_path, ("@me/core", {}), ("@me/vue", {"files": None, "scripts": {}, "publishConfig": {}}), release=False)
    (root / "packages/vue/LICENSE").unlink()
    (root / "release-please-config.json").write_text(json.dumps({"packages": {".": {"extra-files": []}}}), encoding="utf-8")
    out = run(root).stdout
    for needle in ("LICENSE missing", "'files' allowlist", "publishConfig.access", "'check:pack'", "extra-files misses"):
        assert needle in out, needle


def test_independent_versions_allowed(tmp_path):
    root = repo(tmp_path, ("@me/core", {}), ("@me/vue", {"version": "3.0.0"}), release=False)
    assert run(root, "--independent").returncode == 0


def test_ng_packagr_package_needs_no_files_allowlist(tmp_path):
    root = repo(tmp_path, ("@me/core", {}), ("@me/angular", {"files": None}))
    assert "allowlist" in run(root).stdout
    (root / "packages/angular/ng-package.json").write_text("{}", encoding="utf-8")
    assert run(root).returncode == 0

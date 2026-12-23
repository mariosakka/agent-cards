import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "seo_files.py"
BASE = "https://me.github.io/proj/"
PAGE = '<!doctype html><title>Proj</title><meta name="description" content="A long enough description of the project."><link rel="canonical" href="%s">'


def run(site, *args):
    return subprocess.run([sys.executable, str(SCRIPT), str(site), "--base-url", BASE, *args], capture_output=True, text=True)


def site(tmp_path, canonical=BASE):
    (tmp_path / "index.html").write_text(PAGE % canonical, encoding="utf-8")
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo" / "index.html").write_text(PAGE % (BASE + "demo/"), encoding="utf-8")
    return tmp_path


def test_writes_sitemap_and_robots_then_passes_check(tmp_path):
    site(tmp_path)
    assert run(tmp_path).returncode == 0
    assert f"<loc>{BASE}</loc>" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{BASE}demo/</loc>" in (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert f"Sitemap: {BASE}sitemap.xml" in (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert run(tmp_path, "--check").returncode == 0


def test_check_fails_when_files_missing_or_canonical_wrong(tmp_path):
    site(tmp_path, canonical="https://other.example/")
    out = run(tmp_path, "--check")
    assert out.returncode == 1
    assert "sitemap.xml missing" in out.stdout and "canonical is https://other.example/" in out.stdout


def test_missing_description_is_reported_and_bad_base_url_rejected(tmp_path):
    (tmp_path / "index.html").write_text("<title>Proj</title>", encoding="utf-8")
    assert "meta description missing" in run(tmp_path).stdout
    bad = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path), "--base-url", "http://x/"], capture_output=True, text=True)
    assert bad.returncode != 0

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_project_site_config_is_valid():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "site" / "make_pages_site.py"), str(ROOT), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout

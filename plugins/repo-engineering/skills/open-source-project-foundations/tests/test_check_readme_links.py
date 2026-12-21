import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_readme_links.py"
GOOD = "# P\n\n## Install\n\n```sh\nnpm i p\n```\n\n![x](https://e.com/x.png) [d](#install)\n\n## Contributing\n\n## License\n"


def run(tmp_path, text):
    f = tmp_path / "README.md"
    f.write_text(text, encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), str(f)], capture_output=True, text=True)


def test_clean_readme_passes(tmp_path):
    r = run(tmp_path, GOOD)
    assert r.returncode == 0, r.stdout


def test_relative_image_and_link_are_rejected(tmp_path):
    out = run(tmp_path, GOOD + "![a](docs/a.png) [b](./CONTRIBUTING.md) <img src=\"pics/c.gif\">\n").stdout
    for t in ("docs/a.png", "./CONTRIBUTING.md", "pics/c.gif"):
        assert t in out


def test_links_inside_code_are_ignored(tmp_path):
    assert run(tmp_path, GOOD + "\n```md\n![a](rel.png)\n```\n").returncode == 0


def test_untagged_fence_and_missing_sections(tmp_path):
    out = run(tmp_path, "# P\n\n```\ncode\n```\n").stdout
    assert "no language tag" in out and "'install'" in out and "'license'" in out

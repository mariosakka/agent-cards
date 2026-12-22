import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "make_pages_site.py"
PKG = {"name": "@me/thing", "version": "1.2.3", "description": "A thing that does one job well.", "license": "MIT",
       "repository": {"type": "git", "url": "git+https://github.com/me/thing.git"}}
GOOD = {"title": "thing", "tagline": "Does one job.", "install": "npm install @me/thing",
        "hero": {"src": "docs/images/hero.png", "alt": "The thing at work"}, "features": ["Small", "Typed"]}


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


def repo(tmp_path, config=None, extra_pkgs=(), manifest=True):
    if manifest:
        (tmp_path / "package.json").write_text(json.dumps(PKG), encoding="utf-8")
    (tmp_path / "docs" / "images").mkdir(parents=True)
    (tmp_path / "docs" / "images" / "hero.png").write_bytes(b"png")
    for name in extra_pkgs:
        d = tmp_path / "packages" / name
        d.mkdir(parents=True)
        (d / "package.json").write_text(json.dumps({"name": f"@me/{name}", "description": f"The {name} part."}), encoding="utf-8")
    if config is not None:
        (tmp_path / "docs" / "site.json").write_text(json.dumps(config), encoding="utf-8")
    return tmp_path


def test_init_writes_a_starter_config_with_todos(tmp_path):
    repo(tmp_path)
    assert run(tmp_path, "--init").returncode == 0
    cfg = json.loads((tmp_path / "docs" / "site.json").read_text(encoding="utf-8"))
    assert cfg["install"] == "npm install @me/thing" and cfg["hero"]["src"] == "docs/images/hero.png"
    assert run(tmp_path, "--check").returncode == 1  # TODO alt text and features must be replaced


def test_init_refuses_to_overwrite(tmp_path):
    repo(tmp_path, GOOD)
    assert run(tmp_path, "--init").returncode == 1


def test_build_writes_page_assets_and_nojekyll(tmp_path):
    repo(tmp_path, GOOD, extra_pkgs=("core", "react"))
    out = tmp_path / "out"
    r = run(tmp_path, "--out", out)
    assert r.returncode == 0, r.stdout
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "npm install @me/thing" in page and 'alt="The thing at work"' in page
    assert "https://github.com/me/thing" in page and "@me/react" in page and "<script" not in page
    assert (out / "docs/images/hero.png").is_file() and (out / ".nojekyll").is_file()
    assert "https://me.github.io/thing/docs/images/hero.png" in page  # absolute og:image
    assert "https://www.npmjs.com/package/@me/thing" in page


def test_text_is_escaped(tmp_path):
    repo(tmp_path, {**GOOD, "tagline": "<script>alert(1)</script>", "features": ["a & b <i>"]})
    out = tmp_path / "out"
    assert run(tmp_path, "--out", out).returncode == 0
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "<script>alert" not in page and "a &amp; b &lt;i&gt;" in page


def test_javascript_links_are_rejected(tmp_path):
    repo(tmp_path, {**GOOD, "links": [{"label": "x", "href": "javascript:alert(1)"}]})
    assert "must be https:// or relative" in run(tmp_path, "--check").stdout


def test_paths_that_leave_the_repo_are_rejected(tmp_path):
    repo(tmp_path, {**GOOD, "gallery": [{"src": "../secret.png", "alt": "x"}]})
    assert "leaves the repository" in run(tmp_path, "--check").stdout


def test_missing_image_and_missing_alt_are_reported(tmp_path):
    repo(tmp_path, {**GOOD, "gallery": [{"src": "docs/images/nope.png", "alt": "x"}, {"src": "docs/images/hero.png", "alt": ""}]})
    out = run(tmp_path, "--check").stdout
    assert "does not exist" in out and "write real alt text" in out


def test_private_root_is_skipped_and_workspace_packages_listed(tmp_path):
    repo(tmp_path, GOOD, extra_pkgs=("core",))
    (tmp_path / "package.json").write_text(json.dumps({**PKG, "private": True}), encoding="utf-8")
    r = run(tmp_path, "--out", tmp_path / "out")
    assert r.returncode == 0, r.stdout
    assert "@me/core" in (tmp_path / "out" / "index.html").read_text(encoding="utf-8")


def test_python_project_uses_pypi(tmp_path):
    repo(tmp_path, {**GOOD, "install": "pip install thingy"}, manifest=False)
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "thingy"\nversion = "0.3.0"\ndescription = "A python thing."\nlicense = {text = "MIT"}\n[project.urls]\nRepository = "https://github.com/me/thingy"\n', encoding="utf-8")
    out = tmp_path / "out"
    r = run(tmp_path, "--out", out)
    assert r.returncode == 0, r.stdout
    page = (out / "index.html").read_text(encoding="utf-8")
    assert "https://pypi.org/project/thingy/" in page and ">PyPI<" in page and "https://github.com/me/thingy" in page


def test_rust_project_uses_crates_io_and_cargo_add(tmp_path):
    repo(tmp_path, manifest=False)
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "widget"\nversion = "1.0.0"\ndescription = "A rust widget."\nlicense = "MIT"\nrepository = "https://github.com/me/widget"\n', encoding="utf-8")
    assert run(tmp_path, "--init").returncode == 0
    cfg = json.loads((tmp_path / "docs" / "site.json").read_text(encoding="utf-8"))
    assert cfg["install"] == "cargo add widget"


def test_no_manifest_is_a_clear_error(tmp_path):
    repo(tmp_path, GOOD, manifest=False)
    r = run(tmp_path, "--check")
    assert r.returncode == 1 and "no public package found" in r.stdout


def test_no_manifest_works_when_site_json_names_the_repository(tmp_path):
    repo(tmp_path, {**GOOD, "install": "/plugin marketplace add me/thing", "repository": "https://github.com/me/thing", "license": "MIT"}, manifest=False)
    assert run(tmp_path).returncode == 0
    page = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert "github.com/me/thing" in page and "npmjs" not in page and "Version" not in page and "MIT licensed." in page


def test_groups_theme_and_floating_hero(tmp_path):
    repo(tmp_path, {**GOOD, "hero": {**GOOD["hero"], "float": True}, "theme": {"bg": "#101820", "accent": "#ffc846", "on": "#101820"},
                    "groups": [{"title": "Skills", "text": "All of them.", "items": [{"name": "a<b>", "text": "does a"}, {"name": "b", "text": "does b"}]}]})
    assert run(tmp_path).returncode == 0
    page = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert page.count('class="card"') == 2 and "a&lt;b&gt;" in page and "<b>" not in page
    assert ":root{--bg:#101820;--accent:#ffc846;--on:#101820}" in page and 'class="float"' in page and "prefers-reduced-motion" in page


def test_bad_theme_colour_is_rejected(tmp_path):
    repo(tmp_path, {**GOOD, "theme": {"bg": "red", "nope": "#000000"}})
    r = run(tmp_path, "--check")
    assert r.returncode == 1 and "theme.bg" in r.stdout and "theme.nope" in r.stdout


def test_modals_stats_marquee_highlights_and_nav(tmp_path):
    item = {"name": "x<y>", "text": "short", "long": "longer", "when": "always", "bullets": ["one", "two"], "code": "run <it>"}
    repo(tmp_path, {**GOOD, "stats": [{"value": 2, "label": "plugins"}], "marquee": {"label": "Works with", "items": ["A", "B"]},
                    "highlights": [{"title": "First", "text": "t1"}, {"title": "Second", "text": "t2"}],
                    "groups": [{"title": "Skill set", "nav": "Skills", "items": [item, {"name": "plain", "text": "no extras"}]}]})
    assert run(tmp_path).returncode == 0
    page = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert page.count("popovertarget=") == 2 and page.count("popover class=") == 1 and 'id="m-skill-set-x-y"' in page
    assert "x&lt;y&gt;" in page and "run &lt;it&gt;" in page and "<y>" not in page and "<it>" not in page
    assert '<a href="#skill-set">Skills</a>' in page and 'id="skill-set"' in page
    assert "<b>01</b>" in page and "<b>02</b>" in page and 'class="marquee"' in page and "<b>2</b>" in page
    assert page.count('class="card"') == 2  # one button card, one plain card


def test_pixel_font_deck_and_seamless_marquee(tmp_path):
    repo(tmp_path, {**GOOD, "pixel": True, "deck": [{"title": "A<b>", "text": "a"}, {"title": "B", "text": "b"}, {"title": "C", "text": "c"}, {"title": "D", "text": "dropped"}],
                    "font": {"family": "Pixel One", "regular": "docs/images/hero.png", "body": "ui-monospace, 'Cascadia Mono'"},
                    "marquee": {"items": ["X", "Y"]}})
    assert run(tmp_path).returncode == 0
    page = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert '<body class="pixel">' in page and page.count('class="dcard"') == 3 and "A&lt;b&gt;" in page
    assert '@font-face{font-family:"Pixel One";src:url("docs/images/hero.png")' in page and "body{font-family:ui-monospace" in page
    assert (tmp_path / "site" / "docs" / "images" / "hero.png").is_file()
    assert page.count("<span>X</span>") == 4 and "gap:2.5rem" not in page  # 4 padded copies, no gap: -50% lands exactly on a repeat


def test_bad_font_values_are_rejected(tmp_path):
    repo(tmp_path, {**GOOD, "font": {"family": "x;}body{display:none", "regular": "docs/images/hero.png"}})
    r = run(tmp_path, "--check")
    assert r.returncode == 1 and "font.family" in r.stdout
    (tmp_path / "docs" / "site.json").write_text(json.dumps({**GOOD, "font": {"family": "Ok", "regular": "docs/images/hero.png", "body": "a}b"}}), encoding="utf-8")
    r = run(tmp_path, "--check")
    assert r.returncode == 1 and "font.body" in r.stdout


def test_workflow_template_pins_actions_to_commits():
    text = (Path(__file__).resolve().parents[1] / "assets" / "pages.yml").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "uses:" in line:
            assert len(line.split("@")[1].split()[0]) == 40, line


def test_demos_get_an_open_full_page_link_and_fullscreen_iframe(tmp_path):
    repo(tmp_path, {**GOOD, "demos": [{"title": "Try <script>x</script>", "src": "out/demo.html"}]})
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "demo.html").write_text("<p>demo</p>", encoding="utf-8")
    out = tmp_path / "site"
    assert run(tmp_path, "--out", out).returncode == 0
    page = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="out/demo.html" target="_blank" rel="noopener"' in page and ">Open full page</a>" in page
    assert 'aria-label="Open full page: Try &lt;script&gt;x&lt;/script&gt;"' in page
    assert "allowfullscreen" in page and 'allow="fullscreen"' in page and "<script>x" not in page

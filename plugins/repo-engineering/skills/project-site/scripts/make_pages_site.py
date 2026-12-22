#!/usr/bin/env python3
"""Generate a static GitHub Pages site for a software project from its manifest and docs/site.json.

Usage:
  make_pages_site.py <repo> --init            write a starter docs/site.json inferred from the repo
  make_pages_site.py <repo> [--out DIR]       build the site into DIR (default <repo>/site)
  make_pages_site.py <repo> --check           validate docs/site.json and its files, write nothing

Manifests understood: package.json (plus packages/*/package.json workspaces), pyproject.toml ([project]) and
Cargo.toml ([package]); the first found names the project. Works for any language that publishes to
npm, PyPI or crates.io, and for projects with no manifest by giving title, tagline, install and `repository` (and optionally `license`) in docs/site.json.

The site is one index.html with inline CSS (no JavaScript, no external requests), the
images and demo pages that docs/site.json names (copied under their repo-relative
paths), and a .nojekyll file. Text is HTML-escaped; links must be https:// or relative.
Standard library only. Exit 1 on any problem.

docs/site.json (all keys optional except what --init infers):
  title, tagline, install, accent, hero {src, alt}, features [str],
  groups [{title, text, items [{name, text}]}] (a card grid), theme {bg, fg, muted, card, line, accent, accent2, accent3, on} (#rrggbb),
  hero.float (true: borderless, gently floating), demos [{title, src, height}], gallery [{src, alt, caption}],
  sections [{title, text, code, lang, image {src, alt}}], links [{label, href}]
"""
import argparse
import html
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path
from urllib.parse import urlparse

CONFIG = Path("docs/site.json")
LABEL = {"www.npmjs.com": "npm", "pypi.org": "PyPI", "crates.io": "crates.io"}
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
THEME_KEYS = {"bg", "fg", "muted", "card", "line", "accent", "accent2", "accent3", "on"}


def _license(value):
    return value.get("text") or value.get("file", "") if isinstance(value, dict) else (value or "")


def load_packages(repo):
    """Normalised public packages: name, version, description, license, repository (URL), registry (URL), install (command)."""
    found = []
    if (repo / "package.json").is_file():
        root = json.loads((repo / "package.json").read_text(encoding="utf-8"))
        manifests = [] if root.get("private") else [root]
        for manifest in sorted(repo.glob("packages/*/package.json")):
            manifests.append(json.loads(manifest.read_text(encoding="utf-8")))
        for pkg in manifests:
            if pkg.get("private") or not pkg.get("name"):
                continue
            url = pkg.get("repository")
            found.append({"name": pkg["name"], "version": pkg.get("version", ""), "description": pkg.get("description", ""), "license": pkg.get("license", ""),
                          "repository": url.get("url", "") if isinstance(url, dict) else (url or ""),
                          "registry": f"https://www.npmjs.com/package/{pkg['name']}", "install": f"npm install {pkg['name']}"})
    if (repo / "pyproject.toml").is_file():
        p = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8")).get("project", {})
        urls = {k.lower(): v for k, v in p.get("urls", {}).items()}
        if p.get("name"):
            found.append({"name": p["name"], "version": p.get("version", ""), "description": p.get("description", ""), "license": _license(p.get("license")),
                          "repository": urls.get("repository") or urls.get("source") or urls.get("homepage", ""),
                          "registry": f"https://pypi.org/project/{p['name']}/", "install": f"pip install {p['name']}"})
    if (repo / "Cargo.toml").is_file():
        c = tomllib.loads((repo / "Cargo.toml").read_text(encoding="utf-8")).get("package", {})
        if c.get("name"):
            found.append({"name": c["name"], "version": c.get("version", ""), "description": c.get("description", ""), "license": c.get("license", ""),
                          "repository": c.get("repository", ""), "registry": f"https://crates.io/crates/{c['name']}", "install": f"cargo add {c['name']}"})
    return found


def manifestless(cfg):
    """A project with no package manifest (a content repo, a marketplace): docs/site.json names the repository."""
    if not cfg.get("repository"):
        return []
    return [{"name": cfg.get("title", ""), "version": "", "description": cfg.get("tagline", ""), "license": cfg.get("license", ""),
             "repository": cfg["repository"], "registry": "", "install": cfg.get("install", "")}]


def repo_slug(pkgs):
    for pkg in pkgs:
        url = pkg.get("repository", "")
        m = re.search(r"github\.com[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?(?:/|$)", url)
        if m:
            return m.group(1), m.group(2)
    return None


def init_config(repo, pkgs):
    main = pkgs[0]
    images = sorted(p for p in (repo / "docs").rglob("*") if p.suffix.lower() in IMAGE_EXT) if (repo / "docs").is_dir() else []
    hero = next((p for p in images if re.search(r"hero|front|banner", p.stem)), images[0] if images else None)
    return {
        "title": main["name"].split("/")[-1],
        "tagline": main.get("description", ""),
        "install": main["install"],
        "accent": "#1f6f4a",
        "hero": {"src": hero.relative_to(repo).as_posix(), "alt": "TODO: describe the picture"} if hero else None,
        "features": ["TODO: three to five short, concrete benefits"],
        "gallery": [{"src": p.relative_to(repo).as_posix(), "alt": "TODO: describe the picture", "caption": p.stem.replace("-", " ")} for p in images[:6] if p != hero],
    }


def safe_url(value, errors, where):
    if value.startswith(("http://", "https://")) or not urlparse(value).scheme:
        return value
    errors.append(f"{where}: link {value!r} must be https:// or relative")
    return "#"


def asset(repo, rel, errors, where, files):
    path = (repo / rel).resolve()
    try:
        path.relative_to(repo.resolve())
    except ValueError:
        errors.append(f"{where}: {rel} leaves the repository")
        return rel
    if not path.is_file():
        errors.append(f"{where}: {rel} does not exist (build or generate it first)")
    else:
        files.add(rel)
    return rel


def image_tag(repo, img, errors, where, files, cls=""):
    if not isinstance(img, dict) or not img.get("src"):
        errors.append(f"{where}: needs src and alt")
        return ""
    if not img.get("alt") or img["alt"].startswith("TODO"):
        errors.append(f"{where}: write real alt text for {img['src']}")
    src = asset(repo, img["src"], errors, where, files)
    return f'<img src="{html.escape(src)}" alt="{html.escape(img.get("alt", ""))}" loading="lazy"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>'


def render(repo, cfg, pkgs, errors, files):
    e = html.escape
    slug = repo_slug(pkgs)
    gh = f"https://github.com/{slug[0]}/{slug[1]}" if slug else None
    site_url = f"https://{slug[0]}.github.io/{slug[1]}/" if slug else None
    title, tagline = cfg.get("title"), cfg.get("tagline")
    if not title or not tagline or "TODO" in tagline:
        errors.append("title and a real tagline are required")
    accent = cfg.get("accent", "#1f6f4a")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        errors.append("accent must be a #rrggbb colour")
        accent = "#1f6f4a"
    theme_vars = []
    for key, value in cfg.get("theme", {}).items():
        if key in THEME_KEYS and re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
            theme_vars.append(f"--{key}:{value}")
        else:
            errors.append(f"theme.{key} must be a #rrggbb colour and one of {', '.join(sorted(THEME_KEYS))}")
    theme_css = ":root{" + ";".join(theme_vars) + "}" if theme_vars else ""
    main = pkgs[0]
    hero = cfg.get("hero")
    og = f'<meta property="og:image" content="{e(site_url + hero["src"])}">' if hero and site_url else ""
    out = [f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title or "")}: {e(tagline or "")}</title>
<meta name="description" content="{e(tagline or "")}">
<meta property="og:title" content="{e(title or "")}"><meta property="og:description" content="{e(tagline or "")}">{og}
{f'<link rel="canonical" href="{e(site_url)}">' if site_url else ""}
<style>
:root{{--accent:{accent};--accent2:{accent};--accent3:{accent};--on:#fff;--bg:#fbfaf6;--fg:#1b1b18;--muted:#5d5b53;--card:#fff;--line:#e3e0d6}}
@media(prefers-color-scheme:dark){{:root{{--bg:#15160f;--fg:#ecebe3;--muted:#a9a79b;--card:#1d1e16;--line:#33342a}}}}
*{{box-sizing:border-box}}body{{margin:0;font:1rem/1.6 system-ui,sans-serif;background:var(--bg);color:var(--fg)}}
main{{max-width:60rem;margin:0 auto;padding:0 1.25rem 4rem}}a{{color:var(--accent)}}
header{{padding:4rem 0 2rem}}h1{{font-size:clamp(2.2rem,6vw,3.6rem);margin:0 0 .5rem;line-height:1.1}}
.tag{{font-size:1.25rem;color:var(--muted);margin:0 0 1.5rem;max-width:42rem}}
pre{{background:var(--card);border:1px solid var(--line);border-radius:.5rem;padding:.9rem 1rem;overflow-x:auto;font-size:.9rem}}
.btns a{{display:inline-block;margin:.25rem .5rem .25rem 0;padding:.5rem 1rem;border-radius:.5rem;border:1px solid var(--accent);text-decoration:none;font-weight:600}}
.btns a.primary{{background:var(--accent);color:var(--on)}}h2{{margin:3rem 0 1rem;font-size:1.6rem}}
img{{max-width:100%;height:auto;border-radius:.5rem;border:1px solid var(--line)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(16rem,1fr));gap:1rem}}figure{{margin:0}}figcaption{{font-size:.85rem;color:var(--muted)}}
.demo-head{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1rem;margin:3rem 0 1rem}}.demo-head h2{{margin:0}}.demo-head a{{display:inline-block;padding:.35rem .8rem;border-radius:.5rem;border:1px solid var(--accent);text-decoration:none;font-weight:600;font-size:.9rem;white-space:nowrap}}
iframe{{width:100%;border:1px solid var(--line);border-radius:.5rem;background:#fff}}
table{{width:100%;border-collapse:collapse}}td,th{{text-align:left;padding:.5rem;border-bottom:1px solid var(--line)}}
footer{{margin-top:4rem;color:var(--muted);font-size:.9rem}}
@keyframes rise{{from{{opacity:0;transform:translateY(16px)}}to{{opacity:1;transform:none}}}}
@keyframes bob{{50%{{transform:translateY(-10px)}}}}
body{{background-image:radial-gradient(60rem 28rem at 50% -8%,color-mix(in srgb,var(--accent) 16%,transparent),transparent);background-repeat:no-repeat}}
h1{{background:linear-gradient(90deg,var(--accent),var(--accent2));-webkit-background-clip:text;background-clip:text;color:transparent}}
header>*{{animation:rise .7s both}}header>:nth-child(2){{animation-delay:.1s}}header>:nth-child(3){{animation-delay:.2s}}header>:nth-child(4){{animation-delay:.3s}}
.float{{display:block;margin:0 auto;max-width:min(22rem,100%);border:0;border-radius:0;animation:bob 6s ease-in-out infinite}}
.btns a{{transition:transform .2s,box-shadow .2s}}.btns a:hover{{transform:translateY(-2px);box-shadow:0 .4rem 1rem color-mix(in srgb,var(--accent) 30%,transparent)}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(17rem,1fr));gap:1rem}}
.card{{background:var(--card);border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:.6rem;padding:1rem 1.1rem;transition:transform .25s,box-shadow .25s;animation:rise .6s both}}
.card:nth-child(3n+2){{border-top-color:var(--accent2)}}.card:nth-child(3n){{border-top-color:var(--accent3)}}
.card:nth-child(2){{animation-delay:.05s}}.card:nth-child(3){{animation-delay:.1s}}.card:nth-child(4){{animation-delay:.15s}}.card:nth-child(5){{animation-delay:.2s}}.card:nth-child(6){{animation-delay:.25s}}
.card:hover{{transform:translateY(-5px);box-shadow:0 .8rem 1.6rem rgba(0,0,0,.25)}}
.card h3{{margin:.1rem 0 .4rem;font-size:1.05rem}}.card p{{margin:0;color:var(--muted);font-size:.93rem}}.lead{{color:var(--muted);max-width:42rem}}
@supports(animation-timeline:view()){{.card,h2,pre,figure,iframe{{animation:rise linear both;animation-timeline:view();animation-range:entry 0% entry 35%}}.card:nth-child(n){{animation-delay:0s}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
{theme_css}
</style></head><body><main>
<header><h1>{e(title or "")}</h1><p class="tag">{e(tagline or "")}</p>"""]
    if cfg.get("install"):
        out.append(f"<pre><code>{e(cfg['install'])}</code></pre>")
    btns = []
    if gh:
        btns.append(f'<a class="primary" href="{e(gh)}">GitHub</a>')
    if main["registry"]:
        btns.append(f'<a href="{e(main["registry"])}">{e(LABEL.get(urlparse(main["registry"]).hostname, "registry"))}</a>')
    for link in cfg.get("links", []):
        btns.append(f'<a href="{e(safe_url(link["href"], errors, "links"))}">{e(link["label"])}</a>')
    out.append(f'<p class="btns">{"".join(btns)}</p></header>')
    if hero:
        out.append(image_tag(repo, hero, errors, "hero", files, "float" if hero.get("float") else ""))
    features = [f for f in cfg.get("features", []) if f]
    if any("TODO" in f for f in features):
        errors.append("features still contain TODO")
    if features:
        out.append("<h2>Why use it</h2><ul>" + "".join(f"<li>{e(f)}</li>" for f in features) + "</ul>")
    for g in cfg.get("groups", []):
        out.append(f'<h2>{e(g.get("title", ""))}</h2>')
        if g.get("text"):
            out.append(f'<p class="lead">{e(g["text"])}</p>')
        out.append('<div class="cards">' + "".join(f'<div class="card"><h3>{e(i.get("name", ""))}</h3><p>{e(i.get("text", ""))}</p></div>' for i in g.get("items", [])) + "</div>")
    for d in cfg.get("demos", []):
        src = asset(repo, d.get("src", ""), errors, "demos", files)
        t = e(d.get("title", "Demo"))
        out.append(f'<div class="demo-head"><h2>{t}</h2><a href="{e(src)}" target="_blank" rel="noopener" aria-label="Open full page: {t}">Open full page</a></div>'
                   f'<iframe src="{e(src)}" title="{t}" height="{int(d.get("height", 520))}" loading="lazy" allow="fullscreen" allowfullscreen></iframe>')
    for s in cfg.get("sections", []):
        out.append(f'<h2>{e(s.get("title", ""))}</h2>')
        if s.get("text"):
            out.append(f'<p>{e(s["text"])}</p>')
        if s.get("code"):
            out.append(f'<pre><code class="language-{e(s.get("lang", "text"))}">{e(s["code"])}</code></pre>')
        if s.get("image"):
            out.append(image_tag(repo, s["image"], errors, f'section {s.get("title", "")}', files))
    if cfg.get("gallery"):
        out.append('<h2>Gallery</h2><div class="grid">')
        for g in cfg["gallery"]:
            cap = f'<figcaption>{e(g["caption"])}</figcaption>' if g.get("caption") else ""
            out.append(f"<figure>{image_tag(repo, g, errors, 'gallery', files)}{cap}</figure>")
        out.append("</div>")
    if len(pkgs) > 1:
        out.append("<h2>Packages</h2><table><tr><th>Package</th><th>What it is</th></tr>")
        for p in pkgs:
            out.append(f'<tr><td><a href="{e(p["registry"])}"><code>{e(p["name"])}</code></a></td><td>{e(p.get("description", ""))}</td></tr>')
        out.append("</table>")
    lic = main.get("license", "")
    out.append(f'<footer><p>{e(lic)} licensed.{f" Version {e(main['version'])}." if main.get("version") else ""}{f" Source on <a href={chr(34)}{e(gh)}{chr(34)}>GitHub</a>." if gh else ""}</p></footer></main></body></html>')
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--out")
    ap.add_argument("--init", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    pkgs = load_packages(repo)
    cfg_path = repo / CONFIG
    if not pkgs and cfg_path.is_file():
        pkgs = manifestless(json.loads(cfg_path.read_text(encoding="utf-8")))
    if not pkgs:
        print("no public package found: need a non-private package.json, pyproject.toml [project] or Cargo.toml [package], or `repository` in docs/site.json")
        return 1
    if a.init:
        if cfg_path.exists():
            print(f"{CONFIG} exists; not overwriting")
            return 1
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(json.dumps({k: v for k, v in init_config(repo, pkgs).items() if v}, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {CONFIG}: replace every TODO, then run again without --init")
        return 0
    if not cfg_path.is_file():
        print(f"{CONFIG} missing: run with --init first")
        return 1
    errors, files = [], set()
    page = render(repo, json.loads(cfg_path.read_text(encoding="utf-8")), pkgs, errors, files)
    if errors:
        print("\n".join(errors))
        return 1
    if not a.check:
        out = Path(a.out) if a.out else repo / "site"
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        (out / "index.html").write_text(page, encoding="utf-8")
        (out / ".nojekyll").write_text("", encoding="utf-8")
        for rel in sorted(files):
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / rel, out / rel)
        print(f"site written to {out} ({len(files)} files)")
    else:
        print("site config OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

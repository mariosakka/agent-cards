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
  groups [{title, nav, text, items [{name, text, long, when, bullets [str], code, lang}]}] (a card grid; an item with extra fields opens a modal),
  pixel (true: flat pixel-art look with stepped motion and a typed title), font {family, regular, bold, body} (display font files in the repo, copied into the site, used for headings, buttons and labels; body is an optional font stack for running text),
  deck [{title, text}] (up to 3 cards that deal in and fan out in the header), stats [{value, label}], marquee {label, items [str]}, highlights [{title, text}] and highlights_title (animated cards), sections [{..., nav}], theme {bg, fg, muted, card, line, accent, accent2, accent3, on} (#rrggbb),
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


PIXEL_CSS = """
body.pixel{background-image:linear-gradient(45deg,rgba(255,255,255,.03) 25%,transparent 25% 75%,rgba(255,255,255,.03) 75%),linear-gradient(45deg,rgba(255,255,255,.03) 25%,transparent 25% 75%,rgba(255,255,255,.03) 75%);background-size:16px 16px;background-position:0 0,8px 8px}
body.pixel img{image-rendering:pixelated}body.pixel .orbs{display:none}
body.pixel h1{background:none;-webkit-text-fill-color:currentColor;color:var(--accent);text-shadow:4px 4px 0 #000;animation:type 1.1s steps(12) both}
body.pixel h1::after{content:"";display:inline-block;width:.4em;height:.75em;margin-left:.2em;background:var(--accent2);animation:blink 1s steps(1) infinite}
@keyframes type{from{clip-path:inset(-12px 100% -12px -12px)}to{clip-path:inset(-12px -24px -12px -12px)}}@keyframes blink{50%{opacity:0}}
body.pixel h1{font-size:clamp(1.5rem,5.2vw,2.5rem)}body.pixel h2{font-size:1.15rem}body.pixel h3{font-size:.8rem}body.pixel h4{font-size:.65rem}
body.pixel nav.top{font-size:.62rem}body.pixel .btns a{font-size:.7rem}body.pixel .stat b,body.pixel .hl b{font-size:1.1rem}body.pixel .dcard b{font-size:.58em;overflow-wrap:anywhere}body.pixel .more{font-size:.6rem}
body.pixel h2::before{content:"";display:inline-block;width:.5em;height:.5em;margin-right:.6rem;background:var(--accent)}
body.pixel :is(.card,.stat,.hl div,pre,.modal,.x,.dcard){border-radius:0;box-shadow:5px 5px 0 #000}
body.pixel :is(.card,.stat,.hl div,pre,.modal,.x){border-width:3px}body.pixel .card{border-top-width:6px}
body.pixel .hl div::before{display:none}body.pixel .hl div{border-style:solid;border-color:var(--line)}
body.pixel .card:hover,body.pixel .hl div:hover{transform:translate(-3px,-3px);box-shadow:8px 8px 0 #000}
body.pixel .float{width:384px;max-width:100%;animation:bob 3s steps(6) infinite}body.pixel .deck{animation-timing-function:steps(6)}
body.pixel .marquee div{animation-timing-function:steps(80)}
body.pixel :is(.card,.stat,h2,.intro>*){animation-timing-function:steps(5)}body.pixel .dcard{animation-timing-function:steps(8)}
body.pixel .btns a{border:3px solid var(--accent);border-radius:0;box-shadow:4px 4px 0 #000;text-transform:uppercase;letter-spacing:.05em}
body.pixel .btns a:hover{transform:translate(-2px,-2px);box-shadow:6px 6px 0 #000}body.pixel .btns a:active{transform:translate(3px,3px);box-shadow:none}
body.pixel nav.top{text-transform:uppercase;letter-spacing:.06em;border-bottom:3px solid var(--line);backdrop-filter:none;background:var(--bg)}
body.pixel .modal{transition-timing-function:steps(5)}body.pixel .modal::backdrop{backdrop-filter:none;background:rgba(4,8,12,.82)}
"""


def font_css(repo, cfg, errors, files):
    f = cfg.get("font")
    if not f:
        return ""
    fam = f.get("family", "")
    if not re.fullmatch(r"[\w -]+", fam):
        errors.append("font.family must be letters, digits, spaces or hyphens")
        return ""
    faces = []
    for key, weight in (("regular", 400), ("bold", 700)):
        if f.get(key):
            faces.append(f'@font-face{{font-family:"{fam}";src:url("{html.escape(asset(repo, f[key], errors, "font", files))}");font-weight:{weight};font-display:swap}}')
    body = f.get("body", "")
    if body and not re.fullmatch(r"[\w ,'\"-]+", body):
        errors.append("font.body must be a CSS font stack of names, commas, quotes and hyphens")
        body = ""
    display = 'h1,h2,h3,h4,nav.top,.btns a,.stat b,.hl b,.dcard b,.more,.x{font-family:"%s",system-ui,sans-serif%s}' % (fam, "" if f.get("bold") else ";font-weight:400;line-height:1.35")
    return "".join(faces) + display + (f"body{{font-family:{body}}}" if body else "") + "pre,code{font-family:ui-monospace,Consolas,monospace}"


def anchor(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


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
    pixel_css = PIXEL_CSS if cfg.get("pixel") else ""
    font_css_ = font_css(repo, cfg, errors, files)
    main = pkgs[0]
    hero = cfg.get("hero")
    deck = cfg.get("deck", [])[:3]
    split = bool(hero and hero.get("float")) or bool(deck)
    nav = "".join(f'<a href="#{anchor(x["title"])}">{e(x["nav"])}</a>' for x in cfg.get("groups", []) + cfg.get("sections", []) if x.get("nav"))
    nav = f'<nav class="top" aria-label="Page sections">{nav}</nav>' if nav else ""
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
@supports(animation-timeline:view()){{.card,h2,main>pre,figure,iframe{{animation:rise linear both;animation-timeline:view();animation-range:entry 0% entry 35%}}.card:nth-child(n){{animation-delay:0s}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}
html{{scroll-behavior:smooth}}
.orbs{{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none}}.orbs i{{position:absolute;border-radius:50%;filter:blur(70px);opacity:.2;animation:drift 22s ease-in-out infinite alternate}}
.orbs i:nth-child(1){{width:26rem;height:26rem;background:var(--accent);top:-6rem;left:-6rem}}.orbs i:nth-child(2){{width:24rem;height:24rem;background:var(--accent2);right:-6rem;top:30vh;animation-delay:-7s}}.orbs i:nth-child(3){{width:22rem;height:22rem;background:var(--accent3);left:30vw;bottom:-8rem;animation-delay:-14s}}
.deck{{position:relative;width:100%;max-width:26em;height:21em;margin:0 auto;overflow:hidden;font-size:clamp(.62rem,3.6vw,1rem);animation:bob 6s ease-in-out 2s infinite}}
.dcard{{position:absolute;left:50%;top:50%;width:11em;height:15em;margin:-7.5em 0 0 -5.5em;padding:2.4em .9em .9em;display:flex;flex-direction:column;gap:.5em;background:var(--fg);color:var(--bg);border:3px solid var(--bg);box-shadow:6px 6px 0 rgba(0,0,0,.5);transform:translate(var(--x),0) rotate(var(--r));transform-origin:50% 120%;transition:transform .3s;animation:deal 1s cubic-bezier(.2,.9,.3,1.15) backwards}}
.dcard::before{{content:"";position:absolute;inset:0 0 auto 0;height:1.6em;background:var(--c)}}.dcard b{{font-size:1.05em}}.dcard span{{font-size:.82em;opacity:.8}}
.dcard:nth-child(1){{--c:var(--accent3);--r:-16deg;--x:-3em;animation-delay:.2s}}.dcard:nth-child(2){{--c:var(--accent);--r:0deg;--x:0em;animation-delay:.55s;z-index:2}}.dcard:nth-child(3){{--c:var(--accent2);--r:16deg;--x:3em;animation-delay:.9s}}
.deck:hover .dcard:nth-child(1){{transform:translate(-4.2em,-.5em) rotate(-20deg)}}.deck:hover .dcard:nth-child(2){{transform:translate(0,-1.2em)}}.deck:hover .dcard:nth-child(3){{transform:translate(4.2em,-.5em) rotate(20deg)}}
@keyframes deal{{from{{transform:translate(0,-26em) rotate(0) scale(.6);opacity:0}}}}
.split>*{{min-width:0}}
@keyframes drift{{to{{transform:translate(8vw,6vh) scale(1.2)}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.85)}}to{{opacity:1;transform:none}}}}
@keyframes scroll{{to{{transform:translateX(-50%)}}}}
@property --a{{syntax:"<angle>";initial-value:0deg;inherits:false}}
@keyframes spin{{to{{--a:360deg}}}}
nav.top{{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:.2rem 1.4rem;padding:.7rem max(1.25rem,calc(50% - 30rem));backdrop-filter:blur(10px);background:color-mix(in srgb,var(--bg) 75%,transparent);border-bottom:1px solid var(--line)}}
nav.top a{{position:relative;text-decoration:none;color:var(--muted);font-weight:600;font-size:.92rem;transition:color .2s}}nav.top a:hover{{color:var(--fg)}}
nav.top a::after{{content:"";position:absolute;left:0;right:0;bottom:-3px;height:2px;background:var(--accent);transform:scaleX(0);transform-origin:left;transition:transform .25s}}nav.top a:hover::after{{transform:scaleX(1)}}
.split{{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:2rem;align-items:center}}@media(max-width:46rem){{.split{{grid-template-columns:minmax(0,1fr)}}}}
.intro>*{{animation:rise .7s both}}.intro>:nth-child(2){{animation-delay:.1s}}.intro>:nth-child(3){{animation-delay:.2s}}.intro>:nth-child(4){{animation-delay:.3s}}
.stats{{display:flex;flex-wrap:wrap;gap:.75rem;margin:1.25rem 0 0}}.stat{{padding:.6rem 1rem;border:1px solid var(--line);border-radius:.7rem;background:var(--card);animation:pop .6s .4s both}}
.stat:nth-child(2){{animation-delay:.5s}}.stat:nth-child(3){{animation-delay:.6s}}.stat:nth-child(4){{animation-delay:.7s}}
.stat b{{display:block;font-size:1.6rem;line-height:1.1;color:var(--accent)}}.stat span{{font-size:.8rem;color:var(--muted)}}
.marquee{{overflow:hidden;border-block:1px solid var(--line);margin:1rem 0;-webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}}
.marquee div{{display:flex;width:max-content;padding:.8rem 0;animation:scroll 28s linear infinite}}.marquee:hover div{{animation-play-state:paused}}
.marquee span{{color:var(--muted);font-weight:600;white-space:nowrap;padding-right:2.5rem}}.marquee span::before{{content:"\\2726";color:var(--accent);margin-right:.8rem}}
.hl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:1.1rem}}
.hl div{{position:relative;padding:1.4rem;border-radius:1rem;background:var(--card);transition:transform .3s}}.hl div:hover{{transform:translateY(-6px) scale(1.02)}}
.hl div::before{{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;background:conic-gradient(from var(--a),var(--accent),var(--accent2),var(--accent3),var(--accent));-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;animation:spin 6s linear infinite;pointer-events:none}}
.hl b{{display:block;font-size:2rem;color:var(--accent)}}.hl h3{{margin:.3rem 0}}.hl p{{margin:0;color:var(--muted)}}
.card{{position:relative;overflow:hidden}}button.card{{font:inherit;color:inherit;text-align:left;cursor:pointer;width:100%}}
.card::after{{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(120deg,transparent 30%,color-mix(in srgb,var(--accent) 14%,transparent),transparent 70%);transform:translateX(-100%);transition:transform .6s}}.card:hover::after{{transform:translateX(100%)}}
.more{{display:inline-block;margin-top:.7rem;font-size:.82rem;font-weight:700;color:var(--accent);transition:transform .2s}}.more::after{{content:" \\2192"}}.card:hover .more{{transform:translateX(4px)}}
.modal{{margin:auto;width:min(40rem,92vw);max-height:85vh;overflow:auto;padding:1.5rem 1.6rem;border:1px solid var(--line);border-top:4px solid var(--accent);border-radius:1rem;background:var(--card);color:var(--fg);opacity:0;transform:translateY(24px) scale(.96);transition:opacity .28s,transform .28s,overlay .28s allow-discrete,display .28s allow-discrete}}
.modal:popover-open{{opacity:1;transform:none}}@starting-style{{.modal:popover-open{{opacity:0;transform:translateY(24px) scale(.96)}}}}
.modal::backdrop{{background:rgba(4,8,12,.72);backdrop-filter:blur(6px);opacity:0;transition:opacity .28s,overlay .28s allow-discrete,display .28s allow-discrete}}.modal:popover-open::backdrop{{opacity:1}}@starting-style{{.modal:popover-open::backdrop{{opacity:0}}}}
.mhead{{display:flex;justify-content:space-between;align-items:start;gap:1rem}}.mhead h3{{margin:0;font-size:1.4rem}}
.x{{font:inherit;font-size:1.5rem;line-height:1;background:none;border:1px solid var(--line);color:var(--muted);border-radius:.5rem;width:2.2rem;height:2.2rem;cursor:pointer;transition:transform .2s,color .2s}}.x:hover{{color:var(--fg);transform:rotate(90deg)}}
.modal h4{{margin:1.1rem 0 .3rem;color:var(--accent);font-size:.78rem;text-transform:uppercase;letter-spacing:.08em}}.modal ul{{margin:.3rem 0;padding-left:1.2rem}}.modal li{{margin:.25rem 0}}
@supports not selector(:popover-open){{.modal,.more{{display:none}}}}
{theme_css}{font_css_}{pixel_css}
</style></head><body{' class="pixel"' if cfg.get('pixel') else ''}><div class="orbs"><i></i><i></i><i></i></div>{nav}<main>
<header{' class="split"' if split else ""}>{'<div class="intro">' if split else ""}<h1>{e(title or "")}</h1><p class="tag">{e(tagline or "")}</p>"""]
    if cfg.get("install"):
        out.append(f"<pre><code>{e(cfg['install'])}</code></pre>")
    btns = []
    if gh:
        btns.append(f'<a class="primary" href="{e(gh)}">GitHub</a>')
    if main["registry"]:
        btns.append(f'<a href="{e(main["registry"])}">{e(LABEL.get(urlparse(main["registry"]).hostname, "registry"))}</a>')
    for link in cfg.get("links", []):
        btns.append(f'<a href="{e(safe_url(link["href"], errors, "links"))}">{e(link["label"])}</a>')
    out.append(f'<p class="btns">{"".join(btns)}</p>')
    if cfg.get("stats"):
        out.append('<div class="stats">' + "".join(f'<div class="stat"><b>{e(str(x["value"]))}</b><span>{e(x["label"])}</span></div>' for x in cfg["stats"]) + "</div>")
    if split:
        out.append("</div>")
    if deck:
        out.append('<div class="deck">' + "".join(f'<div class="dcard"><b>{e(d["title"])}</b><span>{e(d.get("text", ""))}</span></div>' for d in deck) + "</div>")
    elif hero and split:
        out.append(image_tag(repo, hero, errors, "hero", files, "float"))
    out.append("</header>")
    if hero and not split:
        out.append(image_tag(repo, hero, errors, "hero", files))
    mq = cfg.get("marquee")
    if mq and mq.get("items"):
        spans = "".join(f"<span>{e(x)}</span>" for x in mq["items"])
        out.append(f'<div class="marquee" role="img" aria-label="{e(mq.get("label", "Works with"))}: {e(", ".join(mq["items"]))}"><div aria-hidden="true">{spans * 4}</div></div>')
    if cfg.get("highlights"):
        out.append(f'<h2>{e(cfg.get("highlights_title", "Why use it"))}</h2><div class="hl">' + "".join(f'<div><b>{n:02d}</b><h3>{e(h["title"])}</h3><p>{e(h["text"])}</p></div>' for n, h in enumerate(cfg["highlights"], 1)) + "</div>")
    modals = []
    features = [f for f in cfg.get("features", []) if f]
    if any("TODO" in f for f in features):
        errors.append("features still contain TODO")
    if features:
        out.append("<h2>Why use it</h2><ul>" + "".join(f"<li>{e(f)}</li>" for f in features) + "</ul>")
    for g in cfg.get("groups", []):
        out.append(f'<h2 id="{anchor(g.get("title", ""))}">{e(g.get("title", ""))}</h2>')
        if g.get("text"):
            out.append(f'<p class="lead">{e(g["text"])}</p>')
        cards = []
        for i in g.get("items", []):
            name, text = e(i.get("name", "")), e(i.get("text", ""))
            if not any(i.get(k) for k in ("long", "bullets", "when", "code")):
                cards.append(f'<div class="card"><h3>{name}</h3><p>{text}</p></div>')
                continue
            mid = f'm-{anchor(g.get("title", ""))}-{anchor(i.get("name", ""))}'
            cards.append(f'<button class="card" type="button" popovertarget="{mid}"><h3>{name}</h3><p>{text}</p><span class="more">Details</span></button>')
            body = f'<p class="lead">{text}</p>'
            if i.get("long"):
                body += f'<p>{e(i["long"])}</p>'
            if i.get("when"):
                body += f'<h4>Use it when</h4><p>{e(i["when"])}</p>'
            if i.get("bullets"):
                body += "<h4>What it does</h4><ul>" + "".join(f"<li>{e(b)}</li>" for b in i["bullets"]) + "</ul>"
            if i.get("code"):
                body += f'<h4>Try it</h4><pre><code class="language-{e(i.get("lang", "text"))}">{e(i["code"])}</code></pre>'
            modals.append(f'<div id="{mid}" popover class="modal"><div class="mhead"><h3>{name}</h3><button class="x" type="button" popovertarget="{mid}" popovertargetaction="hide" aria-label="Close">&times;</button></div>{body}</div>')
        out.append('<div class="cards">' + "".join(cards) + "</div>")
    for d in cfg.get("demos", []):
        src = asset(repo, d.get("src", ""), errors, "demos", files)
        t = e(d.get("title", "Demo"))
        out.append(f'<div class="demo-head"><h2>{t}</h2><a href="{e(src)}" target="_blank" rel="noopener" aria-label="Open full page: {t}">Open full page</a></div>'
                   f'<iframe src="{e(src)}" title="{t}" height="{int(d.get("height", 520))}" loading="lazy" allow="fullscreen" allowfullscreen></iframe>')
    for s in cfg.get("sections", []):
        out.append(f'<h2 id="{anchor(s.get("title", ""))}">{e(s.get("title", ""))}</h2>')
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
    out.extend(modals)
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

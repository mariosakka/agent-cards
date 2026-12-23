#!/usr/bin/env python3
"""Write or check the files a static site needs to be indexed: sitemap.xml, robots.txt, and per-page title,
description and canonical link. Usage: seo_files.py <site-dir> --base-url https://user.github.io/repo/ [--check] [--live [--token T] [--wait SECONDS]]

--live also fetches the deployed site (run it after the Pages deploy): the home page, sitemap.xml and robots.txt must
answer 200 with the right content type, and with --token the google-site-verification tag must be on the live home
page. --wait retries for up to that many seconds, because a deploy takes a minute to appear."""
import argparse
import re
import sys
import time
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape


def pages(site: Path):
    return sorted(p for p in site.rglob("*.html") if not any(part.startswith(("_", ".")) for part in p.relative_to(site).parts))


def url_of(site: Path, page: Path, base: str) -> str:
    rel = page.relative_to(site).as_posix()
    return base if rel == "index.html" else base + (rel[: -len("index.html")] if rel.endswith("/index.html") else rel)


def sitemap(site: Path, base: str) -> str:
    urls = "".join(f"  <url><loc>{escape(url_of(site, p, base))}</loc></url>\n" for p in pages(site))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'


def robots(base: str) -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n"


def problems(site: Path, base: str):
    out = []
    for name, want in (("sitemap.xml", sitemap(site, base)), ("robots.txt", robots(base))):
        f = site / name
        if not f.exists():
            out.append(f"{name} missing (run without --check to write it)")
        elif f.read_text(encoding="utf-8") != want:
            out.append(f"{name} is out of date (pages or base URL changed)")
    for p in pages(site):
        text = p.read_text(encoding="utf-8")
        rel = p.relative_to(site).as_posix()
        if not re.search(r"<title>[^<]{3,}</title>", text):
            out.append(f"{rel}: <title> missing or empty")
        if not re.search(r'<meta\s+name="description"\s+content="[^"]{20,}"', text):
            out.append(f"{rel}: meta description missing or shorter than 20 characters")
        m = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', text)
        if not m:
            out.append(f"{rel}: <link rel=\"canonical\"> missing")
        elif m.group(1) != url_of(site, p, base):
            out.append(f"{rel}: canonical is {m.group(1)}, expected {url_of(site, p, base)}")
    return out


def fetch(url: str):
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "seo-files-check"})
    with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310 - https only, validated by main()
        return r.status, r.headers.get("Content-Type", ""), r.read().decode("utf-8", "replace")


def live_problems(base: str, token: str | None):
    out = []
    for path, kind in (("", "text/html"), ("sitemap.xml", "xml"), ("robots.txt", "text/plain")):
        try:
            status, ctype, body = fetch(base + path)
        except Exception as e:  # network or HTTP error: report, do not crash
            out.append(f"live {base + path}: {e}")
            continue
        if kind not in ctype:
            out.append(f"live {base + path}: content type {ctype!r}, expected {kind}")
        if path == "" and token and f'content="{token}"' not in body:
            out.append("live home page does not contain the google-site-verification token yet (deploy not finished, or wrong token)")
        if path == "sitemap.xml" and "<loc>" not in body:
            out.append("live sitemap.xml has no <loc> entries")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("--base-url", required=True, help="public URL of the site root, ending in a slash")
    ap.add_argument("--check", action="store_true", help="only verify, write nothing")
    ap.add_argument("--live", action="store_true", help="also check the deployed site over HTTPS")
    ap.add_argument("--token", help="google-site-verification content value expected on the live home page")
    ap.add_argument("--wait", type=int, default=0, help="with --live, retry for up to this many seconds")
    a = ap.parse_args()
    site, base = Path(a.site), a.base_url
    if not base.startswith("https://") or not base.endswith("/"):
        sys.exit("--base-url must start with https:// and end with /")
    if not a.check:
        (site / "sitemap.xml").write_text(sitemap(site, base), encoding="utf-8")
        (site / "robots.txt").write_text(robots(base), encoding="utf-8")
    found = problems(site, base)
    if a.live and not found:
        deadline = time.time() + a.wait
        while True:
            found = live_problems(base, a.token)
            if not found or time.time() >= deadline:
                break
            time.sleep(10)
    for line in found:
        print("FAIL", line)
    if not found:
        print("PASS search indexing files")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

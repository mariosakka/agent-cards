---
name: search-indexing
description: Use when a public project has a website (GitHub Pages or any static site) that should be found on Google and other search engines: sitemap.xml, robots.txt, canonical and meta tags, Search Console verification and requesting indexing, and what not to bother with (the Indexing API).
---

# Search indexing for a project site

Search engines find a public site by following links, so a site linked from the README, the package registry (`homepage`) and the repo's Website field is usually found within days. This skill makes that faster and checkable. Apply `repo-foundations` first (CI, docs rules); the site itself comes from `project-site` or your own page.

## Steps

1. **Page basics**, per HTML page: a unique `<title>`, a `<meta name="description">` of one or two sentences, `<link rel="canonical" href="<public URL of this page>">`, and `og:title`, `og:description`, `og:image` for link previews. Keep the real text (headline, install line, captions) in the static HTML: content that only JavaScript draws is indexed late or not at all.
2. **Files**: copy `scripts/seo_files.py` into the repo and run `python scripts/seo_files.py site --base-url https://<user>.github.io/<repo>/` to write `sitemap.xml` and `robots.txt` (allow all, points at the sitemap). Run it with `--check` in the test or verify gate, after the site is assembled, so a new page or a changed URL fails CI instead of silently going stale. Commit the files if the site folder is committed; otherwise generate them in the Pages workflow before the upload step.
3. **Search Console** (the owner does this; it needs their Google login): add a URL-prefix property for the exact site URL, verify with the HTML meta tag (`<meta name="google-site-verification" ...>` in `<head>`; DNS verification is not possible on `github.io`), then submit `sitemap.xml` and use URL inspection, "Request indexing" for the home page. Ask the owner for the tag and add it to the page; never invent one.
4. **Links in**: set `homepage` in every package manifest, the repo's Website field (`gh repo edit --homepage <url>`), and link the site from the README top. These are the signals that bring crawlers.
5. **Optional**: import the property into Bing Webmaster Tools (one click from Search Console) for Bing and DuckDuckGo.

## Do not

- Do not use Google's Indexing API: it accepts only job-posting and livestream pages.
- Do not buy or generate backlinks, keyword-stuff, or hide text.
- Do not block the site in `robots.txt` while testing and forget it; `--check` keeps the file correct.
- Do not promise rankings. A common word as a name ("Sprouts") will not rank for the word; searches that include the package name or the scope do. Say so to the owner.

## Verify

`python scripts/seo_files.py site --base-url <url> --check` passes; the deployed `<url>sitemap.xml` and `<url>robots.txt` open; in Search Console the sitemap reads "Success" and URL inspection says the page can be indexed. Indexing takes days: check back instead of re-requesting.

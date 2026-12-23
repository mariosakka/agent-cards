---
name: project-site
description: Use when a public software project (library, CLI, framework wrapper, in any language that publishes to npm, PyPI or crates.io) needs a project site on GitHub Pages: a landing page with install line, live demos, a gallery and a package list, generated from the manifest and one config file so it cannot drift, and deployed by a pinned workflow.
---

# Project site (GitHub Pages)

A project people can try in the browser gets found, shared and trusted faster than one with only a README. This skill generates a one-page site from data, for any project with a `package.json`, `pyproject.toml` or `Cargo.toml` (or none: write `title`, `tagline`, `install` and `repository`, plus optional `license`, in `docs/site.json` yourself; `--init` needs a manifest). The generated page has inline CSS, no JavaScript and no external requests; text is escaped, links must be `https://` or relative, and `--check` rejects missing files, paths that leave the repo and placeholder alt text. For search, versioned docs or an API reference use a docs framework and keep this page as the landing page.

Apply `repo-foundations` first (CI, hooks, docs rules). This skill adds only the site.

## Steps

1. `python <skill-dir>/scripts/make_pages_site.py <repo> --init` writes `docs/site.json` inferred from the manifest (title, tagline, install line, a hero and gallery from `docs/images`). Replace every `TODO` (real alt text, three to five concrete features). Add `demos` (self-contained HTML pages your build produces, shown in iframes; every demo also gets an Open full page link, so each must be a complete page that works on its own), `sections` (a short code sample with one sentence each) and `links`.
2. Copy `scripts/make_pages_site.py` into the repo (the workflow runs it from there) and `assets/pages.yml` to `.github/workflows/pages.yml`. Add build steps before the `make_pages_site.py` line for anything `site.json` names that is generated (build, example output). Every action in the template is pinned to a commit; keep it that way.
3. Add a test that runs `make_pages_site.py . --check` after generating the demos, so a renamed image or demo breaks the verify gate and not the live site. Git-ignore `site/`.
4. Switch Settings > Pages > Source to GitHub Actions: `gh api -X POST repos/<owner>/<repo>/pages -f build_type=workflow` (an owner action, not a code change). Run the workflow once, then put the site URL in the repo homepage and at the top of the README.
5. Make the site findable: apply the `search-indexing` skill (sitemap.xml, robots.txt, canonical and description per page, Search Console).
6. Look at the built page in a browser before you publish: lazy iframes and images load on scroll, so check them by scrolling, not from a full-page screenshot.

## `docs/site.json`

All keys are optional except what `--init` infers: `title`, `tagline`, `install`, `accent` (`#rrggbb`), `hero {src, alt}`, `features [str]`, `demos [{title, src, height}]`, `gallery [{src, alt, caption}]`, `sections [{title, text, code, lang, image {src, alt}}]`, `groups [{title, nav, text, items [{name, text, long, when, bullets, code, lang}]}]` (a card grid; an item with any extra field opens a detail modal built on the HTML `popover` attribute, so still no JavaScript), `stats [{value, label}]`, `marquee {label, items}`, `highlights [{title, text}]` with `highlights_title` (animated cards), `nav` on a group or section (adds it to the sticky top bar), `pixel` (flat pixel-art look with stepped motion and a typed title), `font {family, regular, bold, body}` (font files kept in the repo and copied into the site; the family styles headings, buttons and labels, `body` is a stack for running text; keep the font's licence file next to it), `deck [{title, text}]` (up to three cards that deal in and fan out in the header), `theme {bg, fg, muted, card, line, accent, accent2, accent3, on}` (`#rrggbb`; set `hero.float` for a borderless floating logo), `links [{label, href}]`. Paths are relative to the repo root and are copied into the site under the same path.

Manifests are read in this order and each public one becomes a package: `package.json` (and `packages/*/package.json` workspaces; private ones are skipped), `pyproject.toml` `[project]`, `Cargo.toml` `[package]`. The install line and registry link follow the ecosystem (`npm install`, `pip install`, `cargo add`).

## Keep the site current

When a feature ships, add it to `features`, a `sections` entry or the `gallery` in the same pull request, and make the demos show it. The site is part of the feature.

Several repos from one owner should share an accent and layout convention so the sites read as a family.

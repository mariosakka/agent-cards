---
name: search-indexing
description: Use when a public project has a website (GitHub Pages or any static site) that should be found on Google and other search engines: sitemap.xml, robots.txt, canonical and meta tags, Search Console verification, sitemap submission and requesting indexing (by hand or with browser automation), live post-deploy checks, troubleshooting, and what not to bother with (the Indexing API).
---

# Search indexing for a project site

Search engines find a public site by following links, so a site linked from the README, the package registry (`homepage`) and the repo's Website field is usually found within days. This skill makes that faster, checkable in CI, and (where it needs a person) a short exact procedure. Apply `repo-foundations` first (CI, docs rules); the site itself comes from `project-site` or your own page.

## Steps

1. **Page basics**, per HTML page: a unique `<title>`, a `<meta name="description">` of one or two sentences, `<link rel="canonical" href="<public URL of this page>">`, and `og:title`, `og:description`, `og:image` for link previews. Keep the real text (headline, install line, captions) in the static HTML: content that only JavaScript draws is indexed late or not at all.
2. **Files**: copy `scripts/seo_files.py` into the repo (a TypeScript-only repo may keep static `sitemap.xml` and `robots.txt` plus one test that they match the package `homepage`). Run `python scripts/seo_files.py site --base-url https://<user>.github.io/<repo>/` to write `sitemap.xml` and `robots.txt` (allow all, points at the sitemap). Run it with `--check` in the test or verify gate after the site is assembled, so a new page or a changed URL fails CI instead of going stale. Commit the files if `site/` is committed; otherwise generate them in the Pages workflow before the upload step.
3. **Links in**: set `homepage` in every package manifest, the repo's Website field (`gh repo edit --homepage <url>`), and link the site from the README top. These are the signals that bring crawlers.
4. **Search Console** (needs the owner's Google login; see the next section for the exact clicks and for automating them).
5. **Live check after every deploy** (automation): add a step after the deploy job, or run by hand, `python scripts/seo_files.py site --base-url <url> --check --live --token <verification content> --wait 180`. It fetches the deployed home page, `sitemap.xml` and `robots.txt`, requires 200 and the right content type, and requires the verification token on the live page, retrying for `--wait` seconds because a deploy takes about a minute to appear.
6. **Optional**: import the property into Bing Webmaster Tools (one click from Search Console) for Bing and DuckDuckGo. Bing also supports IndexNow (host a key file at the site root and call `https://api.indexnow.org/indexnow?url=<page>&key=<key>` on deploy); Google does not use it.

## Search Console, exactly

1. Open https://search.google.com/search-console and click **Add a website** (older UIs say "Add property").
2. Choose **URL prefix** (not Domain: Domain needs DNS, which `github.io` does not give you) and enter the exact site URL with the trailing slash, for example `https://<user>.github.io/<repo>/`.
3. Choose **HTML tag** (under "Other verification methods" if it is not shown). Copy the `<meta name="google-site-verification" content="...">` line.
4. Put it in the `<head>` of the home page (next to the canonical link), merge, wait for the deploy, and confirm with the live check above. **The token belongs to the Google account that asked for it**: a different account needs its own token, and verifying under the wrong account makes that account an owner.
5. Click **Verify**. If it fails right after the deploy, wait a minute and retry.
6. **Sitemaps** in the left menu: the box is already prefixed with the property URL, so type `sitemap.xml` and submit.
7. **URL inspection** (search bar at the top): paste the home URL, then **Request indexing**. One request is enough; repeated requests do not speed it up.

## Doing it with browser automation (Claude in Chrome)

Possible only when the browser is signed in to the owner's account; never assume it is.

1. Open `https://search.google.com/search-console/sitemaps?resource_id=<url-encoded property URL>` in a new tab and take a screenshot.
2. If the page says "you don't have access to this property", or shows a different account than the owner's, **stop**: tell the owner to switch accounts in that window or do the steps by hand. Do not click "Verify your ownership" and do not add properties under another account.
3. If the property loads: type `sitemap.xml` in the sitemap box and submit; then paste the home URL into URL inspection and click Request indexing. Screenshot each result and report the status text.
4. Never enter passwords or verification codes; leave sign-in to the owner. Close tabs you opened. A new session gets a new tab group: call the tab-context tool again instead of reusing old tab ids. The `/u/<n>/` part of the Search Console URL is the signed-in account slot; a property that loads under one slot and shows "no access" under another means a different account, not a broken site.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| Sitemap status "Couldn't fetch" right after submitting | Common and usually transient (minutes to a day). First confirm `curl -I <url>sitemap.xml` is 200 with `application/xml`; if so wait, and if it persists after a day delete the entry and resubmit |
| "Couldn't fetch" for more than a day | Remove the entry and submit again. Remove is in the three-dot menu on the sitemap's own detail page (the menu on the list only has disabled items). The list keeps showing the old status for a while after a resubmit; the detail page's "Last read" is the thing to watch |
| Sitemap keeps failing but the site is tiny | A one-page site does not need the sitemap: URL inspection and "Request indexing" on the home URL got it indexed. Keep the sitemap, but do not block on it |
| Verification fails | Token not on the live page yet (run the live check), wrong account's token, or the tag is not inside `<head>` |
| "Discovered, currently not indexed" | Normal for a new site; add links in (README, `homepage`, posts) and wait |
| Indexed under another URL | The canonical link is wrong or missing; `--check` catches it |
| Site vanished from results | `robots.txt` or a `noindex` meta was published; `--check` keeps `robots.txt` correct, grep for `noindex` |

## Do not

- Do not use Google's Indexing API: it accepts only job-posting and livestream pages.
- Do not buy or generate backlinks, keyword-stuff, or hide text.
- Do not block the site in `robots.txt` while testing and forget it.
- Do not promise rankings. A common word as a name ("Sprouts") will not rank for the word; searches that include the package name or the scope do. Say so to the owner.

## Verify

`seo_files.py ... --check` passes in CI; `--live` passes after the deploy; in Search Console the sitemap reads "Success" and URL inspection says the page can be indexed. Indexing takes days: check back with `site:<host>/<path>` on Google instead of re-requesting.

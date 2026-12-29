---
name: report-to-pdf
description: Render a Markdown report (headings, paragraphs, bullet/numbered lists, fenced code blocks with real Pygments syntax highlighting, pipe tables, bold/italic/inline-code, optional YAML-ish frontmatter) into a polished, deterministically-styled PDF — title page with brand accent bar and optional logo, running header/footer, an auto-generated back-filled and indented Table of Contents with real clickable jump-to-page links, a three-tier heading hierarchy (major/subheading/tertiary), zebra-striped bordered tables, and an optional dark theme. Use when the user wants to turn a markdown review/report/writeup into a client-ready PDF, asks to "export this markdown as a PDF", "make this report look professional", "convert my .md to PDF", "make it dark mode/dark theme", or wants the *same* fixed layout every time (no LLM-improvised formatting) for repeatable, brand-consistent document output.
allowed-tools: Bash(python3:*) Read
---

# report-to-pdf — Markdown report to polished PDF

Deterministic, script-driven Markdown-to-PDF renderer. It parses a
constrained "report" Markdown subset with a small hand-rolled block
parser (no external Markdown library) and lays it out through fpdf2
with a fixed set of visual conventions — title page, header/footer, TOC,
accent-bar section headings, shaded code blocks, bordered/zebra-striped
tables. The layout logic never changes between runs on the same input:
same report in, same-looking PDF out, every time — no LLM in the
render loop.

## When to use

- "Turn this markdown review into a PDF I can send."
- "Export my report as a polished PDF."
- "I want this every time to look the same, not re-formatted by an
  LLM each run."
- Any `.md` report/writeup that has headings, lists, code blocks, or
  tables and needs a brand-quality PDF version.

## How to run

```bash
python3 <skill-dir>/scripts/build_report_pdf.py <input.md> [options]
```

(`<skill-dir>` is this skill's base directory, the folder containing this SKILL.md.)

Options:
- `-o / --output <path>` — output PDF path (default: `<input>.pdf`
  next to the source file).
- `--logo <path>` — optional logo image (PNG/WebP/JPEG, anything
  Pillow can open) on the title page. Repeat the flag for several
  logos, drawn side by side in one row (also settable via frontmatter
  `logo: a.png, b.png`, paths relative to the `.md` file).
- `--author-bold` — print the author line on the cover in bold.
- `--font times` — set the text in Times New Roman (Liberation Serif on Linux) instead of DejaVu Sans; code blocks stay monospaced.
- `--no-toc` — omit the Table of Contents page (the PDF outline in the viewer's sidebar still lists the headings).
- `--title`, `--subtitle`, `--version`, `--vendor`, `--author` —
  override the corresponding frontmatter values (see below); CLI flags
  win.
- `--cover center|left` — cover page layout. The whole title block
  (logo, title, subtitle, author, version) is centered vertically in
  both modes; `center` (default) also centers it horizontally, `left`
  left-justifies it. Also settable via frontmatter `cover:`.
- `--no-header` — omit the running header and the space it reserves, so
  every page's content starts at the same top margin (also settable via
  frontmatter `header: false`).
- `--accent "R,G,B"` — override the accent color used for the title
  page's top bar and section-heading accent bars (default
  `220,50,50`, red).
- `--dark` — render with the dark color theme instead of the default
  light one (also settable via frontmatter `theme: dark`; `--dark`
  wins if both are present). See "Dark theme" below.

The script auto-installs `fpdf2`, `Pillow`, and `Pygments` via
`pip install --user` if any import fails, mirroring the reference
script's Pillow auto-install. All three were verified importable and
the script was run end-to-end during development (see Testing below).

## Markdown conventions it expects

Optional frontmatter block at the very top of the file:

```markdown
---
title: My Report Title
subtitle: A one-line subtitle
version: 1.0
vendor: Example Corp
accent: 220,50,50
---
```

All keys are optional and fall back sensibly:
- `title` — falls back to the first `# H1` heading found in the body,
  then to the input filename.
- `subtitle` — falls back to empty (omitted from the title page).
- `version` — falls back to today's date (`YYYY-MM-DD`); set
  `version: none` to hide the version line.
- `vendor` — falls back to empty (copyright line omitted from the
  title page footer if not set).
- `author` — author name(s), shown on the cover under the subtitle
  (e.g. `author: Jane Doe, John Smith`). Omitted if not set.
- `author_bold` — `true` prints the author line in bold; see `--author-bold`.
- `font` — `times` for Times New Roman; see `--font`.
- `toc` — `false` omits the Table of Contents page; see `--no-toc`.
- `cover` — `center` (default) or `left`; see `--cover` above.
- `header` — `false` omits the running header; see `--no-header`.
- `justify` — `true` justifies body text, headings and table cells; the
  default is left-aligned (justified text stretches word gaps on short
  wrapped lines, e.g. a two-line heading).
- `accent` — falls back to the default red `220,50,50`.

Body Markdown, and how each element renders:

| Markdown                          | Renders as                                                |
|------------------------------------|------------------------------------------------------------|
| `# Title`                          | The *very first* `#` in the file is the title-page title only (consumed, not repeated in the body). Any **later** `#` is a real major heading (see below). |
| `# Major Section` (after the first `#`) | **Major heading.** Always starts its own fresh page (unless the cursor is already at the top of a blank page), big colored left bar, bold 16pt, black text — and gets a Table of Contents entry. Use for genuine top-level divisions only; each one costs a page. |
| `## Subsection`                    | **Subheading.** Bold 13pt, accent-colored text with a short accent-colored underline (visually distinct from both tiers above and below) — does **not** force a page break, just continues the flow. Still gets a TOC entry. Has its own "don't strand a heading at the very bottom of a page" check. |
| `### Sub-subsection` (and `####`+) | **Tertiary heading.** Bold 12pt, neutral gray, full-width thin rule, no page break, **no TOC entry** (keeps the TOC scannable). |
| Paragraph text                     | Justified-left body paragraph, 10pt. |
| `- item` / `* item`                | Bullet list (•). |
| `1. item`                          | Numbered list. |
| ```` ```lang ... ``` ````          | Shaded, bordered monospace code block; the language tag (if present) is printed as a small italic label above the block, and drives real Pygments syntax highlighting — see below. |
| `\| a \| b \|` with a `---` separator row | Bordered table, bold header row, zebra-striped body rows, word-wrapped cells, column widths that follow the content. A row with only its first cell filled is drawn as a dark section bar; a row with an empty first cell continues the group above, whose first cell is merged over it. Sections and merged groups never split across pages, and a table that continues on the next page repeats its header row. |
| `---` / `***` / `___` on its own line | Vertical spacer (not a page break). |
| `<br>` on its own line | One explicit blank body line (5.5mm). Stack several for more space. The renderer adds no gaps of its own at the top of a page, so use this when you want extra space. |
| `<!-- pagebreak -->` on its own line | Start a new page (no-op if already at the top of one). |
| `![alt](path)` on its own line | Centered, bordered image, scaled to fit; relative paths resolve against the `.md` file's folder. PNG/JPEG/WebP and **SVG** (see "Figures, boxes and math"). A bare raster image under 900 px wide is capped at ~130x105mm; a figure (image followed by a caption), any SVG and any image 900 px or wider may use the full text width (max height 120mm). A figure that does not fit in the space left on the page is shrunk to it (down to 70 % of its height) instead of jumping to the next page and leaving a gap. |
| `*Figure: ...*` (a whole italic line right after an image) | The image's caption: small, centered, italic, kept on the same page as the image. Alt text is never printed. |
| `> text` lines | **Definition box**: one bordered, lightly shaded box per blockquote (bold term and inline math work inside; a `>` line with nothing after it starts a new paragraph in the same box). |
| `$...$` | Inline math, converted to Unicode text (greek letters, ≤ ≥ × ·, sub/superscripts, `\frac{a}{b}` -> (a)/b, `\sqrt`, `\text{}`, accents). A price like `$5` is not math. |
| `$$...$$` (one line, or on its own lines) | Display math, a centered image from the first working math backend (see "Figures, boxes and math"). |
| 4-space indented block after a blank line | Code block without a language tag (notebook exports print cell output this way). Not applied right after a list. |
| `**bold**` | Real bold text, via fpdf2's built-in `markdown=True` renderer. |
| `[text](url)` | A real, clickable PDF link annotation — just the display text is shown, not the raw URL — styled in a distinct link color. |
| `*italic*` / `_italic_` | Rendered italic (folded into fpdf2's native `__italic__` form internally). |
| `` `code` `` | Inline code backticks are stripped — no monospace-inline support, renders as plain text. |

Headings, paragraphs, bullets, numbered items, and table cells all
render through fpdf2's `markdown=True` path, so **bold** and
`[text](url)` links work everywhere text appears, including inside
headings and table cells. Fenced code blocks are the one exception —
their content is rendered completely literally (no markdown parsing),
so a code sample containing literal `**`, `__`, or `[]()` won't be
misinterpreted.

## Figures, boxes and math

Written so a notebook's markdown companion (nbconvert output) renders directly: `report-to-pdf notebook.md` replaces a separate Chrome-based PDF step.

**SVG images.** `![alt](figure.svg)` works. fpdf2's own SVG drawing skips `<marker>` arrowheads, filters and masks, draws text in a core font (no Greek) and mis-colours text with no `fill`, so every SVG is rasterised at 2.5x and embedded as PNG, using, in order: a headless Chrome/Edge (found automatically; set `REPORT_PDF_BROWSER` to a browser path to override), then `cairosvg` if importable. With neither, the SVG is drawn natively by fpdf2 and a warning says it may be incomplete. Rasterising is cached per run.

**Display math backends** (`--math auto|latex|mathtext|vector|unicode`, or frontmatter `math:`; default `auto`). The script prints which backend was used.

1. `latex`: real LaTeX when `pdflatex`, `xelatex` or `tectonic` is on PATH (plus `pdftocairo`, PyMuPDF or `dvisvgm` to make the image), or `latex` + `dvipng`. Each formula is compiled with `standalone`, `amsmath`, `amssymb` and `xcolor` at 12 pt, then cropped to a transparent 300 dpi PNG in the text colour. Install: MiKTeX (Windows), TeX Live (`apt install texlive-latex-base texlive-latex-extra poppler-utils`, macOS `brew install --cask mactex-no-gui`), or `tectonic` (single binary, downloads packages on demand; `conda install -c conda-forge tectonic` or `scoop install tectonic`; tested end to end on Windows with PyMuPDF as the image converter).
2. `mathtext`: matplotlib's LaTeX subset (fractions, sums, greek, `\text{}` is mapped to `\mathrm`). No TeX needed, only matplotlib. Environments such as `aligned` are not supported and fall through.
3. `vector`: embeds each display formula as a selectable vector PDF (compiled via TeX if installed, or matplotlib STIX mathtext with `pdf.fonttype = 42` embedded TrueType glyphs) using PyMuPDF, and renders inline `$...$` using STIX math fonts with real subscripts and superscripts instead of ASCII underscores. Falls back to `mathtext` -> `unicode` when PyMuPDF is unavailable.
4. `unicode`: the same text conversion as inline math, centered.

A backend that is missing or fails (for example a formula TeX rejects) silently falls through to the next one; `--math latex` still degrades the same way.

Test: `python tests/run_checks.py` (math conversion, parser, SVG routing, backend fallback with mocked PATH, end-to-end build of `tests/fixture.md`). Render a companion: `python scripts/build_report_pdf.py notebook.md -o notebook.pdf`.

## Syntax highlighting

Fenced code blocks are tokenized with real Pygments lexers (not a
hand-rolled regex highlighter — code is exactly the kind of thing a
small ad hoc parser gets subtly wrong: string escapes, nested
comments, template literals). The language tag on the fence
(```` ```typescript ````, ```` ```sql ````, ```` ```python ````, ...)
selects the lexer; a handful of common aliases are normalized (`ts`/
`tsx` → `typescript`, `js`/`jsx` → `javascript`, `sh`/`shell`/`zsh` →
`bash`, `yml` → `yaml`, `prisma` → `graphql` — the closest built-in
lexer, and a good match in practice since Prisma's `@attribute(...)`
syntax and GraphQL's `@directive(...)` syntax tokenize almost
identically).

Highlighting is a bonus, never a hard requirement to render a code
block — a missing language tag, a language Pygments doesn't
recognize (even after the alias table), or Pygments itself not being
importable all fall back to the exact pre-highlighting behavior: the
whole block in one flat color, no crash, no missing content.

Color palette (chosen for readability against the code block's light
gray background, not tied to any particular Pygments theme):

| Token category | Color |
|---|---|
| Keywords (`interface`, `async`, `const`, `NOT NULL`, type keywords like `string`/`number`) | Magenta |
| Strings | Green |
| Numbers | Brown/orange |
| Comments | Gray |
| Function/class names, decorators/attributes (`@map`, `@relation`) | Blue / brown |
| Builtins (`Promise`, etc.) | Teal |
| Everything else (identifiers, punctuation, operators) | The base code color |

A token type with no exact entry in the palette resolves by walking
up Pygments' token-type hierarchy (e.g. `Keyword.Declaration` has no
entry of its own, but its parent `Keyword` does) until a match is
found — the bare `Token` root always matches, so this never fails to
resolve to *some* color.

The monospace shrink-to-fit logic (a code line too wide for the page
shrinks the whole block's font uniformly rather than overflowing) is
unaffected by highlighting — it measures plain character widths,
which don't change based on what color a token ends up drawn in.

## Dark theme

Pass `--dark`, or set `theme: dark` in frontmatter, to render the
whole document in a dark theme instead of the default light one.
Every color in the document flips to a dark-appropriate counterpart —
not just the code blocks:

- The page background itself is filled dark (fpdf2 has no native
  "page background color" setting, so this is done by filling the
  full page in the `header()` hook, before anything else draws on
  top of it — including on the title page).
- Body text, headings (all three tiers), muted/footer text, rule
  lines, table zebra-striping, and the running header/footer all use
  a separate dark-mode color set, not just an inverted light one.
- Syntax highlighting uses its own dark-mode palette (brighter
  pinks/greens/blues chosen for contrast against the dark code
  background), not the light-mode colors dimmed down.
- Link color (both `[text](url)` markdown links and the TOC's
  jump-to-page links) switches to a lighter blue that stays readable
  on a dark background.

The `--accent` color (the top bar, major-heading left bar, and
subheading text/underline) is used as-is in both themes — pick one
that works against both a white and a near-black background if you
plan to generate the same report in both themes, or override
`--accent` per theme if not.

## Table of Contents

The back-filled TOC (see "How this renders" above) reflects the same
three-tier heading hierarchy as the body: major (`#`) headings are
flush-left and bold; subheadings (`##`) are indented under them, in a
slightly smaller, muted font — so the TOC visually nests subsections
under their section instead of listing every heading tier as flush-
left equals. Tertiary (`###`+) headings never appear in the TOC at
all (see the Markdown-conventions table above).

Every TOC entry — the title, the dot leader, and the page number — is
a real clickable link (via fpdf2's `add_link()`/`page=` binding, not
just styled text) that jumps straight to the page that heading lives
on when clicked in a PDF viewer.

## Limitations (v1)

- **Images are block-level only.** `![alt](path)` must be on its own
  line (no inline images; alt text is never rendered, a caption is the italic
  line right after the image). A missing
  file prints a warning and is skipped.
- **Inline math is text, not an image.** In the default modes (`auto`, `latex`, `mathtext`, `unicode`), `$...$` becomes Unicode text so subscripts without Unicode glyphs (for example `t_{dp}`) show as `t_dp`. Use `--math vector` (or `math: vector`) to render inline math with STIX fonts and true subscripts/superscripts alongside selectable vector display equations.
- **Boxes do not split across pages**; a box taller than a page is not supported.
- **No nested lists.** List items are flat; an indented continuation
  line under a bullet/numbered item is appended to that item's text
  (word-wrap), not rendered as a nested sub-list.
- **TOC is `##`-level only.** `###`+ headings don't get TOC entries
  by design (see table above) — deep documents get a scannable TOC
  instead of a huge one.
- **The TOC always sits on its own page (page 2), right after the
  title page.** It is back-filled once real page numbers are known.
  Entries beyond what fits on that one page are clipped, not
  overflowed onto a second page: a report with a very large number of
  `#`/`##` headings (roughly 30+) may not show every entry. This is a
  deliberate tradeoff — letting the TOC auto-page-break mid back-fill
  previously corrupted whatever page came right after it, which is a
  far worse failure mode than a few missing TOC rows.
- **Table columns are equal-width.** No per-column width hints from
  Markdown; wide/narrow content columns will get the same width. A
  single unbreakable long value (e.g. a long identifier with no
  spaces) in a narrow column will still be forced to break mid-word
  rather than overflow the cell.
- **Code blocks don't reflow, but do shrink to fit.** A code line
  wider than the page is never wrapped (would break monospace
  alignment) — instead the whole block's font size shrinks uniformly
  (down to a 5.5pt floor) so it stays inside its box.

## Testing

`tests/` covers frontmatter parsing, math handling, themes, the TOC and links, tables, figures and the CLI flags. Fixed rendering bugs have regression tests; do not reintroduce them:

1. Wrapping headings must use `multi_cell()` and size the accent bar to the wrapped height, not overflow the page.
2. Title-page subtitle, version and copyright lines must use `multi_cell()`; centered `cell()` text wider than the page runs off both edges.
3. The TOC back-fill on page 1 must disable `auto_page_break`, otherwise a long TOC corrupts the page after it.
4. A `#` heading forces a page break unless the cursor is already at the top margin; do not decide by counting calls.
5. Only `#` forces a page break. `##` is a subheading tier that never forces one, so two consecutive headings cannot strand the first on a blank page.

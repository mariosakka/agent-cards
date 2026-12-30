# AgentCards

<p align="center"><img src="plugins/repo-engineering/assets/logo.png" alt="AgentCards logo" width="120"></p>

**Website: <https://mariosakka.github.io/agent-cards/>**

[![validate](https://github.com/mariosakka/agent-cards/actions/workflows/validate.yml/badge.svg?branch=master)](https://github.com/mariosakka/agent-cards/actions/workflows/validate.yml)
[![release](https://github.com/mariosakka/agent-cards/actions/workflows/release-please.yml/badge.svg?branch=master)](https://github.com/mariosakka/agent-cards/actions/workflows/release-please.yml)
[![pages](https://github.com/mariosakka/agent-cards/actions/workflows/pages.yml/badge.svg?branch=master)](https://github.com/mariosakka/agent-cards/actions/workflows/pages.yml)
[![repo-engineering](https://img.shields.io/github/v/release/mariosakka/agent-cards?filter=repo-engineering-v*&label=repo-engineering)](https://github.com/mariosakka/agent-cards/releases?q=repo-engineering)
[![study-and-docs](https://img.shields.io/github/v/release/mariosakka/agent-cards?filter=study-and-docs-v*&label=study-and-docs)](https://github.com/mariosakka/agent-cards/releases?q=study-and-docs)
[![license](https://img.shields.io/github/license/mariosakka/agent-cards)](https://github.com/mariosakka/agent-cards/blob/master/LICENSE)
[![last commit](https://img.shields.io/github/last-commit/mariosakka/agent-cards)](https://github.com/mariosakka/agent-cards/commits/master)

AI agent skill library, packaged as a plugin marketplace for Claude Code and kept compatible with GitHub Copilot CLI, Codex, Antigravity CLI, Muse Code, and Gemini CLI.

Skills are grouped into two plugins, `repo-engineering` and `study-and-docs`; install only the one you need. Each skill is a self-contained folder with a `SKILL.md` file that tells the agent what to do and how.

**Migrating from `general`:** the old `general` plugin no longer exists, so `general@agent-cards` stops updating. Remove it (`/plugin uninstall general@agent-cards`) and install the plugins below.

---

## Install

### Claude Code

```
/plugin marketplace add mariosakka/agent-cards
/plugin install repo-engineering@agent-cards
/plugin install study-and-docs@agent-cards
```

### GitHub Copilot CLI

```bash
copilot plugin marketplace add mariosakka/agent-cards
```

Copilot CLI reads `.claude-plugin/marketplace.json`. For installing `repo-engineering` or `study-and-docs` from it, run `copilot plugin --help` or see the [Copilot CLI plugin docs](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-marketplace).

### Codex

```bash
codex plugin marketplace add mariosakka/agent-cards
```

Then install `repo-engineering` and/or `study-and-docs` from the marketplace, see the [Codex plugin docs](https://developers.openai.com/codex/plugins/build).

### Antigravity (`agy`)

`agy plugin install` takes a local plugin directory (not a `mariosakka/agent-cards` marketplace slug) and converts `.claude-plugin/plugin.json` automatically during install. Clone the repository once and install whichever plugin you need:

```bash
git clone https://github.com/mariosakka/agent-cards.git
agy plugin install agent-cards/plugins/repo-engineering
agy plugin install agent-cards/plugins/study-and-docs
```

If you already installed the plugins in Claude Code, import them instead with `agy plugin import claude`. Run `agy plugin list` to verify.

### Muse Code (experimental, unverified)

Muse plugins are behind `MUSE_EXPERIMENTAL_PLUGINS=1`. The `.muse-plugin/marketplace.json` and `.muse-plugin/plugin.json` shapes here follow public Muse plugin repos, not official docs, so treat them as unverified. Install with `muse plugins install`, then `muse plugins approve <name>`; for the marketplace-add command, see the Muse Code docs.

### Gemini CLI (manual install)

**Gemini has no plugin marketplace, so it can't install this repo automatically.** Its extensions only auto-discover a root `skills/` directory, and this repo keeps skills under `plugins/`. Install each skill yourself with `gemini skills install`, using `--path` to point at the skill's folder:

```bash
REPO=https://github.com/mariosakka/agent-cards.git

# repo-engineering
gemini skills install $REPO --path plugins/repo-engineering/skills/pr-inspect-and-act --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/repo-foundations --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/npm-module-foundations --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/project-site --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/search-indexing --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/open-source-project-foundations --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/release-automation --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/dependency-update-triage --consent
gemini skills install $REPO --path plugins/repo-engineering/skills/cross-platform-app-foundations --consent

# study-and-docs
gemini skills install $REPO --path plugins/study-and-docs/skills/explanation-notebooks --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/explain-syntax --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/humanizer --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/report-to-pdf --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/course-lab-workflow --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/uni-project-workflow --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/exam-quiz-site --consent
gemini skills install $REPO --path plugins/study-and-docs/skills/explain-project --consent
```

Install only the skills you want. `--consent` skips the security confirmation prompt; drop it to review each one. Check the result with `gemini skills list`, and remove one with `gemini skills uninstall <name>`.

Notes:
- There is no auto-update. To pick up changes, uninstall a skill and install it again.
- This has not been tested with Gemini.
- Command syntax is from the [Gemini CLI skills docs](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md).
---

## Plugins and skills

### `repo-engineering`

Repository engineering: foundations, specializations and pull request work. Install with `/plugin install repo-engineering@agent-cards`. The specializations require `repo-foundations` first, so they live in the same plugin.

| Skill | Description |
|-------|-------------|
| [`pr-inspect-and-act`](plugins/repo-engineering/skills/pr-inspect-and-act/SKILL.md) | Standard `gh` commands for reading, inspecting and acting on pull requests (comments, CI, reviews) |
| [`repo-foundations`](plugins/repo-engineering/skills/repo-foundations/SKILL.md) | Establishes project-specific structure, typed docs/scripts layout and index checks, testing, CI and one-command verification, release, parallel-agent worktree safety, privacy, issue labels, and workspace standards |
| [`npm-module-foundations`](plugins/repo-engineering/skills/npm-module-foundations/SKILL.md) | Specialization of `repo-foundations` for open-source NPM packages: name conflicts, `exports` and types, tarball checks (publint, attw), release-please plus trusted publishing, supply chain, framework wrappers and CLI modules, contribution files, npm-specific issue labels, and `check_npm_package.py`, which runs the `repo-foundations` audit as a gate before checking `package.json` and README parity with GitHub |
| [`project-site`](plugins/repo-engineering/skills/project-site/SKILL.md) | Generates a one-page GitHub Pages site for a project in any ecosystem (npm, PyPI, crates.io) from its manifest and one config file, with live demos, a gallery, checks and a pinned deploy workflow |
| [`search-indexing`](plugins/repo-engineering/skills/search-indexing/SKILL.md) | Gets a project site found by Google: sitemap.xml and robots.txt generated and checked, canonical and description tags, Search Console verification and indexing request, and what to skip (the Indexing API) |
| [`open-source-project-foundations`](plugins/repo-engineering/skills/open-source-project-foundations/SKILL.md) | Specialization of `repo-foundations` for public projects in any ecosystem: name and license checks, README, examples and generated screenshots, contribution and security files, repository settings |
| [`release-automation`](plugins/repo-engineering/skills/release-automation/SKILL.md) | Specialization of `repo-foundations` for automated releases: release PRs, dispatched publish workflows, bot permissions, first-publish bootstrap, failed-run triage |
| [`dependency-update-triage`](plugins/repo-engineering/skills/dependency-update-triage/SKILL.md) | Specialization of `repo-foundations` for dependency-bot pull requests: majors, raised runtime minimums, lockfile rebases, stale branches, branch auto-delete |
| [`cross-platform-app-foundations`](plugins/repo-engineering/skills/cross-platform-app-foundations/SKILL.md) | Specialization of `repo-foundations` for apps on several platforms, in any technology: support matrix, shared core and platform shells, capability interfaces, parity matrix, per-platform CI and packaging, signing, updates and migrations; a symptom-cause-rule pitfall list, and checkers for tracked signing keys, script executable bits and debug-signed APKs |

### `study-and-docs`

Study, teaching and document skills. Install with `/plugin install study-and-docs@agent-cards`.

| Skill | Description |
|-------|-------------|
| [`explain-syntax`](plugins/study-and-docs/skills/explain-syntax/SKILL.md) | Explains framework/language syntax to learners by anchoring it to something they already know |
| [`explanation-notebooks`](plugins/study-and-docs/skills/explanation-notebooks/SKILL.md) | Teaches any subject from any source (docx, pptx, xlsx, csv, pdf, md): scripts extract metadata, text and images; simple and in-depth rules; define each concept at first use |
| [`humanizer`](plugins/study-and-docs/skills/humanizer/SKILL.md) | Removes AI-writing patterns from text to make it sound natural |
| [`report-to-pdf`](plugins/study-and-docs/skills/report-to-pdf/SKILL.md) | Renders a Markdown report into a consistently styled PDF (title page, TOC, syntax-highlighted code, tables, SVG figures with captions, definition boxes, LaTeX or Unicode maths) |
| [`course-lab-workflow`](plugins/study-and-docs/skills/course-lab-workflow/SKILL.md) | Creates, solves and documents course labs end to end: repository setup, shared code and executed notebooks, a submission document and a cumulative course overview (replaces `lab-creation`) |
| [`uni-project-workflow`](plugins/study-and-docs/skills/uni-project-workflow/SKILL.md) | Takes a university project (not a weekly lab) from brief to hand-in: data audit, baseline-first experiment, repository layout, verdict-first README, plain-language report and submission folder |
| [`exam-quiz-site`](plugins/study-and-docs/skills/exam-quiz-site/SKILL.md) | Builds a local quiz website (timed mode, prev/next, practice-wrong-only, reset) from an exam-dump PDF: parallel extraction agents, source and official-docs audits, doubtful-answer flags, plus a question-bank validator |
| [`explain-project`](plugins/study-and-docs/skills/explain-project/SKILL.md) | Explains a project someone built or has to present: reads the real files first, explains measures with worked examples on the project's own numbers, separates fixed rules from what the data decides, tests design choices instead of guessing their reason, checks labels and rounded claims, and writes report sections or examiner answers |

---

## Tool compatibility

| Tool | Marketplace file | Per-plugin manifest | Marketplace? |
|---|---|---|---|
| Claude Code | `.claude-plugin/marketplace.json` | `.claude-plugin/plugin.json` | yes |
| Copilot CLI | `.github/plugin/marketplace.json` or `.claude-plugin/marketplace.json` | `plugin.json` | yes |
| Codex | `.agents/plugins/marketplace.json` | `.codex-plugin/plugin.json` | yes |
| Antigravity (`agy`) | none (local clone + `agy plugin install <dir>`) | `.claude-plugin/plugin.json` (auto-converted on install) | no |
| Muse Code | `.muse-plugin/marketplace.json` (and `.agents/plugins/marketplace.json`) | `.muse-plugin/plugin.json` (`schemaVersion: 1`) | yes, experimental and unverified (`MUSE_EXPERIMENTAL_PLUGINS=1`) |
| Gemini CLI | none | none (manual `gemini skills install <url> --path <dir>` per skill) | no |

---

## Add a new skill

1. Create `plugins/<plugin>/skills/<name>/` in the plugin that fits (`repo-engineering` or `study-and-docs`; keep a skill in the same plugin as the skills it depends on)
2. Add a `SKILL.md` inside it with frontmatter `name` (equal to the folder name) and a non-empty `description`
3. Commit and push
4. Update: marketplace tools pick it up on marketplace update. For Gemini, add a `gemini skills install` line to the Gemini section above.

```
agent-cards/
└── plugins/
    ├── repo-engineering/
    │   └── skills/
    │       └── my-skill/
    │           └── SKILL.md   ← required; marks this folder as a skill
    └── study-and-docs/
        └── skills/
```

---

## Tests

Every skill has pytest tests next to it (`plugins/<plugin>/skills/<skill>/tests/`), plus repo-level checks in `tests/` (frontmatter, referenced files, script syntax, manifest consistency). The shell scripts run for real against a stub `gh`, so nothing touches the network or an account.

```
pip install -r requirements-dev.txt
bash scripts/run_tests.sh            # all tests; extra args go to pytest, e.g. -k manifests
```

The shell-script tests need `bash` and `jq` (they skip when missing); the PDF tests need `fpdf2`, `Pillow`, `Pygments` and `pymupdf`, and the course-lab-workflow submission tests need `python-docx` (they skip when missing; `requirements-dev.txt` installs them all, so CI runs them). The agent-instruction checker tests the 300-line ceiling and inline local Markdown links for `AGENTS.md`/`CLAUDE.md`.

### Test Strategy

For every feature or behavior change, assess each layer below and record either
the tests/evidence or a reasoned N/A. Add tests for new behavior, update tests
when behavior changes, and remove or rewrite tests when their feature is removed.

| Layer | Decision and evidence |
| --- | --- |
| Drift/contract | Covered by `tests/test_manifests.py` and `scripts/validate.sh`. |
| Unit | Covered by `tests/` and `plugins/repo-engineering/skills/repo-foundations/tests/`. |
| Integration | Covered by `plugins/repo-engineering/skills/repo-foundations/tests/test_check_release.py`, `test_worktree.py`, `test_release_prepare.py` (temporary git repositories) and subprocess-based tool tests. |
| UI/component/accessibility | N/A: this repository provides agent skills and has no interactive product UI. |
| End-to-end/smoke | Covered by `.github/workflows/validate.yml` plugin-install smoke test. |
| Performance/load | N/A: there is no long-running product runtime to profile. |
| Security/privacy/data integrity | Covered by `plugins/repo-engineering/skills/repo-foundations/tests/test_repo_check.py`. |
| Domain-specific | N/A: reassess when a new feature introduces additional domain risks. |

---

## CI

`.github/workflows/validate.yml` runs the Bash validator and its PowerShell mirror on every push, pull request, and weekly. Pull requests that change only the files of a release (version, changelog, plugin manifests) get no pull request run: the release workflow starts the validation for them, and other branches are validated on push. They check manifest JSON and version/name consistency, marketplace sources, skill frontmatter, duplicate skills, LF-only shell scripts, and agent instruction length/inline local links. Drift between formats fails the build.

Dependabot checks the repository's Python development dependencies and GitHub Actions weekly. Non-major updates are grouped by ecosystem; major updates remain separate for review. Dependency PRs run the full validation and test workflow. A read-only `pull_request` workflow extracts metadata without checking out PR code and passes it in a one-day artifact scoped to that run. A separate privileged `workflow_run` gate verifies the bot identity, that the branch is in this repository, `master` target, update type, passing checks, and unchanged head SHA before merging. Only patch/minor updates auto-merge; major, unknown, failed, cancelled, or stale updates remain open. The merge gate accepts Dependabot's event identity (`dependabot[bot]`) and REST author identity (`app/dependabot`).

The Gitleaks action receives the read-only workflow token needed for PR scans; comments remain disabled. Its scan is part of the `validate` check used by the Dependabot merge gate.

Run `python plugins/repo-engineering/skills/repo-foundations/scripts/check_agent_instructions.py .` to check every `AGENTS.md` and `CLAUDE.md` for the 300-line ceiling and broken inline local Markdown links. It uses only the Python standard library and is also called by both validators and the installed pre-push hook.

### repo-foundations helper scripts

Standard-library Python tools in `plugins/repo-engineering/skills/repo-foundations/scripts/`, each with tests in the skill's `tests/` folder:

| Script | Purpose |
| --- | --- |
| `foundations_audit.py <repo>` | Heuristic gap check: CI, hooks, secret scanning, SECURITY.md and CODEOWNERS, test strategy, loose docs/scripts, docs-check and known-issues wiring, slice-ownership guard. |
| `check_agent_instructions.py <repo>` | Line ceiling and inline-link check for `AGENTS.md` / `CLAUDE.md`. |
| `repo_check.py <repo>` | Read-only status, worktree, and staged-filename inventory. |
| `check_release.py <repo> <tag> <commit>` | Local tag/commit/clean-tree provenance check. |
| `docs_check.py <repo>` | Docs-and-indexes check: folder hygiene, category and master indexes, links, tools index, known-issue IDs. |
| `check_slice_ownership.py --base REF --owns PATH...` | Fails when a slice's diff leaves its owned paths; `--wave FILE` finds overlapping ownership. |
| `worktree.py new\|sync\|verify\|clean NAME` | Parallel-agent worktree lifecycle; `clean` refuses unsafe removal. |
| `verify.py --config verify.json` | One-command verification with skip reporting, a Markdown table, and `--pr` evidence. |
| `check_governance.py <repo>` | Fails on a missing or malformed `SECURITY.md`, `CODEOWNERS`, or `.github/labels.yml` (axis prefixes, colors, size limit, issue-template labels). |
| `trace_work.py pr NUMBER` / `log [RANGE]` | Fails a pull request without an assignee or a linked, assigned issue; lists issues with their assignees, pull requests and commits. `--data` takes the facts from another host. |
| `release_prepare.py [patch\|minor\|major] [--dry-run]` | Local release prep from conventional commits; `--check` verifies version parity. |

Run the same repository checks natively on Windows with `powershell -NoProfile -File scripts/validate.ps1`; CI continues to use the Bash version.

Install the local pre-push documentation and source/test checks with `bash scripts/install_hooks.sh`.
The hook also runs Gitleaks against committed Git history. Install Gitleaks
from its [official instructions](https://github.com/gitleaks/gitleaks#installing)
before pushing; missing Gitleaks blocks the push. The `secret-scan` workflow
runs the pinned scanner on pull requests, pushes, and weekly against full
history.
Implementation, workflow, and command changes need a relevant Markdown update;
source additions/edits require related test additions/updates, and source
removals require obsolete tests to be updated or removed. Test-only changes
also require a Markdown update. For documented exceptions, use
`Docs-Not-Required: <reason>` and/or `Tests-Not-Required: <reason>` in the PR
description, or set `DOC_SYNC_BYPASS_REASON` and/or `TEST_SYNC_BYPASS_REASON`
locally. CI runs both checks on pushes and pull requests; the hook is local
feedback, not a substitute for CI. Test deletions without a related source
change are blocked so feature coverage is not removed by itself.

`.github/workflows/release-please.yml` manages releases for the
`repo-engineering` and `study-and-docs` plugins (each versioned and tagged separately). Use Conventional Commits for plugin
changes (`feat(scope):` for new behavior, `fix(scope):` for corrections,
`perf(scope):` for meaningful performance changes); scopes should identify the
plugin or skill. Release Please opens a version/changelog PR, and merging that
PR creates the plugin's versioned GitHub Release. Current package versions in
`.release-please-manifest.json` are the baseline; after the history consolidation,
new Conventional Commits determine future version bumps. Repository
administrators must allow GitHub Actions to create pull requests for the
workflow's `GITHUB_TOKEN`. The Release Please workflow dispatches the current
`validate` workflow from `master` and checks out its generated PR branch because
`GITHUB_TOKEN`-created PR events may await approval. The merge job runs only after
full validation, verifies the bot author and exact current PR head SHA, then
squash-merges that commit. A stale result or another branch cannot merge a newer
PR head.

Both release PRs edit `.release-please-manifest.json`, so when one merges the
other conflicts. `always-update` in `release-please-config.json` makes Release
Please refresh the remaining PR from `master` on its next run.

## License

[MIT](LICENSE). The bundled `humanizer` skill keeps its own MIT license and copyright in `plugins/study-and-docs/skills/humanizer/LICENSE`.

---
name: npm-module-foundations
description: Use when creating, reviewing, or releasing an open-source NPM package or module (library, CLI, framework wrapper), including package name conflicts, package.json exports, publishing, trusted publishing, provenance, release automation, or pre-release tarball checks, and when preparing a repo to accept open-source contributions.
---

# NPM Module Foundations

**Step 0, before anything else: call the Skill tool with `repo-foundations` (`repo-engineering:repo-foundations` when installed as a plugin) and follow it**, even for a small npm change. Then run `python <skill-dir>/scripts/check_npm_package.py <package-dir>`: it runs `repo-foundations/scripts/foundations_gate.py` first and stops if it fails, so skipping step 0 cannot pass. This skill only adds npm-specific rules. Registry-neutral release flow: `release-automation`; contribution files and README: `open-source-project-foundations`; bot PRs: `dependency-update-triage`. Do not restate its CI, hooks, secrets, docs or roadmap rules. Detail and commands: [npm checklist and recipes](references/npm-details.md).

## package.json

- `name`: run `npm view <name>` (must 404); use a scope (`@you/x`) if taken. If the bare name belongs to someone else, never write `npx <bare-name>` in docs, skills or README: it runs their package. Use `npx @you/x` (a `bin` name can still be short once installed). Set `version`, `description`, `license` (SPDX id), `repository`, `homepage`, `bugs`, `keywords`, `author`.
- `exports` map is the public API; anything unlisted is private. Put `types` **first** in each condition block; list every subpath, including `./package.json` if tools need it.
- `files` allowlist, never rely on `.npmignore`. Ship only what runtime needs (+ README, LICENSE, CHANGELOG).
- `engines.node` = oldest version you actually test in CI. `type` is explicit (`module` or `commonjs`).
- **Enforce engines, do not only declare them.** The workspace/repo root gets `engines.node` for the oldest Node that runs its own tooling (TypeScript scripts run by type stripping need `>=22.18`) and a committed `.npmrc` with `engine-strict=true`, so `npm install` fails on an older Node. `.npmrc` is not published, so consumers are unaffected. Published packages declare `engines` only when they run in Node (CLI, server libraries), never for browser-only libraries. State the requirement in CONTRIBUTING.
- `sideEffects: false` if importing has none (CSS files excepted: list them).
- `bin`: target file starts with `#!/usr/bin/env node`; path uses `/`; test `--help` on Windows and Linux.
- Dependencies: runtime deps only if imported at runtime; dev tools in `devDependencies`. Never add a dependency for a few lines.
- Peer deps: framework/host libraries (react, vue) are `peerDependencies` with a wide range; mark `peerDependenciesMeta.<x>.optional: true` when only one subpath needs it.
- Add `prepublishOnly` running the verify gate, and `"publishConfig": {"access": "public"}` for scoped packages.

- **Registry health scores read the old fields.** npm.io flagged a package that had `exports`, `types` and `type: module` with "No TypeScript types" and "No ES module support". Also set top-level `main`, `module` (both the ESM entry for an ESM-only package) and `types`, next to `exports` (which still wins for modern tools), and pin them in a contract test. Set `homepage` to the project site (the repository link is shown separately).

## ESM / CJS rule

Default to **ESM-only** (`type: module`) if `engines.node >= 20`; modern Node can `require()` ESM. Go **dual** only if you must support older CJS consumers: build both from one source, separate `exports.require`/`import` blocks each with own `types` (`.d.cts`/`.d.ts`), and prove both with the tarball test. Never ship a package that only works through a bundler.

## Types

### TypeScript everywhere

Write **all** code in TypeScript: library source, the CLI (`src/cli.ts`, built as a second bundler entry; never copy a `.js` file into `dist`) and repo scripts (every script a `.ts` file, run with `node <file>.ts` through Node type stripping: explicit `.ts` import extensions, no enums or namespaces, `allowImportingTsExtensions` in tsconfig). Put `scripts/` in the typecheck, and have scripts import the package by name (resolved by `paths`) rather than from its `dist`, so the typecheck works before a build. The only acceptable JS is a config whose tool cannot load TypeScript (for example `eslint.config.js` without a loader); name it in CONTRIBUTING.

Hand-written `.d.ts` is fine for small APIs; generate (`tsc --declaration`) when source is TS. Either way: `tsc --noEmit` in `verify`, plus a **types usage test** (a `.ts` file importing every export and calling it, with `@ts-expect-error` for misuse) under `strict` + `nodenext`. Keep that file **outside `test/`** (e.g. `types-check/`): Node 22.18+/24 `node --test` executes `.ts` files it finds there.

**Ship declaration files, never TypeScript source.** `exports["."].types` (and the top-level `types`) must point to a built `.d.ts`/`.d.cts` file that is in the tarball. Pointing it at `./src/index.ts` makes consumers' compilers read raw `.ts` from `node_modules` (often rejected or slow), and npm then omits the "built-in TypeScript declarations" badge next to the package name, which is the quick visible symptom. Check: `npm pack --dry-run --json` lists a `.d.ts` file for every `types` target.

**A bundler plugin can emit no declarations without failing** (`vite-plugin-dts` logged "Declaration files built" and wrote nothing): always confirm with `npm pack --dry-run` that the `.d.ts` files are listed. `tsc -p tsconfig.build.json --emitDeclarationOnly` after the bundler is the dependable route. In a workspace, dependents resolve the core's declarations from its `dist`, so build the core first (`npm run build -w <core> && npm run build --workspaces`).

Concrete checks, all standard-library Python, exit 1 on failure: `python <skill-dir>/scripts/check_declarations.py <package-dir>` (every `types` target is a built, existing `.d.ts`); `python <skill-dir>/scripts/check_workspace_family.py <repo-root>` (one scope, lockstep version, internal deps `*`, LICENSE/README/`files`/`check:pack`/public access per package, release-please `extra-files` cover every package; `--independent` for separately versioned packages; ng-packagr packages, which publish `dist/`, are exempt from the `files` allowlist).

## Verify the tarball (before every release)

1. `npm pack --dry-run --json`: file list matches expectation (no tests, secrets, `.env`, big fixtures; has every `exports`/`bin` target).
2. Install the `.tgz` into a temp project; `import` every `exports` subpath; run the CLI.
3. `publint --strict` and `attw --pack . --profile esm-only` must be clean (add `--exclude-entrypoints` for CSS/asset exports; ignored node10/CJS rows are expected for ESM-only).
Automate as `npm run check:pack` and run it in CI. See references for a script.

## Versioning

Versions only move forward: the publish script must refuse anything below the registry's `latest`, and CI must fail a PR that lowers the version (see the release-automation skill for the full rules, including not unpublishing or moving `latest` back).

SemVer. Breaking = removed/renamed export, changed default, raised `engines`, dropped peer range. Keep `CHANGELOG.md` (Keep a Changelog); use Conventional Commits so notes derive from history. Pre-1.0: minor may break, say so in README.

## Release

- Default model: **release-please** (config + `.release-please-manifest.json`, `bump-minor-pre-major`) opens a release PR from Conventional Commits; a **human merges it**; the created release dispatches `publish.yml` (`workflow_dispatch`, input `tag_name`). Do not auto-merge release PRs unless the owner asked.
- `publish.yml`: checkout the tag, `npm ci`, `npm run verify`, then an **idempotent** publish script (template in [npm checklist and recipes](references/npm-details.md)) that fails if the tag differs from `package.json` and skips versions already on the registry, then `npm publish --access public --provenance`.
- **Trusted publishing (OIDC)**: `permissions: id-token: write, contents: read`, **Node 24** (npm >= 11.5.1), no stored token, no `NPM_TOKEN` secret. The trusted publisher (owner, repo, workflow file `publish.yml`) is configured on npmjs.com in the package's settings, **after** the package exists.
- **Bootstrap:** the first version must be published once by an authenticated maintainer, because trusted publishing attaches to an existing package. Run `npm publish --access public` in a **real interactive terminal**: an agent shell cannot wait for the security-key or browser approval and fails with `EOTP`. Accounts with staged publishing first create a `0.0.0-stage` placeholder version; the real version follows. After that, only the workflow publishes. Say so in `docs/releasing.md`.
- **Trusted publisher form** (package Settings, GitHub Actions): owner, repository, workflow filename `publish.yml`; tick *Allow npm publish* if the workflow runs plain `npm publish` (otherwise it must use staged publishing). The settings page asks for the security key before showing and again before saving. The entry shows *Pending validation* until the first publish from that workflow succeeds, so merge the next release PR promptly; it then shows *Valid*.
- **Verify the release:** `npm view <name> versions dist-tags`, check `dist.attestations` for provenance, and run `npx <name>` from a scratch directory. The registry can take a few minutes to list a new version.
- 2FA enforced on the npm account. Agents never type npm passwords or one-time codes: ask the user to log in (`! npm login`) or complete the prompt.
- Publishing is irreversible (versions can never be reused): confirm before the first publish unless the user already asked for it.

## Supply chain

Commit `package-lock.json`; CI uses `npm ci` only. Test script is plain `node --test` (Node 20 does not expand globs; a directory argument breaks on Node 24). Dependabot major bumps (parser/runtime libs) are reviewed against the test suite, never merged blindly; bot merge rules and stale-branch handling are in `repo-foundations` (CI and release reference). A major that raises the minimum Node version means raising `engines` and the CI matrix together. `npm audit --omit=dev --audit-level=high` in CI. Pin third-party actions to commit SHAs. Enable Dependabot/Renovate (npm + github-actions, grouped, weekly). Minimise dependencies; review new ones for maintainers, install scripts, size. Consumers' `ignore-scripts` must work: never rely on `postinstall`; for CI/dev installs consider `npm ci --ignore-scripts` and run needed builds explicitly.

## Package README must-haves

**The README on npm and the README on GitHub are the same file.** The package ships exactly the repository README: a single `README.md` at the package root, or in a monorepo a copy of the root README made by `prepack` (or a symlink resolved at pack time) and committed so the check can compare them. Never maintain two versions. Use absolute `https://` URLs for images and badges, and for links to repository files, so they render on both sites. `check_npm_package.py` fails when the package has no README or when it differs from the repository README.

Badges (npm version, CI, license); one-line pitch; **Install** (`npm i x`, plus peer deps needed); **Quickstart** that runs as pasted; **API** (every export, in short); **CLI usage** if any; **Limits/Non-goals**; Node/browser support; Contributing link; License. README ships in tarball.

## Project site (GitHub Pages)

A public package benefits from a one-page project site (install line, live demos, gallery). Use the `project-site` skill: it generates the page from `package.json` and `docs/site.json`, with a pinned deploy workflow and checks. Then use `search-indexing` so Google finds it (sitemap, robots, canonical, Search Console), and set `homepage` to the site URL.

## Docs you ship must be proven

Every install command, import and framework snippet in README/docs is run in a real scratch app (fresh `npm pack` tarball, production build, load in a browser) before release, and the doc states the versions tested (e.g. "Angular 22.3 only"). Untested versions are listed as untested, not implied.

## Open-source contribution surface

Besides the package: `LICENSE`, `README` (written as a project, not a research report: pitch, install, quickstart, status), `CONTRIBUTING.md` (setup, `npm run verify`, commit convention), `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, issue and PR templates, `AGENTS.md` + `CLAUDE.md`, topics/description on the GitHub repo, `docs/releasing.md`. Changes from outside contributors run the same CI with no secrets. Branch auto-delete, PR/issue templates and `.gitattributes` come from the `repo-foundations` governance baseline; do not duplicate them here.

**Issue labels.** Use the `repo-foundations` taxonomy (Issue Labels) and add the npm-specific parts: one `area:` label per subpath export or wrapper (`area:core`, `area:react`, `area:vue`, `area:cli`); `breaking-change` for anything that needs a major bump; `needs-repro` for bug reports until they include a minimal reproduction; `upstream` for problems in a host framework or dependency. Keep Dependabot's `dependencies` and release-please's `autorelease: *` labels as they are. Route security reports to `SECURITY.md` (private advisory), never to a public label.

## Framework-wrapper modules

One zero-dependency **core** + thin wrappers. Decide the layout before the first publish, because splitting later is a breaking change:

- **Split into packages when the module has a browser-safe part and a Node-only part** (file system, DOM shims, parsers, headless browsers, CLI). A single package forces front-end users to install the heavy Node dependencies and breaks their bundlers. Typical set: `core` (browser-safe, no dependencies, no `node:` imports), `node`/`cli` (heavy dependencies, bin, re-exports core), and one package per framework (`react`, `vue`, ...).
- **Subpath exports of one package are fine only when everything stays light** and every optional framework is an optional peer.
- **Name them as one family.** Use one scope for all (`@you/x`, `@you/x-core`, `@you/x-react`), including the CLI, even if the bare name is free: mixing a bare CLI with scoped siblings is confusing and hard to undo. `npx @you/x` works when the bin is named `x`.
- **npm workspaces** under `packages/*`, a private root, all packages on **one lockstep version** (release-please `extra-files` bumps each `package.json`), internal dependencies as `*`.
- **Core must be browser-safe, by test:** no `node:` imports, no optional peers, empty `dependencies`. Read assets (CSS, templates) at build time into a generated JS module with a check that it is in sync (normalise line endings so Windows checkouts pass), never with `readFileSync` at import.
- Wrappers add no logic and have **parity tests** (wrapper output equals core output); each framework is an **optional peer** of its wrapper only.
- **Live or animated components: one framework-free function in core, thin wrappers.** Put the behaviour in a core function such as `mount(el, options)` that returns a stop function, and keep each wrapper to prop mapping and lifecycle; otherwise the same loop is copied per framework and drifts (one wrapper restarts on prop change, another does not). That function should: respect `prefers-reduced-motion` by default with an opt-out prop (one still frame, not "static if you remember"), cap the frame rate (30 fps is plenty), pause while scrolled out of view (`IntersectionObserver`), and restart on any prop change. Measure before optimizing: break a frame's size down by element and attribute first (in one generative package 82 KB of a 258 KB frame was path data and gradients only 24 KB, so shrinking markup was not the lever; the repaint rate was).
- **Test components in a real browser, not only the type checker.** A small test drives the installed Chrome with `playwright-core` (`chromium.launch({ channel: 'chrome' })`; GitHub's ubuntu runners have it), bundles an entry file with a Vite library build, and asserts behaviour: it mounts, writes to the DOM at the capped rate (count with a `MutationObserver`), pauses off-screen, honours `reducedMotion` (`newPage({ reducedMotion: 'reduce' })`), restarts on a prop change, stops on unmount. Skip locally when Chrome is missing but fail when `CI` is set. Break the behaviour once on purpose and confirm the tests fail: a suite that passed on its first run has proven nothing yet. A framework that is expensive to boot in a browser (Angular) may stay type-checked and built if its wrapper is a few lines over the tested core function; say so in the docs.
- Every package needs its own `README`, `LICENSE`, `files`, `check:pack` and trusted publisher; the publish script loops in dependency order (core first) and is idempotent. Each new package needs its own first manual publish.
- Declare every module you import; a package that works only because a dependency hoists it breaks for consumers.
- **Prove it with a real bundler:** `npm pack` each package, install the tarballs in a scratch Vite (or webpack) app, run the production build, and load the result in a browser. A `node:fs` "externalized for browser compatibility" warning means the core is not browser-safe.

## CLI modules

`bin` map, shebang, exit codes (0 ok, non-zero error, message on stderr), `--help`/`--version`, no reliance on shell features, path handling via `node:path`. CI matrix **ubuntu + windows** (add macOS only if native paths); matrix Node versions from `engines` up to current LTS. Run the installed-tarball CLI in the matrix.

## License

`LICENSE` file at root, SPDX `license` field matching it, copyright holder and year. Check dependency licenses are compatible. **Use the complete, unedited licence text** (a hand-typed MIT that stops after the warranty paragraph makes GitHub list the licence as "Other"); after pushing, `gh api repos/<owner>/<repo>/license -q .license.spdx_id` must print the SPDX id.

## Adapter package READMEs

Every framework adapter package (`-react`, `-vue`, `-angular`, ...) gets its own README that stands alone on npm, written to the same template so a reader of one can find things in all:

1. Title and badges (npm version, CI, license).
2. One bold line: what it is for this framework, plus the supported framework versions.
3. A hero image or GIF with an absolute `https://` URL.
4. Feature bullets (deterministic, typed, themeable, ...).
5. `Install` with the adapter and its core package.
6. `Quick start`: one complete, copy-pasteable component in the framework's own idiom, plus the one-time stylesheet or setup step.
7. A props/inputs table: name, type, required or default, what it does; and what is thrown on invalid input.
8. `Building blocks` for the smaller components, then optional feature sections (paging, theming) with a gallery.
9. `Documentation`, `Other packages` (a table linking every sibling), `Contributing`, `License`.

Generate the set from one script or template so they cannot drift, keep snippets compiled or run against the real package before release, and state which framework versions were actually tested. The reference set is the sprouts adapter READMEs; the newsprinter ones follow the same outline.

## Registry health score (npm.io and similar)

What to do about each yellow flag: **No tests** (quality: Tests): the registry looks for a `scripts.test` in the published `package.json`, not for test files in the tarball (those stay out of it). Give every package one, in a workspace pointing at the root runner (for example `vitest run --root ../.. packages/<name>`), and run it once before committing. **No TypeScript types** and **No ES module support**: legacy fields above. **Pre-1.0 release** (quality: Stable release): cut `1.0.0` once the API is one you will keep (a deliberate, announced step; put `Release-As: 1.0.0` in the footer of a commit that reaches main, then merge the release PR; every package of a workspace moves together and never below the registry `latest`), do not drift at 0.x forever. **Low download count**: not fixable in the package; it comes from the README, the project site, examples and posting it where users look. Recheck after the next publish: scores are cached and lag the registry.

## Common mistakes

| Mistake | Fix |
|---|---|
| `types` after `default` in `exports` | `types` first |
| `engines` declared but nothing stops an old Node | root `engines` plus `.npmrc` `engine-strict=true` |
| CLI or repo scripts left as `.js`/`.mjs` | port to `.ts`, typecheck them with the package |
| Declaration plugin reports success, tarball has no `.d.ts` | emit with `tsc --emitDeclarationOnly`, check `npm pack --dry-run` |
| only `exports` set: registries report "no ES module support / no types" | add top-level `main`, `module`, `types` (same targets) and a contract test |
| hand-typed MIT licence, GitHub shows "Other" | paste the full SPDX text; verify with the GitHub licence API |
| `types` points at `src/*.ts`, no `.d.ts` in the tarball, no TS badge on npm | emit declarations (`tsc --emitDeclarationOnly`) into `dist/` and point `types` there |
| No `files` → ships tests/secrets | allowlist + `npm pack --dry-run` in CI |
| Works in repo, breaks installed | install tarball in temp project |
| Peer dep as hard dependency | optional peer, declared on the wrapper only |
| One package mixes browser code with Node-only dependencies (jsdom, parsers, `node:fs` at import) | split core / node / wrappers; test core for no `node:` imports |
| CLI left on a bare name while siblings are scoped | one scope for the whole family before the first publish |
| Generated file compared byte-for-byte fails on Windows CI | normalise CRLF in the generator and the check |
| `npm publish` fails with `EOTP` in an agent shell | Run it in a real terminal; agents never enter codes |
| Long-lived `NPM_TOKEN`, repeat laptop publishes | OIDC trusted publishing; laptop only for the one-time bootstrap |
| Bare package name taken, docs say `npx name` | scope the package, document `npx @scope/name` |
| `node --test "test/*.js"` fails on Node 20; `.ts` under `test/` runs on 24 | plain `node --test`; types check outside `test/` |
| Snippets never run in a real app | scratch-app check, list versions tested |
| Floating `actions/x@v4` | pin SHA |
| No CHANGELOG / untagged releases | CHANGELOG + `vX.Y.Z` tags |
| Only ubuntu CI for a CLI | add windows-latest |
| Unlisted subpath import works by accident | `exports` is closed; test every entry |
| `bin` missing shebang / CRLF | shebang + `.gitattributes` `eol=lf` |
| README lacks install/quickstart | see README must-haves |

## One-page checklist

- [ ] name free/scoped; metadata + SPDX license + LICENSE
- [ ] all source, CLI and scripts are `.ts`; `engines` enforced with `engine-strict`
- [ ] `exports` (types first) plus top-level `main`, `module`, `types`; `files`, `engines`, `type`, `sideEffects`, `bin` shebang; `homepage` set; full licence text
- [ ] deps minimal; peers optional where needed; browser-safe core split from Node-only code, one scope for all packages, lockstep versions
- [ ] packed tarballs build in a scratch Vite app and run in a browser
- [ ] typecheck + types usage test in verify
- [ ] `check:pack`: dry-run list, tarball import of every export, publint, attw
- [ ] CHANGELOG, SemVer, tag matches version
- [ ] release-please + human-merged release PR, `publish.yml` (dispatch, idempotent, tag==version, `--provenance`, OIDC, Node 24)
- [ ] first-publish bootstrap done, trusted publisher configured and *Valid*, no `NPM_TOKEN`
- [ ] GitHub repo homepage links to the npm package page
- [ ] docs snippets run in real apps; versions stated
- [ ] contribution files: CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, templates, releasing.md
- [ ] lockfile, `npm ci`, `npm audit`, SHA-pinned actions, Dependabot
- [ ] CI matrix ubuntu+windows (CLI/native), Node versions from `engines`
- [ ] README: badges, install, quickstart, API, limits, license; identical on npm and GitHub (absolute URLs)

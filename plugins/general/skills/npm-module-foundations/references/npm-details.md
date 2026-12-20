# NPM details and recipes

## Tarball check script (`scripts/check-pack.js`)

```js
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
const sh = (c, a, o = {}) => execFileSync(c, a, { encoding: "utf8", shell: process.platform === "win32", ...o });
const pkg = JSON.parse(readFileSync("package.json", "utf8"));
const [{ filename, files }] = JSON.parse(sh("npm", ["pack", "--json"]));
const names = files.map((f) => f.path);
for (const bad of [/^test\//, /\.env/, /^\.github\//]) if (names.some((n) => bad.test(n))) throw new Error("unexpected file: " + bad);
const dir = mkdtempSync(join(tmpdir(), "pack-"));
writeFileSync(join(dir, "package.json"), '{"type":"module"}');
sh("npm", ["install", resolve(filename)], { cwd: dir });
const specs = Object.keys(pkg.exports).map((k) => pkg.name + k.slice(1));
writeFileSync(join(dir, "t.mjs"), specs.map((s) => `await import(${JSON.stringify(s)});`).join("\n"));
sh("node", ["t.mjs"], { cwd: dir });
if (pkg.bin) sh("npx", [Object.keys(pkg.bin)[0], "--help"], { cwd: dir });
```
Optional-peer subpaths (react/vue) will fail to import if the peer is absent; install the peer in the temp project or test those separately. Add `"check:pack": "node scripts/check-pack.js && publint && attw --pack ."` to scripts.

## Release workflow skeleton

Working copy: <https://github.com/mariosakka/newsprinter> (`.github/workflows/release-please.yml`, `publish.yml`, `scripts/publish.mjs`, `docs/releasing.md`, `release-please-config.json`). Multi-package variant: <https://github.com/mariosakka/sprouts>.

`release-please.yml` (on push to main): run `googleapis/release-please-action@<sha>` with config + manifest; `if: release_created`, dispatch `publish.yml` with `tag_name`. Merging the release PR stays manual.

`publish.yml`:
```yaml
on:
  workflow_dispatch:
    inputs: { tag_name: { required: true, type: string } }
permissions: { contents: read, id-token: write }
jobs:
  npm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<sha>
        with: { ref: "${{ inputs.tag_name }}" }
      - uses: actions/setup-node@<sha>
        with: { node-version: 24, registry-url: "https://registry.npmjs.org", cache: npm }
      - run: npm ci
      - run: npm run verify
      - run: node scripts/publish.mjs "${{ inputs.tag_name }}"   # tag==version, skip if published, npm publish --provenance --access public
```
### Idempotent publish script (`scripts/publish.mjs`)

```js
// Fails if the tag differs from package.json; skips versions already on the registry.
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";

const tag = process.argv[2];
const m = tag?.match(/^v(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$/);
if (!m) throw new Error("Release tag must be v<semver>.");
const { name, version } = JSON.parse(readFileSync("package.json", "utf8"));
if (version !== m[1]) throw new Error(`package.json is ${version}; tag expects ${m[1]}.`);

const res = await fetch(`https://registry.npmjs.org/${encodeURIComponent(name)}/${version}`);
if (res.ok) { console.log(`${name}@${version} already published; skipping.`); process.exit(0); }
if (res.status !== 404) throw new Error(`Registry check failed: ${res.status} ${res.statusText}`);

const out = spawnSync("npm", ["publish", "--access", "public", "--provenance"], { stdio: "inherit", shell: process.platform === "win32" });
process.exit(out.status ?? 1);
```

Trusted publishing: after the first manual publish, add the Trusted Publisher in the package settings on npmjs.com (GitHub Actions, owner, repo, workflow file `publish.yml`). No `NODE_AUTH_TOKEN`, no `NPM_TOKEN`. Requires npm >= 11.5.1 (Node 24 ships it). Verify current requirements at publish time.

## CI matrix

```yaml
strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest], node: [20, 22] } }
runs-on: ${{ matrix.os }}
```

## Dependabot (`.github/dependabot.yml`)

```yaml
version: 2
updates:
  - { package-ecosystem: npm, directory: /, schedule: { interval: weekly }, groups: { dev: { dependency-type: development } } }
  - { package-ecosystem: github-actions, directory: /, schedule: { interval: weekly } }
```

## Conventional commits to version

`fix:` patch, `feat:` minor, `feat!:`/`BREAKING CHANGE:` major. Use `npm version <level>` (creates commit + tag) after updating CHANGELOG, then push the tag.

## Types usage test

`test/types/usage.ts`: import each export, call with valid input, and `// @ts-expect-error` invalid input; include in `tsconfig` `include`; run `tsc -p`. Wrapper subpaths: one block each.

## Wrapper parity test

Render the same fixture with core and with each wrapper (react `renderToStaticMarkup`, vue `renderToString`); assert equal after normalizing framework-only markers.

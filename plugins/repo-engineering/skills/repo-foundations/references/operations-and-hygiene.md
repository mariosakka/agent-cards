# Operations And Hygiene

Practical guidance on hooks, CI, devices and delegated
agents. Apply what fits the project.

## Git And CI

- **Policy gates.** Use [CI and release](ci-and-release.md) as the source of
  truth for CI, hook, secret-scanning, and source/test synchronization rules.
- **Executable bits.** Every tracked script is mode 100755 in the index; check
  it in CI or an audit script. A script committed as 100644 exits 126 in CI while
  a Windows hook runs it fine. Fix with `git update-index --chmod=+x`;
  `scripts/foundations_audit.py` reports tracked shebang scripts that lack it.
- **Verify CI after a push.** Do not report "pushed" or "green" until the
  workflow result for that commit has been read (`gh run list`, `gh run watch`).
  Provide a one-command check in the developer tooling.
- **Skipped is not passed.** An all-skipped contract or device run is a finding:
  record the reason and surface the skips in the workflow summary. Parse the test
  count from the reporter CI actually uses; a local format may differ.
- **Line endings.** Add `.gitattributes` (`text eol=lf` for scripts and hooks).
  `sed -i` and editors can silently rewrite a whole tree on Windows; renormalize
  in one dedicated commit.
- **Staging.** `git add -A` after tooling runs picks up generated files and large
  traces. Add an ignore rule when adding the tool that writes a new output folder.
- **Agent and tool workspaces.** Folders written by agents and assistants
  (`.superpowers/`, `docs/superpowers/`, `.claude/`, `.codex/`, `.gemini/`,
  `.cursor/`, `.windsurf/`) are never committed: they hold plans, scratch
  output, local settings and transcripts that are machine- and person-specific.
  Add them to `.gitignore` in the repository's first commit alongside the
  language-specific rules, and move anything worth keeping into normal docs
  (for example `docs/design/`). Plugin repositories may track their own
  manifests (`.claude-plugin/`, `.codex-plugin/`); that is product, not state.
  The audit warns when these paths are untracked-but-not-ignored or tracked.
- **Scheduled live checks.** Alert when they stop producing evidence, not only
  when they fail.

## Registers And Audits As Code

For projects with recurring issues, performance work, or measurable release
limits, keep one canonical register and validate its required fields. Automate
stable, high-value drift checks (such as test inventory or benchmark count
regressions); do not add a ledger or audit script when existing tooling already
provides the needed visibility. Link each accepted limit to its reason, owner,
evidence, and recheck trigger.

## Reproducible Environments And Seed Data

- Document a clean-machine setup with exact prerequisites and one canonical
  command for starting required local services and running checks.
- Turn repeated setup, migration, seed, reset, and teardown steps into small
  scripts or task-runner commands with validated inputs, safe defaults, clear
  exit codes, and no embedded secrets. Keep them idempotent where practical,
  test their failure paths, and list their purpose and exact invocation in the
  canonical developer-tool index; do not leave important setup as a long manual
  command sequence.
- Use Docker Compose or an equivalent only when local infrastructure (such as
  a database, cache, or queue) materially improves reproducibility. Pin service
  versions, add readiness/health checks, use non-production credentials, and
  document start, reset, and teardown commands. Do not add containers just to
  satisfy a checklist when the project has no such dependency.
- Keep schema migrations and seed data separate. Seeds should be deterministic,
  repeatable, synthetic or sanitized, and safe to rerun. Require an explicit
  local/test environment guard; never seed production automatically or commit
  private/customer data. Document how test fixtures differ from developer demo
  data and how both are reset.
- Test the documented bootstrap and seed commands from a clean environment,
  including failure when required services are unavailable. Keep secrets in
  ignored local env files or a secret manager, with a committed example file
  containing placeholders only.

## Telemetry And User-Submitted Bug Reports

- Treat product telemetry and an explicit support/bug report as separate data
  flows. Document purpose, consent/opt-out, collected fields, retention,
  access, deletion, and the destination before enabling either in production.
- Collect the minimum useful diagnostics (for example app/build version,
  platform/OS, device model, and a sanitized error category). Strip tokens,
  credentials, personal identifiers, URLs with sensitive query data, and user
  content by default. Capture screenshots or logs only after a clear user action
  and consent; provide a preview/redaction path where feasible.
- Route repository issue creation through a trusted backend or narrowly scoped
  GitHub App. Never ship repository-write credentials in a client. Validate and
  size-limit payloads, rate-limit abuse, and keep an audit trail without
  retaining unnecessary report content.
- Make submission retry-safe with an idempotency key. Deduplicate on the
  server using a stable fingerprint of normalized issue category and sanitized
  diagnostic signature, not title text alone. Preserve distinct reports when
  meaningful context differs; add new evidence to an existing issue rather
  than silently discarding it. Return the created/existing issue reference and
  define retry/queue behavior when GitHub is unavailable.
- Test redaction, consent and opt-out, payload validation, rate limits,
  deduplication versus distinct reports, retries, and GitHub/API failure paths
  with fakes. Do not require a live repository write in ordinary CI.

## Accidental Publication

When private data reaches a remote: take a backup bundle, get explicit approval,
rewrite with `filter-repo` or `filter-branch`, verify that commit count and
subjects match, map old to new hashes and fix documents that cite them, push with
`--force-with-lease`, and remember that hosts and forks cache old objects.

## Devices And Performance

- Run a preflight (device attached, battery, storage, screen state) first.
- Restore every changed device setting in a trap.
- Confirm a setting took effect (measured frame rates, reported power state)
  instead of trusting the command that set it.
- Remove data that performance runs leave behind before functional runs.

## Parallel Agents And Worktrees

One actor per physical device. Give docs-only agents no device access. Check each
agent's claim against its diff.

- **Disjoint slices.** Each slice declares `Owns` (exact paths) and `Needs`
  (upstream slices). Slices in the same wave never own the same file or an
  ancestor/descendant path. See [roadmaps](roadmaps.md).
- **Shared-files protocol.** Keep a table of shared files (registries,
  lockfiles, shared localization catalogs, top-level config, release
  checklists). Parallel slices never edit them. Each slice records requested
  shared edits in a structured handoff report (for example
  `docs/dev/slices/<id>.md`); one integration step applies them mechanically at
  wave end.
- **Boundary check.** A script (for example `check-slice-ownership`) compares
  `git diff --name-only <base>...HEAD` with the slice's `Owns` paths plus its
  report, and fails before push or merge on unowned or shared-file edits.
- **Worktree lifecycle.** Provide `new`, `sync`, `verify`, and `clean` helpers
  that keep worktrees under a dedicated root outside the main checkout.
  `clean` refuses unless the worktree has no active process, a clean tree,
  commits retained on the base/upstream, and untracked/ignored files inspected
  or explicitly authorized for removal. Run `git worktree prune --dry-run`
  before pruning. Windows may keep an empty folder locked: report it and retry
  later rather than forcing removal.
- **Leftover dependency folders.** After `git worktree remove`, the agent's `node_modules` can remain (it is git-ignored, so git leaves it). On Windows its workspace links are junctions: list the reparse points and confirm every target is inside that folder before deleting, then remove it with `cmd /c rmdir /s /q <dir>`, which does not follow junctions (never `rm -rf` or `Remove-Item -Recurse` through one). `scripts/remove_leftover_dir.py <dir> --inside <worktrees root>` does the check and the removal (dry run by default, `--delete` to act; it refuses links that point outside, folders outside the root, and still-registered worktrees). Exclude `.claude/worktrees` from the test and lint globs, or a live or leftover worktree makes every test file run twice.
- **Bundled helpers.** `scripts/check_slice_ownership.py` (boundary check and
  `--wave` overlap check) and `scripts/worktree.py` (`new|sync|verify|clean`,
  `clean` needs `--inspected` before removing untracked/ignored files) implement
  these rules; copy or invoke them from the project's task runner. Process
  detection uses `/proc` on Linux and a rename probe on Windows; it cannot see
  open handles on macOS, so check there manually.
- **Safety tests.** Test the helpers against temporary git repositories: cleanup
  must refuse dirty state, unmerged commits, active processes, and uninspected
  untracked files, and the boundary check must fail on unowned paths.

## Local Verification When CI Is Restricted

See [CI and release](ci-and-release.md#one-command-verification) for the
`verify` entry point. Keep hook logic in the project's cross-platform runtime so
it behaves the same on every OS.

## Local-Auth External State

For SaaS or cloud backends where CI cannot hold credentials, manage state as
code with four commands:

- `pull`: write desired state as deterministic, stable-sorted files.
- `plan`: compare with the remote; exit non-zero (for example 2) on drift.
  Destructive removals are reported as manual, never auto-executed.
- `apply`: dry-run by default, needs an explicit confirmation flag, and runs
  writes sequentially when the backend forbids concurrent metadata writes.
- `migrate`: numbered, idempotent, batched scripts, dry-run by default.

Get tokens from the signed-in developer CLI at run time. Never hard-code
environment URLs or write tokens to disk or logs. Test diff, apply, and
migration logic in CI with mocked transports.

An optional pre-push drift check against a live environment must be read-only
and time-bounded. Fail on drift with a remediation hint; warn and continue when
offline or unauthenticated.

## Repository Governance Baseline

At repository creation or hardening, check:

- Automatic deletion of merged head branches (`delete_branch_on_merge` on
  GitHub).
- A `### Verification evidence` section in the pull request template, and a
  `Closes #` line for the issue (see [traceability](traceability.md)).
- A `SECURITY.md` (root, `.github/` or `docs/`): supported versions, a private
  reporting channel (enable GitHub private vulnerability reporting), and what
  response to expect. Never ask reporters to post details in a public issue.
- A `CODEOWNERS` file (root, `.github/` or `docs/`): a default `*` owner plus
  explicit owners for security-sensitive paths (workflows, hooks, release
  config, `SECURITY.md`, `CODEOWNERS` itself). Keep every owner valid; where the
  team allows it, require code-owner review in branch protection. A solo
  maintainer owns everything.
- A label taxonomy file synced by script (see Issue Labels).
- `.gitattributes` with LF endings, the secret-scanner config, issue templates,
  and the PR template kept in step with the repository's checks.

## Issue Labels

Define labels deliberately instead of accepting the platform defaults:

- **One source of truth.** Keep the taxonomy in `.github/labels.yml` (name,
  color, description) and sync it with a script (`gh label create --force`),
  so labels are reviewable and reproducible. Every label has a description.
- **One label per axis, prefixed by axis.**
  - `type:` bug, feature, docs, chore, question. Mirror the Conventional Commit
    types so issues, PRs and release notes group the same way.
  - `area:` one per module, package or layer, taken from the architecture
    index. Add one when a new boundary appears; remove it when the boundary goes.
  - `priority:` p0 to p3, aligned with the severity scale of the known-issues
    register.
  - `status:` needs-triage, needs-info, blocked. Do not duplicate GitHub's
    open/closed state, assignees, milestones or project board status.
  - Contributor and resolution labels keep their conventional names:
    `good first issue`, `help wanted`, `duplicate`, `wontfix`, `invalid`.
- **Triage by default.** Issue templates apply `needs-triage` and the matching
  `type:` label. Every template references only labels that exist.
- **Keep it small.** Aim for about 25 labels or fewer; delete labels nobody
  uses; color by axis. Leave labels owned by bots (`dependencies`,
  `autorelease: *`) alone.

## Mobile Signing

Keep signing keys and their properties files out of Git. Document the cost of
moving installed copies from debug to release or store signing (data loss unless
exported first), and check that no release workflow falls back to debug signing.

---
name: repo-foundations
description: >-
  Establish or improve a repository's engineering foundations: project structure,
  coding standards, tests, CI, Git hooks, documentation, releases, and workspace
  hygiene, adapted to the technology and product risks.
---

# Repository Foundations

Apply this skill to the user's requested scope. Inspect existing conventions
first; preserve existing work and avoid speculative infrastructure.

## Rulesets

1. **Structure and discovery.** Follow ecosystem conventions, keep boundaries
   testable, localize user-facing text, and make important knowledge easy to
   find. Read [architecture and quality](references/architecture-and-quality.md)
   and [indexes and inventories](references/indexes-and-inventories.md). Read
   [agent instructions](references/agent-instructions.md) when creating or
   changing `AGENTS.md` or `CLAUDE.md`. Every repo gets both files.
   With a database, or with search or retrieval for AI, apply its data access
   and search rules: enforced indexes and a recorded search choice.
2. **Confidence and enforcement.** Assess relevant test layers for every
   feature; additions, changes, and removals must keep tests and any maintained
   indexes aligned.
   Put fast checks in pre-push and deterministic authoritative gates in CI. Read
   [CI and release](references/ci-and-release.md).
3. **Operations and protection.** Make setup, data, performance, telemetry,
   publication, and cleanup reproducible and safe for the product. Read
   [operations and hygiene](references/operations-and-hygiene.md) and the CI
   reference for delivery rules.
4. **Traceability.** Every feature can be followed from its issue and assignee to
   the pull request and commits, and back, even with one person on the project.
   Create an assigned issue before starting, link it in an assigned pull request,
   and make `scripts/trace_work.py pr` a required check. Read
   [traceability](references/traceability.md).
5. **Roadmaps.** For multi-step work, create and maintain a staged roadmap with
   explicit outcomes, dependencies, acceptance checks, and parallelizable
   tasks. Follow [roadmap guidance](references/roadmaps.md). Parallel agents get
   disjoint `Owns` slices, a shared-files protocol, and a boundary check.
   Bundled helpers in `scripts/`: `check_slice_ownership.py`, `worktree.py`,
   `remove_leftover_dir.py` (junction-safe removal of a leftover folder such as a
   removed worktree's `node_modules`),
   `docs_check.py`, `verify.py`, `release_prepare.py`, `trace_work.py`, `check_governance.py`
   (SECURITY.md, CODEOWNERS, label taxonomy), `foundations_gate.py` (audit plus
   governance, the gate every specialization runs first). Run
   `check_governance.py` in CI, the local validate scripts and the pre-push hook.

## Specializations

Some project types add rules on top of these foundations. Apply this skill first,
then the specialization; the specialization never repeats the rules above. A
specialization must open with a Step 0: call this skill with the Skill tool,
then run `foundations_gate.py`. A structure test enforces this for every skill
listed here.

- **Open-source NPM packages** (libraries, CLIs, framework wrappers):
  `npm-module-foundations`.
- **Public, contribution-ready projects** (any ecosystem): name and license
  checks, README, examples, generated screenshots, contribution files:
  `open-source-project-foundations`.
- **Automated releases** (release PRs, publish workflows, bootstrap, failed
  runs): `release-automation`.
- **Dependency-bot pull requests** (majors, raised runtime minimums, stale
  branches): `dependency-update-triage`.
- **Cross-platform apps** (one product on several operating systems or form
  factors, any technology): `cross-platform-app-foundations`.

## Workflow

1. Inspect product constraints, source layout, tests, docs, toolchain, hooks, CI,
   release process, and current risks. Ask only about decisions that materially
   change the solution.
2. Select applicable rulesets; record justified N/A decisions. Avoid adding
   indexes or tools that do not improve navigation or repeatability.
3. Implement the smallest coherent change. Update callers, tests, relevant
   maintained indexes, and canonical docs together. Automate repeated tasks
   with tested helpers and keep a canonical developer-tool index of purpose,
   prerequisites, and invocation.
4. Map each applicable rule to a test, pre-push check, CI gate, or human review.
   Test the enforcement wiring. Keep slow/device suites out of pre-push; CI
   remains authoritative if hooks are missing or bypassed.
5. Run `python <skill-dir>/scripts/foundations_audit.py <repo>` as a heuristic
   gap check, then run relevant project checks. Verify remote CI before claiming
   a push is green. Report failures, skips, assumptions, and unverified support.

## Safety

Never publish secrets, personal files, private exports, screenshots, local
databases, machine-specific configuration, or sensitive identifiers without
authorization. Review staged content and artifacts; require Gitleaks or an
equivalent in CI and the installed pre-push hook. Keep exceptions narrow,
owned, and time-bounded. If a credential is exposed, revoke/rotate it; removing
the text alone is insufficient.

Never commit agent or tool working state: `.superpowers/`, `docs/superpowers/`,
`.claude/`, `.codex/`, `.gemini/`, `.cursor/`, `.windsurf/` and similar folders
(plans, specs, scratch notes, brainstorm output, local settings, transcripts).
Create a proper `.gitignore` when the repository is created, covering the
language and tools in use plus these agent folders; keep durable decisions in
ordinary project docs instead. A repository whose product is an agent plugin may
track its own manifests (for example `.claude-plugin/`); `AGENTS.md` and
`CLAUDE.md` are files, not workspaces, and stay committed. Ignore rules do not
untrack files already committed: run `git ls-files` for these paths and remove
them from the index (`git rm -r --cached`) only with authorization.

Use `python <skill-dir>/scripts/repo_check.py <repo>` for a read-only status,
worktree, and staged-filename inventory; it does not inspect content or certify
publication safety. Remove only task-created temporary files. Before removing a
delegated worktree, follow the lifecycle rules in
[operations and hygiene](references/operations-and-hygiene.md): inactive, clean,
commits retained, ignored/untracked data inspected or explicitly authorized. Use `git worktree prune --dry-run` before pruning metadata. Delete
branches only with authorization and after verifying commit retention. Never
remove unrelated user changes, caches, branches, or worktrees.

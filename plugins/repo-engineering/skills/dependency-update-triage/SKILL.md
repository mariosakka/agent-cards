---
name: dependency-update-triage
description: Use when dependency-update bot pull requests (Dependabot, Renovate) are open or failing: deciding what to merge, handling major version bumps, raised runtime minimums, CI matrix failures, lockfile conflicts, stale update branches, or setting up auto-delete for merged branches.
---

# Dependency Update Triage

Specialization of `repo-foundations` (dependency-update automation). **Step 0, before anything else: call the Skill tool with `repo-foundations` (`repo-engineering:repo-foundations` when installed as a plugin) and follow it.** Then run `python <skills-dir>/repo-foundations/scripts/foundations_gate.py <repo>` and do not continue until it passes. This is the procedure for acting on the pull requests the bot opens.

## Procedure

1. **List** open update PRs with their checks. Group by kind: GitHub Actions, dev tooling, runtime dependencies, majors.
2. **Read failures before merging anything.** A red check on a major bump is information, not noise.
3. **Patch and minor, checks green:** merge. Majors: read the release notes for breaking changes, check the repo's use of the changed API, then merge only if tests and the verify gate prove it works.
4. **A major that raises the minimum runtime** (for example the required Node version): raise the declared engines/runtime range **and** the CI matrix in one change, drop versions that are end-of-life, and update docs that state the supported range. Do not pin the old major to keep an obsolete runtime alive unless users need it.
5. **Rebase, don't hand-merge conflicts.** After another PR changes the lockfile, ask the bot to rebase (`@dependabot rebase` or its equivalent) and wait for a fresh run. Merge one at a time in dependency-dependent order.
6. **Pin actions to commit SHAs** and let the bot update them; check that the pinned SHA matches the tagged release in its PR.
7. **Clean up.** Enable "automatically delete head branches" in the repository settings, and record it in the contributing or releasing doc. Remove stale update branches after their PRs close; confirm each branch is merged or superseded first. Remote branches deleted on GitHub may only be stale local refs: `git remote prune origin`.
8. **Prove the bot works** with a real PR and its workflow run, not just the config file.

## Rules

- Never merge a PR whose checks are pending or failing, and never bypass branch protection or hooks.
- Security updates take priority over scheduled ones; keep them visible.
- A merge that changes supported runtimes or public behavior gets a conventional-commit type that reaches the changelog.
- Report what was merged, skipped and why.

## Common mistakes

| Mistake | Fix |
|---|---|
| Merging a green major without reading notes | Read notes, check API use |
| Failing matrix job ignored as "old Node" | Raise engines and matrix together |
| Resolving lockfile conflicts by hand | Ask the bot to rebase |
| Update branches pile up | Auto-delete setting plus periodic prune |

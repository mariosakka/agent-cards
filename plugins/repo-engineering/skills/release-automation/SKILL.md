---
name: release-automation
description: Use when setting up, debugging, or changing automated releases from conventional commits: release-please or similar release PRs, tag and changelog creation, publish workflows triggered by a release, first-publish bootstrap, repository permissions for bots, or a release run that failed or published nothing.
---

# Release Automation

Specialization of `repo-foundations` (CI and release reference). **Step 0, before anything else: call the Skill tool with `repo-foundations` (`repo-engineering:repo-foundations` when installed as a plugin) and follow it.** Then run `python <skills-dir>/repo-foundations/scripts/foundations_gate.py <repo>` and do not continue until it passes. Ecosystem skills add registry-specific steps; this skill covers the registry-neutral pipeline.

## Model

1. Conventional commits land on the default branch.
2. A release bot (for example release-please) opens or updates one **release PR** with the version bump and changelog.
3. A **human merges** that PR. Do not auto-merge release PRs unless the owner asked.
4. The merge creates the tag and GitHub release; a separate publish workflow ships the artifact.

## Rules

- **Explicit dispatch.** Events created with the default `GITHUB_TOKEN` (tags, releases, bot PRs) do not trigger other workflows. Have the release workflow dispatch the publish workflow with the tag as an input instead of listening for `release: published`.
- **Bot permissions.** If the run fails with "not permitted to create or approve pull requests", enable the repository setting that lets Actions create PRs, then re-run. It is a repo setting, not a workflow edit; record it in the releasing doc.
- **Publish is idempotent and checks the tag.** Fail if the tag differs from the manifest version; skip versions already published; keep it re-runnable.
- **Verify before publish** with the full verify gate on the tagged commit.
- **Config.** Manifest mode with one config and a manifest file; choose `bump-minor-pre-major` below 1.0. Keep the package name in the config in sync with the real one.
- **Rename or restart.** A tag and version created under an old name still exist. Never reuse them: publish under the next version, and delete only branches (not tags) that belong to the old name.
- **Bootstrap.** Some registries attach trusted publishing only to an existing package, so the first release needs a maintainer to publish once by hand from a real interactive terminal (an agent shell cannot wait for a hardware-key or browser approval). Document it. The agent never enters passwords or one-time codes.
- **Versions only move forward. Guard it in code, not by habit.** (1) The publish script reads the registry's `latest` and refuses to publish a lower version (an equal one is the "already published, skip" case). (2) CI fails a pull request that lowers the version in the root manifest (compare against the base commit). (3) A test pins the release-bot manifest (`.release-please-manifest.json`) to the workspace version. Causes this catches: a stale or rebased branch with an old version line, a hand-edited manifest, a re-dispatched publish for an old tag, a bad conflict resolution (one-line manifests conflict on every release bump: rebuild your edit on top of the new default branch instead of merging both sides).
- **Forcing a version (for example the first `1.0.0`).** Put `Release-As: 1.0.0` in the footer of a commit that reaches the default branch. A squash merge replaces the commit message and can drop the footer, so merge that PR with rebase or a merge commit, then check that the release PR opened with the version you wanted before merging it. Where an auto-merge workflow exists the release PR may merge itself: confirm the publish run, not the PR.
- **Never roll back on purpose either.** Do not `npm unpublish` a version people may have installed, do not move `latest` to an older version, and do not set a release-as lower than the current version. Fix forward with a patch release; deprecate a bad version with `npm deprecate` and a message.
- **One family, one version.** For a multi-package repo, audit the registry, not the manifests (`python <skill-dir>/scripts/registry_audit.py <pkg> <pkg> ... [--expect-version X.Y.Z]` does it: `latest` is the highest stable version, no version was published after a higher one, every package's `latest` and version list match, read straight from the registry with no-cache headers): every package's `latest` equals the tag, and the lists of published versions match across packages. Use `npm view <pkg> dist-tags.latest --prefer-online`: the cached packument lags the real publish by minutes, so one package can look a version behind right after a release. Re-check before treating it as a failed publish; the publish log line `+ <pkg>@<version>` is the proof.
- **Verify the outcome**, not the workflow's green tick: query the registry, install the published artifact in a scratch directory and run it. Registries can take minutes to show a new version; wait, then check again. If `npm view` still shows the old version after the publish log printed `+ <pkg>@<version>`, ask the registry directly without its cache (`curl -s -H 'Cache-Control: no-cache' https://registry.npmjs.org/<scope>%2f<name>/latest`) before suspecting the publish.
- **Provenance and attestations** on when the registry supports them; no long-lived publish tokens in secrets.

## Triage a failed release

| Symptom | Likely cause |
|---|---|
| Release workflow fails creating the PR | Actions PR permission off |
| Release PR exists, publish never ran | Publish not dispatched, or triggered by a token that cannot trigger workflows |
| Publish fails on a tag from before a rename | Old tag, old manifest; cut a new release |
| Publish green but version missing | Registry delay, staged or pending approval; check the registry and its staged queue |
| Second manual publish asks for a code | Non-interactive shell; run in a real terminal |

## Document it

`docs/releasing.md` lists the flow, the one-time setup (done or not), the repository settings involved, and how to verify a release. Update it whenever a step changes, with the date the setup was completed in the changelog or commit, not as stale prose.

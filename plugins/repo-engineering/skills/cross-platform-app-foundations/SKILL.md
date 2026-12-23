---
name: cross-platform-app-foundations
description: Use when creating, reviewing, or extending an application that must run on more than one operating system or form factor (desktop, mobile, web, wearable, TV, CLI plus GUI), in any language or framework: choosing the shared-core and platform-shell split, platform support matrix, per-platform CI, packaging and signing, native capability abstraction, parity and testing, release distribution, handing a test build to someone, or debugging a problem that shows on one platform, device or release build only.
---

# Cross-Platform App Foundations

Specialization of `repo-foundations`. **Step 0, before anything else: call the Skill tool with `repo-foundations` (`repo-engineering:repo-foundations` when installed as a plugin) and follow it.** Then run `python <skills-dir>/repo-foundations/scripts/foundations_gate.py <repo>` and do not continue until it passes. This skill adds only what several target platforms require; it names no framework, so apply each rule with the project's own toolchain.

Before debugging or testing cache, navigation, device, performance or release behavior, read [references/pitfalls.md](references/pitfalls.md). Add a lesson there once it is confirmed.

## Decide first

1. **Support matrix.** A table of platform, minimum OS version, architectures, form factor and support tier (supported, best effort, unsupported). Every other rule below refers to it. Record the reason for each exclusion.
2. **Technology choice.** Write down why the project uses one shared codebase (cross-platform framework, web runtime, shared native core) or several native ones. Record the cost accepted: startup time, binary size, platform look and feel, access to new OS features.
3. **Shared core and platform shells.** Business logic, data model, networking and persistence live in a core with no UI or OS calls. Each platform shell owns UI, lifecycle, permissions, notifications, file access and packaging. The core never imports a shell.

## Boundaries

- **Capability interfaces.** Every OS feature (storage paths, secrets, notifications, file pickers, background work, sharing, deep links, clipboard, camera, location) sits behind an interface the core owns, with one implementation per platform and a fake for tests.
- **No platform checks in the core.** A branch on the current OS inside shared code is a missing capability interface. Allow it only in the shell, and list the exceptions.
- **Paths, text and time.** Use platform APIs for paths and separators, encode text as UTF-8 with explicit line endings, store time in UTC, and format dates, numbers and sorting by locale.
- **Degrade, never crash.** When a capability is missing on a platform, the feature is hidden or replaced by an equivalent, and the support matrix says so.

## Working loop

- **Each change ships its tests and docs** (unit, UI, integration and performance where they apply), and every ad-hoc check worth running is saved as a test. Report which kinds actually ran.
- **Close against the plan.** Re-read the stage or issue and verify every acceptance item before calling it done. Record deferred and dropped ideas so they are not proposed again.
- **While the owner is still describing an idea, discuss it**; build when they ask.
- **Show the result where the owner looks.** Rebuild and install on their device or emulator and confirm the running version.
- **Leave a resumable state** when pausing: device processes stopped, work committed and pushed, and a handoff note any person or agent can continue from. Say what is running, done and left.

## Devices and test builds

- **The owner's data is not test data.** Before anything that can uninstall or clear an app on a physical device (some device-test runners uninstall), back it up or use another device or application ID.
- **Separate dev and production flavors** with their own application ID and data, so a test build installs beside the real one. Smoke-test the production flavor itself.
- **A test build handed to someone** states its version, signer, ABIs, what was not tested, and whether installing it will require removing an existing install. A debug-signed build is never a release: hand one out only as a labelled test build under the dev application ID, and only after telling the owner it is debug-signed (it fails `check_release_artifact.py` by design).

## Parity

- Keep a **feature parity matrix**: feature, platform, status (shipped, planned, not applicable), and the test that proves it. A feature is not done until each supported platform is shipped or marked not applicable with a reason.
- Share design tokens, copy and assets from one source. Platform conventions (navigation, menus, shortcuts, dialogs) follow each platform, not the first one built.
- Accessibility and localization are per platform: screen reader labels, focus order, text scaling, right-to-left layout and input methods are checked on every supported platform.

## Testing

- **Core tests run everywhere**, on every supported OS and architecture in CI, so platform differences in paths, encodings and numerics surface early.
- **Contract tests** run the same suite against every implementation of a capability interface, including the fake.
- **Shell tests per platform:** UI smoke tests or screenshot tests on at least the primary version of each platform, plus install, launch, upgrade and uninstall checks on the packaged artifact, not the development build.
- Real devices and OS versions at the edges of the support matrix are tested before release. Emulators do not replace a device for performance, permissions, sleep and background behavior.
- Report which platforms were tested and which were not. Never claim support from a build that was not run.

## CI and packaging

- **Matrix build** over the support matrix: one job per OS and architecture, caching dependencies, with the same entry command everywhere (for example a single `verify` task).
- **Build once per platform and promote** the artifact from CI to release; do not rebuild at release time.
- **Signing and notarization** keys and certificates live in the CI secret store, never in Git. Document rotation, expiry dates and the owner, and fail the release job when signing is missing instead of falling back to an unsigned build.
- **Reproducibility:** pin toolchain, SDK and runtime versions per platform; commit lockfiles; record the versions in the build output.
- Store submissions (app stores, package managers, installers) have their own review time, metadata and rollback limits: keep the metadata in the repository and the submission checklist in the release docs.

## Releases and updates

- One version number across platforms, with the platform build number kept separate when a store requires it.
- Decide the update path per platform (store, built-in updater, package manager, redeploy for web), including how a broken release is withdrawn or rolled back.
- **Data migrations** are versioned, tested forward from every supported older version, and safe to run twice. Check that downgrade either works or is blocked with a clear message.
- Crash and diagnostic reporting works on every platform with the same redaction rules, and a user can export their data.

## Checks

```sh
python <skill-dir>/scripts/check_app_repo.py <repo> --forbid "<personal-data glob>"   # tracked keys, non-executable scripts
python <skill-dir>/scripts/check_release_artifact.py <app.apk> --sha256 <cert digest>   # unsigned, debug or wrong signer (Android)
```

Run the first in CI and the pre-push hook, the second in the release job before anything is published.

## Done checklist

- [ ] support matrix and technology rationale recorded
- [ ] core has no UI or OS imports; capability interfaces with fakes and contract tests
- [ ] parity matrix current; accessibility and localization checked per platform
- [ ] CI builds and tests every supported OS and architecture
- [ ] packaged artifacts tested for install, launch, upgrade and uninstall
- [ ] signing in CI secrets; release fails when signing is missing
- [ ] both checks above pass
- [ ] update and rollback path per platform; migrations tested from older versions

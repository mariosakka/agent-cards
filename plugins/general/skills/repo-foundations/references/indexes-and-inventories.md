# Indexes And Inventories

Use indexes to make important repository knowledge easy to discover and keep
lists from becoming stale. Create them where they reduce repeated searching or
coordination; do not create an index for every directory or duplicate an
existing source of truth.

## Useful Indexes

Select the indexes that fit the repository:

- Features/modules: purpose, owner or boundary, entry points, dependencies, and
  links to the canonical design or implementation docs.
- Tests: test layers/suites, how to run them, and the behavior or risk each
  suite protects.
- Documentation and decisions: current operational docs and accepted decisions;
  distinguish current guidance from historical records.
- APIs/contracts: canonical schemas, generated clients, compatibility policy,
  and publication location.
- Developer tools and workflows: purpose, prerequisites, invocation, CI job,
  and relevant hook.
- Known issues: impact, severity, state, owner, workaround, and next review.
- Performance/optimizations: candidate or completed change, baseline, measured
  result, evidence, trade-offs, and recheck trigger.
- Agent instructions: supported files, line limits, precedence, and canonical
  links to detailed rules.

Keep each topic's detailed records in one canonical location and make indexes
link to them. Prefer generating indexes from structured metadata or discovery
commands. If an index is maintained by hand, identify who updates it and add a
deterministic consistency check when practical.

## Test Index Consistency

When a repository keeps a test index, verify it against actual test discovery
in both directions:

- Every discovered test file or named suite is represented by the index.
- Every indexed test entry resolves to an existing test file or an explicitly
  documented suite/group; stale paths and removed suites fail the check.
- Adding, renaming, changing the organization of, or removing tests updates the
  index when needed. Editing the index also runs the check against current test
  discovery.

Run this drift check in CI. Add its fast form to pre-push where practical, and
ensure both test-tree changes and index changes trigger it. Generated indexes
should be regenerated in CI and compared with the committed result. Keep actual
test behavior and assertions in the test suite; an index is navigation and
coverage metadata, not a substitute for tests.

Do not impose a separate manually maintained test index on a small project if
test discovery and clear directory names already provide sufficient navigation.
If test coverage is instead recorded in a test strategy or feature matrix,
apply the same reciprocal drift principle to that canonical artifact.

`foundations_audit.py` reports heuristic signals for recognized test-index
filenames and drift-check references in CI/pre-push. This detects missing
wiring candidates; it does not execute or prove the repository's set-equality
check, which remains the project's responsibility.

## Typed Layout For Docs And Scripts

Once a repository has more than a handful of docs or scripts, stop adding loose
files at the root of `docs/` and `scripts/`.

- `docs/` keeps one entry point (`docs/index.md` or `docs/README.md`) and groups
  documents into typed folders such as `architecture/`, `guides/`, `reference/`,
  `operations/`, `decisions/`, each with a `README.md` indexing its siblings.
- `scripts/` groups tools by purpose (`checks/`, `hooks/`, `release/`, or domain
  folders) with no loose scripts at its root.
- Small repositories may stay flat; the audit only warns past five loose files.

## Docs-And-Indexes Check

Generalize the test-index drift check into one automated gate (for example
`docs:check`), run in CI and pre-push and unit-tested against temporary fixture
repositories. Include the invariants that apply:

1. **Folder hygiene:** no loose files under `docs/` (except the entry index) or
   `scripts/`.
2. **Index completeness:** each category `README.md` lists every sibling doc;
   the master index links all docs, category indexes, and codebase READMEs.
3. **Link integrity:** every local relative Markdown link in the docs tree and
   root docs resolves inside the repository, not only links in agent files.
4. **Developer-tools sync:** every task-runner script/target and runnable script
   is documented in the canonical tools index.
5. **Code-to-doc sync (both directions):** inventories of feature modules,
   shared UI components, extension points, public API surfaces, and generated
   artifacts match the source tree. Generated docs or agent artifacts are
   regenerated and compared with the committed result.
6. **Known-issues integrity:** IDs in the register are unique, and every ID
   reference in source and docs resolves to a register entry.
7. **Large doc trees (optional):** a link rewriter run on doc moves, and an
   overlap check that flags near-duplicate documents.

`python <skill-dir>/scripts/docs_check.py <repo>` implements invariants 1-4 and
6; copy it into the project (for example `scripts/checks/`) and add the
project-specific inventories (5) and optional tooling (7) beside it. Add each
invariant only when its index exists. The audit reports loose files,
the gate's CI/pre-push wiring, and known-issues check wiring as heuristics; it
does not run the gate.


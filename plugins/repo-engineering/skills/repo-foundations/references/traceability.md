# Traceability

Anyone should be able to start from a feature and find the issue that asked for
it, the person assigned, the pull request and the commits, or start from a commit
and go back the same way. The rule applies to every repository, including one with
a single maintainer: the record is for whoever reads the history later.

## The rule

1. Every piece of work starts as an issue with at least one assignee. The issue is
   the feature, fix or chore; its title says what and its text says why.
2. Every pull request has an assignee and names its issue in the description:
   `Closes #12` when it finishes the issue, `Refs #12` when it is one part of it.
3. A commit pushed without a pull request names the issue in its message the same
   way.
4. Work that truly needs no issue (a typo, a generated file) says so with
   `Issue-Not-Required: <reason>` in the same place. Bots are exempt.

Record facts, never guesses. When tracing old work, do not link an issue or assign
a person because it looks likely; list the gap and ask.

## Doing it on GitHub

```bash
gh issue create --title "Export results as CSV" --body "<why>" --assignee @me
gh issue develop 12 --checkout            # branch linked to the issue
gh pr create --assignee @me --title "feat: export results as CSV" --body "Closes #12"
```

Put `Closes #` in the pull request template as a reminder. An empty one does not
count as a link, so the check still fails until it is filled in.

## Checking it

`python <skill-dir>/scripts/trace_work.py` needs only Python and `gh`. Copy it into
the project as `scripts/trace_work.py`.

- `trace_work.py pr 34` fails when the pull request has no assignee or issue, or
  when a linked issue is missing or has no assignee.
- `trace_work.py log v1.2.0..HEAD` prints one table row per issue with its
  assignees, pull requests and commits. `--out FILE` saves the table and `--check`
  fails on any commit that cannot be traced. The same facts always give the same
  table, so it can go into release notes.

Make the first one a required check:

```yaml
name: traceability
on:
  pull_request:
    types: [opened, edited, reopened, synchronize, assigned, unassigned]
permissions:
  contents: read
  issues: read
  pull-requests: read
jobs:
  trace:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@<full commit SHA>
        with:
          ref: ${{ github.event.pull_request.base.sha }}  # the trusted copy of the script
      - run: python3 scripts/trace_work.py pr ${{ github.event.pull_request.number }} --repo ${{ github.repository }}
        env:
          GH_TOKEN: ${{ github.token }}
```

The pull request that adds the script fails this check once, because the base does
not have the script yet. Assigning an issue does not start the workflow, so re-run
it afterwards. When adopting the rule in an existing repository, start `log --check`
at the commit that introduced it instead of rewriting history.

## Other hosts and trackers

Links to keys such as `PROJ-7` are recognised too. Where the facts are not on
GitHub, export them from the host or tracker and pass `--data facts.json`; the
rules and the table stay the same.

```json
{
  "prs": {
    "34": {"title": "Export results", "body": "Closes PROJ-7", "bot": false,
           "assignees": ["ana"], "issues": [], "commits": ["<sha>"]}
  },
  "issues": {"PROJ-7": {"title": "Export results as CSV", "assignees": ["ana"]}}
}
```

`issues` in a pull request holds links the host stores outside the description, and
`commits` the full or shortened ids it put on the default branch.

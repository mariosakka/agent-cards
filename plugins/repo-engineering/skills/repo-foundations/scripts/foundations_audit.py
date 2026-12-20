#!/usr/bin/env python3
"""Check observable repository-foundation signals; heuristic, not a quality proof."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


SECURITY_FILES = ("security.md", ".github/security.md", "docs/security.md")
CODEOWNERS_FILES = ("codeowners", ".github/codeowners", "docs/codeowners")
CI_FILES = (".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile", ".circleci/config.yml")
TEST_FILE = re.compile(r"(?:^test_.*|.*_test\.[^.]+|.*\.test\.[^.]+)$", re.IGNORECASE)
TEST_COMMAND = re.compile(
    r"\b(pytest|unittest|vitest|jest|cargo\s+test|go\s+test|gradle\s+test|"
    r"flutter\s+test|bun\s+test|npm\s+test|pnpm\s+test|yarn\s+test|dotnet\s+test|"
    r"mvn\s+test|make\s+test|scripts/run_tests\.sh)\b",
    re.IGNORECASE,
)
TEST_LAYERS = {
    "drift/contract": re.compile(r"\b(drift|contract|schema)\b", re.IGNORECASE),
    "unit": re.compile(r"\bunit\b", re.IGNORECASE),
    "integration": re.compile(r"\bintegration\b", re.IGNORECASE),
    "UI/component/accessibility": re.compile(r"\b(ui|component|accessibility|widget)\b", re.IGNORECASE),
    "end-to-end/smoke": re.compile(r"\b(e2e|smoke|acceptance)\b|end.to.end", re.IGNORECASE),
    "performance/load": re.compile(r"\b(performance|load|stress|benchmark)\b", re.IGNORECASE),
    "security/data integrity": re.compile(r"\b(security|privacy|backup|restore|migration)\b|data integrity", re.IGNORECASE),
    "domain-specific": re.compile(r"domain[- ]specific|other risk", re.IGNORECASE),
}
TEST_PLAN_HEADING = re.compile(r"^#{1,6}\s+.*\b(test|testing)\b.*\b(strategy|layers|coverage|matrix|plan)\b", re.IGNORECASE)
TEST_DECISION = re.compile(r"\bcovered\b|\bN/A\b|not applicable", re.IGNORECASE)
GUARD_SCRIPT = re.compile(
    r"(?:^|/)(?:scripts|tools)/(?:[\w-]+/)*check[_-][\w-]*(?:sync|updated|lifecycle)[\w-]*\.(?:py|sh|ps1|ts|js|mjs)$",
    re.IGNORECASE,
)
SECRET_SCANNER = re.compile(r"gitleaks|trufflehog|detect-secrets|git-secrets|secretlint", re.IGNORECASE)
LOCALIZATION_PATH = re.compile(
    r"(^|/)(l10n|locales?|translations?|i18n)(/|$)|(^|/)(messages|app)_[a-z]{2,3}(?:[-_][a-z]{2})?\.",
    re.IGNORECASE,
)
LOCALIZATION_CHECK = re.compile(
    r"gen-l10n|i18next|gettext|localiz|l10n|i18n|arb.*check|check.*arb|translation.*check",
    re.IGNORECASE,
)
TEST_INDEX_PATH = re.compile(
    r"(^|/)(?:test[-_]?index|tests?/index|testing[-_](?:index|inventory))\.(?:md|json|ya?ml|toml)$",
    re.IGNORECASE,
)
TEST_INDEX_CHECK = re.compile(
    r"check[_-]test[_-]?(?:index|inventory)|test[_-]?(?:index|inventory)[_-]?(?:check|sync|drift)",
    re.IGNORECASE,
)
AGENT_INSTRUCTION_NAMES = {"agents.md", "claude.md"}
AGENT_INSTRUCTION_CHECK = re.compile(r"check_agent_instructions\.py", re.IGNORECASE)
VALIDATOR_ENTRY_POINT = re.compile(
    r"^scripts/(?:(?:checks|hooks)/)?(?:validate\.(?:sh|ps1)|verify\.(?:py|sh|ps1|ts|js|mjs)|"
    r"check-docs\.(?:py|ts|js|mjs)|pre-push\.(?:py|ts|js|mjs))$",
    re.IGNORECASE,
)
# A hook or workflow that calls a task-runner entry point instead of the check itself.
TASK_ENTRY = re.compile(r"\bdocs:check\b|\bverify(?::pr)?\b|\bcheck-docs\b", re.IGNORECASE)
DOCS_CHECK = re.compile(r"docs:check|check[-_]docs|docs[-_]check|index[-_]freshness", re.IGNORECASE)
KNOWN_ISSUES_CHECK = re.compile(
    r"check[-_]known[-_]issues|known[-_]issues[-_]?(?:check|drift|refs)|dangling[-_ ]?ki|KI-\\d|\bKI-NNN\b",
    re.IGNORECASE,
)
SLICE_OWNERSHIP_CHECK = re.compile(r"check[-_]slice[-_]ownership|slice[-_]ownership|worktree[-_ ]guard", re.IGNORECASE)
WORKTREE_WORKFLOW = re.compile(r"git\s+worktree|worktree[:\s-]+(?:new|sync|verify|clean)", re.IGNORECASE)
LOOSE_LIMIT = 5  # a handful of flat docs/scripts is fine; beyond it, group into typed folders
IGNORED_DIRS = {".git", ".venv", "venv", "node_modules", "build", "dist", "__pycache__"}


def test_strategy_status(repo, relative):
    sections = []
    doc_names = [name for name in relative if name.lower() == "readme.md"
                 or (name.lower().endswith(".md") and any(term in name.lower()
                     for term in ("test", "quality", "development", "contribut")))]
    for name in doc_names:
        lines = relative[name].read_text(encoding="utf-8", errors="ignore").splitlines()
        active_level = None
        for line in lines:
            heading = re.match(r"^(#{1,6})\s+", line)
            if heading:
                level = len(heading.group(1))
                if active_level is not None and level <= active_level:
                    active_level = None
                if TEST_PLAN_HEADING.search(line):
                    active_level = level
                    continue
            if active_level is not None:
                sections.append(line)

    statuses = {}
    for label, pattern in TEST_LAYERS.items():
        status = "WARN"
        for line in sections:
            if not pattern.search(line) or not TEST_DECISION.search(line):
                continue
            if re.search(r"\bN/A\b|not applicable", line, re.IGNORECASE):
                if re.search(r"(?:N/A|not applicable)\s*[:\-]\s*\S.+", line, re.IGNORECASE):
                    status = "PASS"
                    break
            elif re.search(r"\bcovered\b", line, re.IGNORECASE):
                for reference in re.findall(r"`([^`]+)`", line):
                    candidate = Path(reference.rstrip("/"))
                    if (repo / candidate).exists():
                        status = "PASS"
                        break
                if status == "PASS":
                    break
        statuses[label] = status
    return statuses


def non_executable_scripts(repo):
    """Tracked files that start with a shebang but are not mode 100755."""
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-files", "-s"], capture_output=True,
                             text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    bad = []
    for line in out.splitlines():
        meta, _, name = line.partition("	")
        if meta.split()[0] != "100644":
            continue
        try:
            with open(Path(repo) / name, "rb") as handle:
                if handle.read(2) == b"#!":
                    bad.append(name)
        except OSError:
            continue
    return bad


AGENT_WORKSPACE_PREFIXES = (
    ".superpowers/", "docs/superpowers/", ".claude/", ".codex/", ".gemini/",
    ".cursor/", ".windsurf/",
)


def tracked_agent_workspace_files(repo):
    """Tracked files inside agent/tool working folders (never commit these)."""
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True,
                             text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [name for name in out.splitlines() if name.startswith(AGENT_WORKSPACE_PREFIXES)]


def ignores_agent_workspaces(repo):
    """True when .gitignore names the superpowers folders and .claude/."""
    path = Path(repo) / ".gitignore"
    if not path.is_file():
        return False
    lines = {line.strip().lstrip("/") for line in path.read_text(encoding="utf-8", errors="ignore").splitlines()}
    return {".superpowers/", ".claude/"} <= lines and "docs/superpowers/" in lines


def check_is_wired(trigger_paths, check_pattern, relative):
    trigger_texts = [path.read_text(encoding="utf-8", errors="ignore") for path in trigger_paths]
    if any(check_pattern.search(text) for text in trigger_texts):
        return True
    for name, path in relative.items():
        if not VALIDATOR_ENTRY_POINT.search(name):
            continue
        if not (any(name in text for text in trigger_texts)
                or any(TASK_ENTRY.search(text) for text in trigger_texts)):
            continue
        if check_pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
            return True
    return False


def loose_entries(relative):
    """Docs (.md) and scripts sitting directly under docs/ or scripts/, minus the index files."""
    docs = [n for n in relative if n.count("/") == 1 and n.startswith("docs/") and n.lower().endswith(".md")
            and Path(n).name.lower() not in {"index.md", "readme.md"}]
    scripts = [n for n in relative if n.count("/") == 1 and n.startswith("scripts/")
               and Path(n).name.lower() not in {"readme.md", "readme"}]
    return docs, scripts


def worktree_workflow_documented(relative):
    for name, path in relative.items():
        if "worktree" in Path(name).name.lower() and name.startswith(("scripts/", "tools/")):
            return True
        if name.lower().endswith(".md") and (name.startswith("docs/") or "/" not in name):
            if WORKTREE_WORKFLOW.search(path.read_text(encoding="utf-8", errors="ignore")):
                return True
    return False


def audit_repo(repo):
    repo = Path(repo).resolve()
    files = []
    for root, directories, names in os.walk(repo):
        directories[:] = [name for name in directories if name not in IGNORED_DIRS]
        files.extend(Path(root) / name for name in names)
    relative = {path.relative_to(repo).as_posix(): path for path in files}
    workflows = [path for name, path in relative.items() if name.startswith(".github/workflows/")]
    ci_files = workflows + [relative[name] for name in CI_FILES if name in relative]
    tests = [name for name in relative if any(part.lower() in {"test", "tests"} for part in Path(name).parts)
             or TEST_FILE.match(Path(name).name)]
    readme = next((path for name, path in relative.items() if Path(name).name.lower() == "readme.md"), None)
    dev_docs = any(
        name.lower() in {"contributing.md", "docs/development.md", "docs/dev.md"}
        or name.lower().startswith("docs/dev/")
        for name in relative
    )
    if readme:
        readme_text = readme.read_text(encoding="utf-8", errors="ignore").lower()
        dev_docs |= "test" in readme_text and any(term in readme_text for term in ("development", "ci", "contribut"))
    ci_mentions_tests = any(TEST_COMMAND.search(path.read_text(encoding="utf-8", errors="ignore")) for path in ci_files)
    ci_secret_scan = any(SECRET_SCANNER.search(path.read_text(encoding="utf-8", errors="ignore"))
                         for path in ci_files)
    hooks = any(name.startswith((".githooks/", ".husky/")) for name in relative)
    pre_push_hooks = [path for name, path in relative.items()
                      if name in {".githooks/pre-push", ".husky/pre-push"}]
    hook_secret_scan = any(SECRET_SCANNER.search(path.read_text(encoding="utf-8", errors="ignore"))
                           for path in pre_push_hooks)
    has_localization_catalogs = any(LOCALIZATION_PATH.search(name) for name in relative)
    ci_localization_check = any(
        LOCALIZATION_CHECK.search(path.read_text(encoding="utf-8", errors="ignore"))
        for path in ci_files
    )
    hook_localization_check = any(
        LOCALIZATION_CHECK.search(path.read_text(encoding="utf-8", errors="ignore"))
        for path in pre_push_hooks
    )
    has_test_index = any(TEST_INDEX_PATH.search(name) for name in relative)
    ci_test_index_check = any(
        TEST_INDEX_CHECK.search(path.read_text(encoding="utf-8", errors="ignore"))
        for path in ci_files
    )
    hook_test_index_check = any(
        TEST_INDEX_CHECK.search(path.read_text(encoding="utf-8", errors="ignore"))
        for path in pre_push_hooks
    )
    agent_instruction_files = [
        path for name, path in relative.items()
        if Path(name).name.lower() in AGENT_INSTRUCTION_NAMES
    ]
    agent_instruction_roots = {name.lower() for name in relative if "/" not in name}
    has_both_agent_files = {"agents.md", "claude.md"} <= agent_instruction_roots
    ci_agent_instruction_check = check_is_wired(ci_files, AGENT_INSTRUCTION_CHECK, relative)
    hook_agent_instruction_check = check_is_wired(pre_push_hooks, AGENT_INSTRUCTION_CHECK, relative)
    all_ci_and_hooks = [path for path in ci_files]
    all_ci_and_hooks.extend(path for name, path in relative.items()
                            if name.startswith((".githooks/", ".husky/")))
    guard_files = [path for name, path in relative.items() if GUARD_SCRIPT.search(name)]
    texts = [path.read_text(encoding="utf-8", errors="ignore") for path in all_ci_and_hooks]
    if any(TASK_ENTRY.search(text) for text in texts):  # CI/hooks delegate to a verify/docs-check runner
        texts += [path.read_text(encoding="utf-8", errors="ignore")
                  for name, path in relative.items() if VALIDATOR_ENTRY_POINT.search(name)]
    has_docs_guard = any(re.search(r"docs?[_ -]?sync|check_docs_sync", text, re.IGNORECASE)
                         or any(guard.name in text for guard in guard_files) for text in texts)
    sync_wired = any(
        "test" in guard.read_text(encoding="utf-8", errors="ignore").lower()
        and any(guard.name in text for text in texts)
        for guard in guard_files
    )

    loose_docs, loose_scripts = loose_entries(relative)
    has_docs_index = "docs/index.md" in relative or "docs/README.md" in relative
    docs_check_wired = (check_is_wired(ci_files, DOCS_CHECK, relative)
                        and check_is_wired(pre_push_hooks, DOCS_CHECK, relative))
    known_issues = any("known-issues" in name.lower() or "known_issues" in name.lower() for name in relative)
    ki_check_wired = (check_is_wired(ci_files, KNOWN_ISSUES_CHECK, relative)
                      or check_is_wired(pre_push_hooks, KNOWN_ISSUES_CHECK, relative)
                      or any(KNOWN_ISSUES_CHECK.search(path.read_text(encoding="utf-8", errors="ignore"))
                             for name, path in relative.items() if VALIDATOR_ENTRY_POINT.search(name)))
    has_worktrees = worktree_workflow_documented(relative)
    slice_check = any(SLICE_OWNERSHIP_CHECK.search(name) for name in relative) or any(
        SLICE_OWNERSHIP_CHECK.search(text) for text in texts)

    checks = [
        ("README", any(Path(name).name.lower() == "readme.md" for name in relative), True),
        ("SECURITY.md (root, .github/ or docs/)", any(name.lower() in SECURITY_FILES for name in relative), True),
        ("CODEOWNERS (root, .github/ or docs/)", any(name.lower() in CODEOWNERS_FILES for name in relative), True),
        ("ignore rules", ".gitignore" in relative, True),
        ("agent/tool folders ignored in .gitignore", ignores_agent_workspaces(repo), True),
        ("no agent/tool folders tracked", not tracked_agent_workspace_files(repo), True),
        ("CI workflow", bool(ci_files), True),
        ("test files", bool(tests), True),
        ("CI runs tests (heuristic)", bool(ci_files) and ci_mentions_tests, True),
        ("secret scanning in CI", ci_secret_scan, True),
        ("secret scanning in pre-push hook", hook_secret_scan, True),
        ("localization catalogs detected (heuristic)", has_localization_catalogs, False),
        ("localization check in CI (heuristic)", ci_localization_check, has_localization_catalogs),
        ("localization check in pre-push hook (heuristic)", hook_localization_check, has_localization_catalogs),
        ("test index detected (heuristic)", has_test_index, False),
        ("test-index drift check in CI (heuristic)", ci_test_index_check, has_test_index),
        ("test-index drift check in pre-push hook (heuristic)", hook_test_index_check, has_test_index),
        ("agent instruction files detected (heuristic)", bool(agent_instruction_files), False),
        ("root AGENTS.md and CLAUDE.md both present", has_both_agent_files, True),
        ("agent instruction validator in CI (heuristic)", ci_agent_instruction_check,
         bool(agent_instruction_files)),
        ("agent instruction validator in pre-push (heuristic)", hook_agent_instruction_check,
         bool(agent_instruction_files)),
        ("developer/test guidance", dev_docs, True),
        ("source/test change guard", bool(sync_wired), True),
        ("local hook implementation present", hooks, False),
        ("docs/test synchronization guard", has_docs_guard, False),
        ("release automation", any("release" in name.lower() for name in relative
                                    if name.startswith((".github/workflows/", ".gitlab/"))), False),
        ("tracked scripts are executable", not non_executable_scripts(repo), False),
        ("known-issues tracking", known_issues, False),
        ("known-issues dangling-ID check wired (heuristic)", ki_check_wired, known_issues),
        (f"no more than {LOOSE_LIMIT} loose docs directly under docs/", len(loose_docs) <= LOOSE_LIMIT, True),
        (f"no more than {LOOSE_LIMIT} loose scripts directly under scripts/", len(loose_scripts) <= LOOSE_LIMIT, True),
        ("docs/index-freshness gate in CI and pre-push (heuristic)", docs_check_wired, has_docs_index),
        ("slice-ownership guard for documented worktree workflow (heuristic)", slice_check, has_worktrees),
    ]
    checks.extend((f"test strategy: {layer}", status == "PASS", True)
                  for layer, status in test_strategy_status(repo, relative).items())
    return [(name, "PASS" if passed else ("WARN" if required else "INFO"), required)
            for name, passed, required in checks]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="repository directory to inspect")
    args = parser.parse_args()
    repo = Path(args.repo)
    if not repo.is_dir():
        parser.error(f"not a directory: {repo}")
    checks = audit_repo(repo)
    for name, result, _required in checks:
        print(f"{result:4} {name}")
    missing_required = [name for name, result, required in checks if required and result != "PASS"]
    print("Heuristic audit only; review architecture, security, and project-specific risks manually.")
    return 1 if missing_required else 0


if __name__ == "__main__":
    sys.exit(main())

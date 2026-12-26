"""Structure checks that apply to every skill (frontmatter, referenced paths, script syntax)."""
import ast
import json
import py_compile
import re
import subprocess
from pathlib import Path

import pytest

from conftest import BASH, skill_dirs  # noqa: F401  (root conftest, importable as a plain module)

SKILLS = skill_dirs()
IDS = [f"{d.parent.parent.name}/{d.name}" for d in SKILLS]


def frontmatter(skill_md):
    text = skill_md.read_text(encoding="utf-8").replace("\r\n", "\n").lstrip("﻿")
    assert text.startswith("---\n"), "SKILL.md must open with a --- frontmatter block"
    body = text[4:]
    assert "\n---" in body, "frontmatter is not closed"
    return body.split("\n---", 1)[0]


def field(fm, key):
    m = re.search(rf"^{key}:[ \t]*(.*(?:\n[ \t]+.*)*)", fm, re.M)
    return None if not m else re.sub(r"\s+", " ", m.group(1)).strip().strip("\"'")


@pytest.mark.parametrize("skill", SKILLS, ids=IDS)
def test_frontmatter_name_matches_folder_and_description_present(skill):
    fm = frontmatter(skill / "SKILL.md")
    assert field(fm, "name") == skill.name
    desc = field(fm, "description")
    assert desc and desc not in (">", "|", ">-", "|-"), "description is empty"


REF_RE = re.compile(r"(?<![\w~./<>-])((?:scripts|references|config)/[\w./-]+)")


@pytest.mark.parametrize("skill", SKILLS, ids=IDS)
def test_relative_paths_in_skill_md_exist(skill):
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    missing = []
    for ref in set(REF_RE.findall(text)):
        ref = ref.rstrip(".,:;)")
        if "*" in ref or not re.search(r"\.\w+$", ref):
            continue  # globs and directories
        if not (skill / ref).exists():
            missing.append(ref)
    assert not missing, f"SKILL.md mentions files that do not exist: {sorted(missing)}"


def scripts(skill):
    files = [p for p in skill.rglob("*") if p.is_file() and "tests" not in p.relative_to(skill).parts
             and "__pycache__" not in p.parts]
    return [p for p in files if p.suffix in (".sh", ".py") or p.parent == skill and not p.suffix and p.name != "LICENSE"
            and p.read_text(encoding="utf-8", errors="ignore").startswith("#!")]


@pytest.mark.parametrize("skill", SKILLS, ids=IDS)
def test_scripts_have_valid_syntax_and_lf_endings(skill, tmp_path):
    for script in scripts(skill):
        raw = script.read_bytes()
        if script.suffix == ".sh":
            assert b"\r" not in raw, f"{script.name}: CRLF line endings"
            if BASH:
                r = subprocess.run([BASH, "-n", script.as_posix()], capture_output=True, text=True)
                assert r.returncode == 0, f"{script.name}: {r.stderr}"
        elif script.suffix == ".py":
            py_compile.compile(str(script), cfile=str(tmp_path / "x.pyc"), doraise=True)
        else:  # extension-less executable with a shebang
            if b"python" in raw.splitlines()[0]:
                ast.parse(raw.decode("utf-8"))
            elif BASH:
                r = subprocess.run([BASH, "-n", script.as_posix()], capture_output=True, text=True)
                assert r.returncode == 0, f"{script.name}: {r.stderr}"


def test_every_skill_found():
    assert len(SKILLS) >= 7


def test_course_lab_workflow_skill_requires_lab_update_hook_with_bypass():
    skill = next(skill for skill in SKILLS if skill.name == "course-lab-workflow")
    text = (skill / "SKILL.md").read_text(encoding="utf-8").lower()
    assert "git hook" in text
    assert "lab index" in text
    assert "shared environment" in text
    assert "documented bypass" in text


def test_course_lab_workflow_requires_indexed_reusable_tools_and_automation():
    skill = next(skill for skill in SKILLS if skill.name == "course-lab-workflow")
    text = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    assert "small, reusable set of tools" in text
    assert "purpose, prerequisites, and exact invocation" in text
    assert "actively look for repeated manual updates" in text
    assert "do not create placeholder tools" in text


def test_repo_foundations_requires_indexed_reusable_tools_and_automation():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    text = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    quality = " ".join(
        (skill / "references" / "architecture-and-quality.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "canonical developer-tool index" in text
    assert "automate repeated tasks" in text
    assert "canonical developer-tool index" in quality
    assert "avoid duplicate wrappers and placeholder tools" in quality


def test_repo_foundations_requires_useful_indexes_and_test_index_drift_checks():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    indexes = " ".join(
        (skill / "references" / "indexes-and-inventories.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "features/modules" in indexes
    assert "performance/optimizations" in indexes
    assert "every discovered test" in indexes
    assert "every indexed test entry resolves" in indexes
    assert "both directions" in indexes
    assert "editing the index also runs the check" in indexes
    assert "two-way drift check" in pipelines


def test_repo_foundations_keeps_agent_instruction_files_short_and_grouped():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    instructions = " ".join(
        (skill / "references" / "agent-instructions.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "at or below 300 lines" in instructions
    assert "group guidance by a few stable categories" in instructions
    assert "remove repeated rules and conflicting copies" in instructions
    assert "deterministic checker for the line ceiling and local links" in instructions
    assert "run it in ci and pre-push" in instructions


def test_repo_foundations_requires_staged_parallelizable_roadmaps():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    body = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    roadmap = " ".join(
        (skill / "references" / "roadmaps.md").read_text(encoding="utf-8").lower().split()
    )
    assert "parallelizable tasks" in body
    assert "split work into ordered stages" in roadmap
    assert "mark tasks that can run in parallel" in roadmap
    assert "owned boundary" in roadmap
    assert "acceptance criteria" in roadmap
    assert "do not infer completion from agent reports" in roadmap


def test_repo_foundations_covers_environment_automation_and_issue_intake():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    operations = " ".join(
        (skill / "references" / "operations-and-hygiene.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "docker compose" in operations
    assert "scripts or task-runner commands" in operations
    assert "canonical developer-tool index" in operations
    assert "seed data" in operations
    assert "never seed production automatically" in operations
    assert "github app" in operations
    assert "idempotency key" in operations
    assert "deduplicate on the server" in operations
    assert "redaction" in operations
    assert "dependabot" in pipelines
    assert "auto-merge" in pipelines
    assert "build once and promote" in pipelines


def test_repo_foundations_requires_measured_network_and_cache_efficiency():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    quality = " ".join(
        (skill / "references" / "architecture-and-quality.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "request counts, payload sizes" in quality
    assert "batch related lookups" in quality
    assert "deduplicate identical in-flight work" in quality
    assert "cache policy per data type" in quality
    assert "freshness/ttl, invalidation" in quality
    assert "request and performance budgets" in quality
    assert "maintained request/performance ledger" in quality
    assert "measured savings" in quality
    assert "older or lowest-supported device" in quality
    assert "tested commit/build" in pipelines


def test_repo_foundations_requires_enforced_indexes_and_a_reasoned_search_choice():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    quality = " ".join(
        (skill / "references" / "architecture-and-quality.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    body = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    assert "foreign key without a supporting index" in quality
    assert "query plan" in quality
    assert "production-like row counts" in quality
    assert "every index costs writes and storage" in quality
    assert "start with the search features of the existing database" in quality
    assert "expected results" in quality
    assert "model name and version" in quality
    assert "same tenant and permission filter" in quality
    assert "cite the source record" in quality
    assert "data access and search" in body


def test_repo_foundations_requires_secret_scanning_in_ci_and_pre_push():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    body = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "require gitleaks or an equivalent in ci and the installed pre-push hook" in body
    assert "scheduled full-history scan" in pipelines
    assert "must fail with installation instructions" in pipelines


def test_repo_foundations_requires_localized_parameterized_ui_text_and_enforcement_matrix():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    quality = " ".join(
        (skill / "references" / "architecture-and-quality.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    body = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    assert "canonical localization catalogs" in quality
    assert "named catalog parameters" in quality
    assert "plural/select rules" in quality
    assert "placeholder mismatches" in pipelines
    assert "hard-coded-visible-string lint" in pipelines
    assert "map each applicable rule" in body
    assert "ci remains authoritative" in body


def test_current_repo_runs_pinned_gitleaks_in_ci_and_pre_push():
    workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "validate.yml")
    scheduled_workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "secret-scan.yml")
    hook = (Path(__file__).resolve().parents[1] / ".githooks" / "pre-push")
    workflow_text = workflow.read_text(encoding="utf-8").lower()
    scheduled_text = scheduled_workflow.read_text(encoding="utf-8").lower()
    hook_text = hook.read_text(encoding="utf-8").lower()
    assert "pull_request:" in workflow_text
    assert re.search(r"gitleaks/gitleaks-action@[0-9a-f]{40}", workflow_text)
    assert "gitleaks_version: 8.30.1" in workflow_text
    assert "github_token: ${{ github.token }}" in workflow_text
    assert "pull-requests: read" in workflow_text
    assert "schedule:" in scheduled_text
    assert "gitleaks git" in hook_text
    assert "command -v gitleaks" in hook_text


def test_current_repo_checks_agent_instruction_length_and_links_in_ci_and_pre_push():
    root = Path(__file__).resolve().parents[1]
    script_path = "plugins/repo-engineering/skills/repo-foundations/scripts/check_agent_instructions.py"
    checker = root / script_path
    bash_validation = (root / "scripts" / "validate.sh").read_text(encoding="utf-8")
    powershell_validation = (root / "scripts" / "validate.ps1").read_text(encoding="utf-8")
    hook = (root / ".githooks" / "pre-push").read_text(encoding="utf-8")
    workflow = (root / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    assert checker.is_file()
    assert "check_agent_instructions.py" in bash_validation
    assert "check_agent_instructions.py" in powershell_validation
    assert "check_agent_instructions.py" in hook
    assert "bash scripts/validate.sh" in workflow
    assert "scripts/validate.ps1" in workflow


def test_current_repo_configures_weekly_dependabot_for_manifests_and_actions():
    root = Path(__file__).resolve().parents[1]
    config = (root / ".github" / "dependabot.yml").read_text(encoding="utf-8").lower()
    readme = (root / "README.md").read_text(encoding="utf-8").lower()
    assert "package-ecosystem: github-actions" in config
    assert "package-ecosystem: pip" in config
    assert config.count("interval: weekly") == 2
    assert config.count("update-types:") == 2
    assert "major updates remain separate for review" in readme


def test_dependabot_auto_merge_uses_read_only_metadata_and_exact_head_gate():
    root = Path(__file__).resolve().parents[1]
    metadata = (root / ".github" / "workflows" / "dependabot-metadata.yml").read_text(encoding="utf-8").lower()
    merge = (root / ".github" / "workflows" / "dependabot-automerge.yml").read_text(encoding="utf-8").lower()
    validate = (root / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8").lower()
    assert "  pull_request:" in metadata
    assert "  pull_request_target:" not in metadata
    assert "contents: read" in metadata
    assert "pull-requests: read" in metadata
    assert "actions/checkout" not in metadata
    assert re.search(r"dependabot/fetch-metadata@[0-9a-f]{40}", metadata)
    assert "workflow_run:" in merge
    assert "workflow_run.head_repository.full_name == github.repository" in merge
    assert "actions/download-artifact@" in merge
    assert "version-update:semver-patch" in merge
    assert "version-update:semver-minor" in merge
    assert "gh pr checks" in merge
    assert "--match-head-commit \"$expected_sha\"" in merge
    assert '"$author" != "app/dependabot"' in merge
    assert "github.actor == 'dependabot[bot]'" in validate


def test_release_please_auto_merge_requires_successful_validation_of_exact_head():
    root = Path(__file__).resolve().parents[1]
    release = (root / ".github" / "workflows" / "release-please.yml").read_text(encoding="utf-8").lower()
    validate = (root / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8").lower()
    assert "actions: write" in release
    assert 'gh workflow run validate.yml --ref master -f target_ref="$branch"' in release
    assert "auto-merge-release-please:" in validate
    assert "needs: validate" in validate
    assert "github.event_name == 'workflow_dispatch'" in validate
    for component in ("repo-engineering", "study-and-docs"):
        assert f"release-please--branches--master--components--{component}" in validate
    assert "components--general" not in validate
    assert "validated_sha: ${{ steps.validated-revision.outputs.sha }}" in validate
    assert "needs.validate.outputs.validated_sha" in validate
    assert "app/github-actions" in validate
    assert '"$pr_sha" != "$validated_sha"' in validate
    assert "--match-head-commit \"$validated_sha\"" in validate
    assert "statuses: write" in validate
    assert "workflow_dispatch:" in release
    assert "actions: write" in validate
    assert validate.index("gh workflow run release-please.yml --ref master") > validate.index("gh pr merge")
    status_post = validate.index('statuses/$validated_sha')
    assert "context=validate" in validate[status_post:status_post + 200]
    assert status_post < validate.index("gh pr merge", status_post)


def test_release_pull_requests_do_not_start_a_run_that_waits_for_approval():
    root = Path(__file__).resolve().parents[1]
    validate = (root / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    ignored = validate[validate.index("paths-ignore:"):validate.index("  schedule:")]
    patterns = re.findall(r"^ +- (\S+)$", ignored, re.MULTILINE)
    config = json.loads((root / "release-please-config.json").read_text(encoding="utf-8"))
    released = [".release-please-manifest.json"]
    for folder, package in config["packages"].items():
        files = [f if isinstance(f, str) else f["path"] for f in package.get("extra-files", [])]
        released += [f"{folder}/{name}" for name in ["CHANGELOG.md", "VERSION", *files]]
    for path in released:
        assert any(re.fullmatch(re.escape(p).replace(r"\*", "[^/]*"), path) for p in patterns), path


def test_pull_request_docs_sync_uses_checked_out_head_not_event_merge_sha():
    root = Path(__file__).resolve().parents[1]
    validate = (root / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    step = next(line for line in validate.splitlines() if "check_docs_sync.py" in line and "pull_request.base.sha" in line)
    assert '"$(git rev-parse HEAD)"' in step
    assert "GITHUB_SHA" not in step


def test_repo_foundations_documents_release_pr_bot_pitfalls():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    text = (skill / "references" / "ci-and-release.md").read_text(encoding="utf-8")
    for needle in ("git rev-parse HEAD", "commit status", "workflow_dispatch", "does not fire the release workflow"):
        assert needle in " ".join(text.split()), needle


def test_repo_foundations_requires_api_contract_generation_and_publication_rules():
    skill = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    pipelines = " ".join(
        (skill / "references" / "ci-and-release.md")
        .read_text(encoding="utf-8")
        .lower()
        .split()
    )
    assert "one source of truth for the public api contract" in pipelines
    assert "fail on unexplained drift" in pipelines
    assert "breaking compatibility" in pipelines
    assert "generated clients" in pipelines
    assert "publish versioned, immutable schemas" in pipelines
    assert "publishing api documentation/contracts is distinct from" in pipelines
    assert "record the source commit, artifact version/checksum" in pipelines


def test_foundations_skills_define_issue_label_guidance():
    repo = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    npm = next(skill for skill in SKILLS if skill.name == "npm-module-foundations")
    ops = " ".join((repo / "references" / "operations-and-hygiene.md").read_text(encoding="utf-8").split())
    for needle in ("## Issue Labels", ".github/labels.yml", "needs-triage", "one label per axis"):
        assert needle.lower() in ops.lower(), needle
    assert "Issue labels." in (npm / "SKILL.md").read_text(encoding="utf-8")


def test_npm_skill_forces_repo_foundations_first_and_ships_an_enforcing_checker():
    npm = next(skill for skill in SKILLS if skill.name == "npm-module-foundations")
    text = (npm / "SKILL.md").read_text(encoding="utf-8")
    intro = text.split("## package.json")[0]
    assert "Step 0" in intro and "Skill tool" in intro and "repo-foundations" in intro
    assert "check_npm_package.py" in intro
    script = (npm / "scripts" / "check_npm_package.py").read_text(encoding="utf-8")
    assert "foundations_gate.py" in script


def test_repo_foundations_enforces_governance_through_a_script_wired_into_ci():
    repo = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    assert "check_governance.py" in (repo / "SKILL.md").read_text(encoding="utf-8")
    workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    assert "check_governance.py" in workflow


def test_every_specialization_runs_repo_foundations_first_and_is_registered():
    repo = next(skill for skill in SKILLS if skill.name == "repo-foundations")
    text = (repo / "SKILL.md").read_text(encoding="utf-8")
    section = text.split("## Specializations")[1].split("## Workflow")[0]
    names = set(re.findall(r"`([a-z0-9-]+)`", section)) - {"repo-foundations"}
    assert names, "no specializations listed"
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    for name in sorted(names):
        skill = next((s for s in SKILLS if s.name == name), None)
        assert skill, f"{name} is listed as a specialization but has no skill folder"
        assert skill.parents[1].name == "repo-engineering", f"{name} must live in the same plugin as repo-foundations"
        muse = (skill.parents[1] / ".muse-plugin" / "plugin.json").read_text(encoding="utf-8")
        intro = (skill / "SKILL.md").read_text(encoding="utf-8").split("\n## ")[0]
        assert "Step 0" in intro and "Skill tool" in intro and "repo-foundations" in intro, name
        assert "foundations_gate.py" in intro or "check_npm_package.py" in intro, name
        assert f"skills/{name}" in readme and f'"skills/{name}/SKILL.md"' in muse, f"{name} not registered"


def test_no_reference_to_the_former_general_plugin_remains():
    root = Path(__file__).resolve().parents[1]
    tracked = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, encoding="utf-8").stdout.split()
    if not tracked:
        pytest.skip("not a git checkout")
    def in_scope(name):
        if name.endswith("CHANGELOG.md") or not name.endswith((".json", ".yml", ".yaml", ".md", ".sh", ".ps1")):
            return False
        return (name == "README.md" or name.startswith((".github/", ".githooks/", "scripts/"))
                or name.endswith(("marketplace.json", "plugin.json", "release-please-config.json", ".release-please-manifest.json"))
                or (name.startswith("plugins/") and "/skills/" in name))
    needles = ("plugins/general", "general@", "general:", "components--general", '"general"')
    def text_of(name):
        lines = (root / name).read_text(encoding="utf-8", errors="ignore").splitlines()
        return "\n".join(l for l in lines if "Migrating from" not in l)  # the README migration note names it on purpose
    hits = [f"{name}: {needle}" for name in tracked if in_scope(name) and (root / name).is_file()
            for needle in needles if needle in text_of(name)]
    assert not hits, hits


def test_uni_project_workflow_defers_labs_and_leaves_hand_in_to_the_user():
    skill = next(skill for skill in SKILLS if skill.name == "uni-project-workflow")
    text = " ".join((skill / "SKILL.md").read_text(encoding="utf-8").lower().split())
    assert "use course-lab-workflow instead" in text
    assert "leave the hand-in to them" in text

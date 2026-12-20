import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # importlib mode does not add it
from rf_support import git  # noqa: E402,F401  (also puts scripts/ on sys.path)
import docs_check


def build(tmp_path, files):
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return docs_check.run(tmp_path)


GOOD = {
    "README.md": "[docs](docs/index.md)",
    "docs/index.md": "[g](guides/README.md) [a](guides/a.md)",
    "docs/guides/README.md": "a.md",
    "docs/guides/a.md": "text",
}


def test_clean_tree_passes(tmp_path):
    assert build(tmp_path, GOOD) == []


def test_loose_doc_and_script_are_flagged(tmp_path):
    errors = build(tmp_path, GOOD | {"docs/loose.md": "x", "scripts/run.sh": "x"})
    assert any("loose file under docs/" in e for e in errors)
    assert any("loose script under scripts/" in e for e in errors)


def test_category_readme_must_list_siblings_and_master_index_must_link_them(tmp_path):
    errors = build(tmp_path, GOOD | {"docs/guides/b.md": "x"})
    assert any("does not list b.md" in e for e in errors)
    assert any("does not link docs/guides/b.md" in e for e in errors)


def test_category_without_readme_is_flagged(tmp_path):
    files = {k: v for k, v in GOOD.items() if k != "docs/guides/README.md"}
    assert any("no README.md" in e for e in build(tmp_path, files))


def test_broken_and_escaping_links_are_found_but_fenced_and_external_are_ignored(tmp_path):
    files = GOOD | {"docs/guides/a.md": "[x](missing.md) [y](../../../outside.md) [z](https://e.com)\n```\n[q](nope.md)\n```"}
    broken = [e for e in build(tmp_path, files) if "broken link" in e]
    assert len(broken) == 2


def test_tools_index_must_document_every_script_and_package_script(tmp_path):
    files = GOOD | {"docs/guides/dev-tools.md": "build.py", "docs/guides/README.md": "a.md dev-tools.md",
                    "docs/index.md": GOOD["docs/index.md"] + " [t](guides/dev-tools.md)",
                    "scripts/checks/build.py": "x", "scripts/checks/lint.py": "x",
                    "package.json": '{"scripts": {"test": "x"}}'}
    errors = build(tmp_path, files)
    assert any("lint.py" in e for e in errors) and any("test" in e for e in errors)
    assert not any("build.py" in e for e in errors)


def test_known_issues_duplicates_and_dangling_references(tmp_path):
    register = "## KI-001 a\n\n## KI-001 again\n\n| KI-002 | b |\n"
    files = GOOD | {"docs/guides/known-issues.md": register, "docs/guides/README.md": "a.md known-issues.md",
                    "docs/index.md": GOOD["docs/index.md"] + " [k](guides/known-issues.md)",
                    "src/app.py": "# see KI-002 and KI-009"}
    errors = build(tmp_path, files)
    assert any("duplicate known-issue ID KI-001" in e for e in errors)
    assert any("src/app.py" in e and "KI-009" in e for e in errors)
    assert not any("KI-002" in e for e in errors)

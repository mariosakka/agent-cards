from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rf_support  # noqa: E402,F401  (puts scripts/ on sys.path)
import check_governance as GOV  # noqa: E402

GOOD_LABELS = '''- name: "type:bug"
  color: "d73a4a"
  description: Something is broken
- name: "area:core"
  color: "0e8a16"
  description: Core module
- name: good first issue
  color: 7057ff
  description: Easy start
'''


def repo_with(files):
    directory = tempfile.TemporaryDirectory()
    root = Path(directory.name)
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return directory, root


def errors_for(files):
    directory, root = repo_with(files)
    with directory:
        return dict(GOV.run(root))


class GovernanceTests(unittest.TestCase):
    def test_missing_everything_fails_each_check(self):
        result = errors_for({"README.md": "x"})
        for key in ("SECURITY.md", "CODEOWNERS", "labels"):
            self.assertTrue(result[key], key)

    def test_valid_files_pass(self):
        result = errors_for({
            ".github/SECURITY.md": "Report a vulnerability privately via advisories.",
            "CODEOWNERS": "# owners\n*  @owner\n/ci/ @org/team\n",
            ".github/labels.yml": GOOD_LABELS,
        })
        self.assertEqual(result, {"SECURITY.md": [], "CODEOWNERS": [], "labels": [], "issue templates": []})

    def test_security_must_explain_private_reporting(self):
        self.assertTrue(errors_for({"SECURITY.md": "Be careful."})["SECURITY.md"])

    def test_codeowners_needs_default_rule_and_valid_owners(self):
        result = errors_for({"CODEOWNERS": "/src/ not-an-owner\n/docs/\n"})["CODEOWNERS"]
        self.assertTrue(any("invalid owner" in e for e in result))
        self.assertTrue(any("no owner" in e for e in result))
        self.assertTrue(any("default '*'" in e for e in result))

    def test_label_problems_are_reported(self):
        bad = '''- name: bug
  color: red
  description:
- name: bug
  color: 000000
  description: dup
'''
        result = errors_for({".github/labels.yml": bad})["labels"]
        text = " ".join(result)
        for needle in ("color must be", "description required", "prefix", "duplicate"):
            self.assertIn(needle, text)

    def test_label_count_is_limited(self):
        many = "".join(f'- name: "area:a{i}"\n  color: "000000"\n  description: d\n' for i in range(26))
        self.assertTrue(any("26 labels" in e for e in errors_for({".github/labels.yml": many})["labels"]))

    def test_issue_templates_may_only_use_defined_labels(self):
        files = {".github/labels.yml": GOOD_LABELS,
                 ".github/ISSUE_TEMPLATE/bug.md": "---\nname: Bug\nlabels: type:bug, status:needs-triage\n---\n",
                 ".github/ISSUE_TEMPLATE/form.yml": "name: Form\nlabels:\n  - area:core\n  - nope\n"}
        result = errors_for(files)["issue templates"]
        self.assertEqual(len(result), 2)
        self.assertTrue(any("status:needs-triage" in e for e in result))
        self.assertTrue(any("nope" in e for e in result))


if __name__ == "__main__":
    unittest.main()

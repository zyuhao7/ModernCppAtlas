from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "#")


class RepositoryDocsTests(unittest.TestCase):
    def test_license_files_exist(self) -> None:
        code = ROOT / "LICENSE"
        content = ROOT / "LICENSE-CONTENT"
        self.assertTrue(code.is_file())
        self.assertTrue(content.is_file())
        self.assertIn("MIT License", code.read_text(encoding="utf-8"))
        self.assertIn(
            "Attribution 4.0 International", content.read_text(encoding="utf-8")
        )

    def test_readme_local_links_exist(self) -> None:
        readme = ROOT / "README.md"
        for target in LINK.findall(readme.read_text(encoding="utf-8")):
            target = target.strip()
            if target.startswith(EXTERNAL_PREFIXES):
                continue
            relative = target.split("#", 1)[0].strip("<>")
            if not relative:
                continue
            with self.subTest(target=target):
                self.assertTrue((readme.parent / relative).exists(), target)

    def test_review_issue_template_is_valid_issue_form(self) -> None:
        template = ROOT / ".github" / "ISSUE_TEMPLATE" / "review_entry.yml"
        config = ROOT / ".github" / "ISSUE_TEMPLATE" / "config.yml"
        self.assertTrue(template.is_file())
        self.assertTrue(config.is_file())
        form = yaml.safe_load(template.read_text(encoding="utf-8"))
        self.assertIsInstance(form, dict)
        for key in ("name", "description", "body"):
            self.assertIn(key, form)
        self.assertIsInstance(form["body"], list)
        self.assertGreater(len(form["body"]), 0)
        cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
        self.assertTrue(cfg.get("blank_issues_enabled"))


if __name__ == "__main__":
    unittest.main()

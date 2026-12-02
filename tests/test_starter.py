"""Starter-template rules: disclaimer, no review claim, high-risk gate, release filter.

Run with: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_docx  # noqa: E402
import validate  # noqa: E402
from docx import Document  # noqa: E402

SOURCE = ROOT / "templates" / "mutual-nda"


class StarterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.templates = self.tmp / "templates"
        self.folder = self.templates / "sample"
        shutil.copytree(SOURCE, self.folder)
        self.edit_frontmatter(lambda fm: fm.replace('slug: "mutual-nda"', 'slug: "sample"'))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def edit_frontmatter(self, change) -> None:
        path = self.folder / "template.md"
        _, frontmatter, body = path.read_text(encoding="utf-8").split("---", 2)
        path.write_text("---" + change(frontmatter) + "---" + body, encoding="utf-8")

    def set_field(self, field: str, value: str) -> None:
        def change(fm: str) -> str:
            line = f"{field}: {value}\n"
            pattern = re.compile(rf"^{field}: .*\n", re.M)
            return pattern.sub(line, fm) if pattern.search(fm) else fm + line

        self.edit_frontmatter(change)

    def failures(self) -> list[str]:
        failures, _, _ = validate.validate_all(self.templates)
        return failures.get("sample", [])

    def test_a_starter_validates_without_review_fields(self) -> None:
        self.assertEqual(self.failures(), [])
        _, warnings, _ = validate.validate_all(self.templates)
        self.assertTrue(any("starter, publishable" in warning for warning in warnings), warnings)

    def test_a_starter_must_not_claim_a_review(self) -> None:
        self.set_field("reviewed_by", '"Jane Wanjiku"')
        self.assertTrue(any("starter templates must not claim a review" in error for error in self.failures()))

    def test_a_starter_docx_and_markdown_carry_the_disclaimer(self) -> None:
        original = build_docx.DIST
        build_docx.DIST = self.tmp / "dist"
        try:
            build_docx.build(self.folder / "template.md", "sample")
        finally:
            build_docx.DIST = original

        document = Document(self.tmp / "dist" / "sample.docx")
        text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        footer = " ".join(paragraph.text for paragraph in document.sections[0].footer.paragraphs)
        self.assertIn("About this starter template", text)
        self.assertIn("STARTER TEMPLATE — not reviewed by an advocate", text)
        self.assertIn("STARTER — not reviewed", footer)
        self.assertIn("Find an advocate: https://advocates.ke/find", text)

        markdown = (self.tmp / "dist" / "sample.md").read_text(encoding="utf-8")
        self.assertIn(validate.STARTER_NOTICE, markdown)
        self.assertIn("https://advocates.ke/find", markdown)

    def test_a_reviewed_template_must_remove_the_starter_notice(self) -> None:
        self.set_field("review_status", '"advocate_reviewed"')
        self.assertTrue(
            any("still contains the starter notice" in error for error in self.failures()),
            self.failures(),
        )

    def test_a_high_risk_download_needs_review_and_clearance(self) -> None:
        self.set_field("high_risk", "true")
        self.set_field("distribution", '"download"')
        errors = self.failures()
        self.assertTrue(any("high-risk downloads must be advocate_reviewed" in error for error in errors), errors)
        self.assertTrue(any("high_risk_cleared" in error for error in errors), errors)
        self.assertTrue(any("high_risk_clearance_ref" in error for error in errors), errors)

        self.set_field("distribution", '"guide_only"')
        self.assertFalse(any("high-risk" in error for error in self.failures()))

    def test_drafts_never_ship_in_a_release(self) -> None:
        self.assertFalse(build_docx.release_included({"review_status": "draft"}))
        self.assertTrue(build_docx.release_included({"review_status": "starter"}))
        self.assertTrue(build_docx.release_included({"review_status": "advocate_reviewed"}))
        self.assertTrue(build_docx.release_included({"review_status": "draft"}, include_drafts=True))


if __name__ == "__main__":
    unittest.main()

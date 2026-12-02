"""Trust-gate rules: what a reviewer's sign-off locks, and what reaches a signed contract.

Run with: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_docx  # noqa: E402
import validate  # noqa: E402
from docx import Document  # noqa: E402

SOURCE = ROOT / "templates" / "mutual-nda"
TODAY = date(2026, 12, 1)
REVIEW = {
    "reviewed_by": "Jane Wanjiku",
    "lsk_number": "P.105/1234/20",
    "practice_year": "2026",
    "reviewed_on": "2026-11-30",
    "review_due": "2027-11-30",
}


class GateTest(unittest.TestCase):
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

    def sign_off(self) -> None:
        """Mark the template reviewed and record the checksum the reviewer would."""
        body_path = self.folder / "template.md"
        text = body_path.read_text(encoding="utf-8")
        text = text.replace(
            "> **Starter template — not reviewed by an advocate.** This is a starting point, "
            "not legal advice. Have a Kenyan advocate review and adapt it before you use it. "
            "Find an advocate: https://advocates.ke/find\n",
            "",
        )
        body_path.write_text(text, encoding="utf-8")
        self.set_field("review_status", '"advocate_reviewed"')
        for field, value in REVIEW.items():
            self.set_field(field, f'"{value}"')
        self.set_field("reviewed_checksum", f'"{validate.review_digest(*validate.read_template(self.folder))}"')

    def failures(self) -> list[str]:
        failures, _, _ = validate.validate_all(self.templates, today=TODAY)
        return failures.get("sample", [])

    def assert_lock_broken(self) -> None:
        self.assertTrue(
            any("changed since the advocate signed off" in error for error in self.failures()),
            self.failures(),
        )

    def test_a_signed_off_template_passes(self) -> None:
        self.sign_off()
        self.assertEqual(self.failures(), [])

    def test_editing_the_clauses_breaks_the_lock(self) -> None:
        self.sign_off()
        path = self.folder / "template.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nAn unreviewed clause.\n", encoding="utf-8")
        self.assert_lock_broken()

    def test_editing_the_readme_breaks_the_lock(self) -> None:
        self.sign_off()
        readme = self.folder / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8") + "\nNo stamp duty is payable.\n", encoding="utf-8")
        self.assert_lock_broken()

    def test_editing_legal_metadata_breaks_the_lock(self) -> None:
        for field, value in (
            ("not_for", '"Anything."'),
            ("summary", '"A different promise about what this document does for you."'),
            ("distribution", '"guide_only"'),
            ("version", '"0.3.0"'),
            ("display_title", '"Another name"'),
            ("short_description", '"Another purpose."'),
            ("search_terms", '["another use"]'),
        ):
            with self.subTest(field=field):
                self.tearDown()
                self.setUp()
                self.sign_off()
                self.set_field(field, value)
                self.assert_lock_broken()

    def test_editing_the_example_breaks_the_lock(self) -> None:
        self.sign_off()
        example = self.folder / "example.yaml"
        example.write_text(example.read_text(encoding="utf-8").replace("Pamoja Logistics Limited", "Another Party Limited"), encoding="utf-8")
        self.assert_lock_broken()

    def test_search_metadata_rejects_malformed_values(self) -> None:
        self.set_field("search_terms", '"not a list"')
        self.assertTrue(any("search_terms must be a list" in error for error in self.failures()))
        self.set_field("search_terms", '[""]')
        self.set_field("display_title", '""')
        self.assertTrue(any("display_title must be non-empty" in error for error in self.failures()))

    def test_every_text_placeholder_needs_an_example(self) -> None:
        example = self.folder / "example.yaml"
        text = example.read_text(encoding="utf-8")
        example.write_text(text.replace("Party B address: Pamoja Centre, Moi Avenue, Mombasa\n", ""), encoding="utf-8")
        self.assertIn("example.yaml has no value for [[Party B address]]", self.failures())

        example.write_text(text + "Not a placeholder: anything\n", encoding="utf-8")
        self.assertIn("example.yaml value for [[Not a placeholder]] matches no placeholder", self.failures())

        example.write_text(text.replace("Name: [Amina Wanjiru, Brian Otieno]", "Name: [A, B, C]"), encoding="utf-8")
        self.assertTrue(any("lists 3 values for [[Name]], which appears 2 times" in e for e in self.failures()))

        example.unlink()
        self.assertTrue(any("missing example.yaml" in e for e in self.failures()))

    def test_dropping_a_statute_breaks_the_lock(self) -> None:
        self.sign_off()
        self.edit_frontmatter(lambda fm: fm.replace('  - "Companies Act, 2015"\n', ""))
        self.assert_lock_broken()

    def test_review_bookkeeping_fields_do_not_break_the_lock(self) -> None:
        self.sign_off()
        self.set_field("updated", '"2026-12-01"')
        self.assertEqual(self.failures(), [])

    def test_a_restricted_download_must_be_reviewed_and_cleared(self) -> None:
        self.set_field("category", '"Property"')
        self.set_field("distribution", '"download"')
        errors = " ".join(self.failures())
        self.assertIn("must be advocate_reviewed", errors)
        self.assertIn("section_34_cleared", errors)
        self.assertIn("section_34_scope", errors)

        self.set_field("section_34_cleared", "true")
        self.set_field("section_34_clearance_ref", '"Advice letter AL-1, para 4"')
        self.set_field("section_34_scope", '"Residential, fixed term under two years, unregistered"')
        self.sign_off()
        self.assertEqual(self.failures(), [])

    def test_an_overdue_review_is_reported(self) -> None:
        self.sign_off()
        _, warnings, _ = validate.validate_all(self.templates, today=date(2028, 1, 1))
        self.assertTrue(any("review overdue since 2027-11-30" in w for w in warnings), warnings)

    def test_the_review_credit_stays_off_the_contract_pages(self) -> None:
        self.sign_off()
        original = build_docx.DIST
        build_docx.DIST = self.tmp / "dist"
        try:
            entry = build_docx.build(self.folder / "template.md", "sample")
        finally:
            build_docx.DIST = original

        document = Document(self.tmp / "dist" / "sample.docx")
        texts = [p.text for p in document.paragraphs]
        breaks = [i for i, p in enumerate(document.paragraphs) if 'w:type="page"' in p._p.xml]
        self.assertTrue(breaks, "the cover note ends with a page break")
        cover, contract = texts[: breaks[0] + 1], texts[breaks[0] + 1 :]

        self.assertIn("delete this page before you use it", cover[0])
        self.assertTrue(any("Reviewed by Jane Wanjiku" in t for t in cover))
        self.assertTrue(any("no longer the reviewed text" in t for t in cover))
        self.assertFalse(any("Jane Wanjiku" in t or "Reviewed by" in t for t in contract))

        footer = " ".join(p.text for p in document.sections[0].footer.paragraphs)
        self.assertNotIn("Jane Wanjiku", footer)
        self.assertNotIn("Reviewed", footer)
        self.assertIn("Template v0.2.0", footer)
        self.assertNotIn("advocate_reviewed", document.core_properties.comments)
        self.assertEqual(set(entry["sha256"]), {"sample.md", "sample.docx", "sample.README.md"})


if __name__ == "__main__":
    unittest.main()

"""Pack completeness: every pack resolves to real, documented templates.

Run with: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
PACKS = yaml.safe_load((ROOT / "packs.yaml").read_text(encoding="utf-8")) or []


class PackTest(unittest.TestCase):
    def setUp(self) -> None:
        self.slugs = {p.name for p in TEMPLATES.iterdir() if p.is_dir()}

    def test_every_pack_member_has_a_template_folder(self) -> None:
        for pack in PACKS:
            for member in pack.get("templates", []):
                self.assertIn(
                    member,
                    self.slugs,
                    f"pack {pack['slug']} references missing template {member}",
                )

    def test_every_template_is_in_at_least_one_pack(self) -> None:
        members = {m for pack in PACKS for m in pack.get("templates", [])}
        self.assertEqual(
            self.slugs - members,
            set(),
            "templates not included in any pack",
        )

    def test_every_pack_member_has_a_readme_and_example(self) -> None:
        for member in self.slugs:
            folder = TEMPLATES / member
            self.assertTrue((folder / "template.md").is_file(), member)
            self.assertTrue((folder / "README.md").is_file(), member)
            self.assertTrue((folder / "example.yaml").is_file(), member)

    def test_pack_slugs_are_unique(self) -> None:
        slugs = [pack["slug"] for pack in PACKS]
        self.assertEqual(len(slugs), len(set(slugs)))


if __name__ == "__main__":
    unittest.main()

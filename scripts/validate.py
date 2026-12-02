#!/usr/bin/env python3
"""Validate template metadata and structure.

Runs in CI and locally with no third-party dependencies beyond PyYAML.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
SCHEMA = json.loads((ROOT / "schema.json").read_text(encoding="utf-8"))

RESTRICTED_CATEGORIES = {"Property", "Family", "Litigation"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CHECKSUM_RE = re.compile(r"^[a-f0-9]{64}$")
PRACTICE_YEAR_RE = re.compile(r"^\d{4}$")

# Everything a reviewer approves besides the body: changing any of these on a
# reviewed template must break the lock, exactly like an edit to the clauses.
LOCKED_FIELDS = (
    "title",
    "display_title",
    "short_description",
    "search_terms",
    "category",
    "subcategory",
    "jurisdiction",
    "language",
    "statutes",
    "version",
    "summary",
    "when_to_use",
    "not_for",
    "distribution",
    "section_34_cleared",
    "section_34_clearance_ref",
    "section_34_scope",
    "high_risk",
    "high_risk_cleared",
    "high_risk_clearance_ref",
    "practice_areas",
    "review_triggers",
)

STARTER_NOTICE = (
    "> **Starter template — not reviewed by an advocate.** This is a starting point, "
    "not legal advice. Have a Kenyan advocate review and adapt it before you use it. "
    "Find an advocate: https://advocates.ke/templates"
)

PRACTICE_AREA_SLUGS = {"commercial-corporate", "employment-labor", "technology-data-privacy"}

REQUIRED_SECTIONS = [
    "when to use",
    "key clauses",
    "kenyan law notes",
    "execution notes",
    "not legal advice",
]


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("template.md must start with YAML frontmatter (---)")
    _, frontmatter, body = text.split("---", 2)
    data = yaml.safe_load(frontmatter) or {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return data, body.lstrip("\n")


def valid_date(value: str) -> bool:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_required_fields(data: dict, slug: str) -> list[str]:
    errors: list[str] = []
    for field in SCHEMA["required"]:
        if field not in data or data[field] in (None, "", []):
            errors.append(f"missing required field: {field}")

    if "last_reviewed" in data:
        errors.append("last_reviewed is ambiguous; use updated and reviewed_on")
    if data.get("slug") != slug:
        errors.append(f"slug must match folder name ({slug!r})")
    if data.get("jurisdiction") != "Kenya":
        errors.append("jurisdiction must be 'Kenya'")
    if data.get("license") != "CC0-1.0":
        errors.append("license must be 'CC0-1.0'")
    if data.get("review_status") not in ("draft", "starter", "advocate_reviewed"):
        errors.append("review_status must be 'draft', 'starter' or 'advocate_reviewed'")
    if data.get("distribution") not in ("download", "guide_only"):
        errors.append("distribution must be 'download' or 'guide_only'")
    if data.get("category") not in SCHEMA["properties"]["category"]["enum"]:
        errors.append(f"unknown category: {data.get('category')!r}")
    if not valid_date(data.get("updated", "")):
        errors.append("updated must be a valid YYYY-MM-DD date")
    if not isinstance(data.get("statutes"), list) or not data["statutes"]:
        errors.append("statutes must be a non-empty list")

    areas = data.get("practice_areas")
    if not isinstance(areas, list) or not areas:
        errors.append("practice_areas must be a non-empty list")
    elif any(area not in PRACTICE_AREA_SLUGS for area in areas):
        errors.append("practice_areas contains an unknown canonical slug")

    triggers = data.get("review_triggers")
    if not isinstance(triggers, list) or not (3 <= len(triggers) <= 5):
        errors.append("review_triggers must contain 3 to 5 items")
    elif any(not isinstance(trigger, str) or len(trigger.strip()) < 10 for trigger in triggers):
        errors.append("review_triggers items must be non-empty text")
    for field, limit in (("display_title", 80), ("short_description", 160)):
        if field in data and (
            not isinstance(data[field], str) or not data[field].strip() or len(data[field]) > limit
        ):
            errors.append(f"{field} must be non-empty text up to {limit} characters")
    terms = data.get("search_terms", [])
    if not isinstance(terms, list) or len(terms) > 30 or any(
        not isinstance(term, str) or not term.strip() or len(term) > 100 for term in terms
    ):
        errors.append("search_terms must be a list of up to 30 non-empty phrases (100 characters each)")
    elif len(terms) != len(set(terms)):
        errors.append("search_terms must be unique")

    if data.get("review_status") == "starter":
        for field in ("reviewed_by", "lsk_number", "practice_year", "reviewed_on", "review_due", "reviewed_checksum"):
            if data.get(field):
                errors.append(f"starter templates must not claim a review ({field})")

    if data.get("review_status") == "advocate_reviewed":
        for field in (
            "reviewed_by",
            "lsk_number",
            "practice_year",
            "reviewed_on",
            "review_due",
            "reviewed_checksum",
        ):
            if not data.get(field):
                errors.append(f"advocate_reviewed templates need {field}")
        if not PRACTICE_YEAR_RE.match(str(data.get("practice_year", ""))):
            errors.append("practice_year must be a four-digit year")
        if not valid_date(data.get("reviewed_on", "")):
            errors.append("reviewed_on must be a valid YYYY-MM-DD date")
        if not valid_date(data.get("review_due", "")):
            errors.append("review_due must be a valid YYYY-MM-DD date")
        if not CHECKSUM_RE.match(str(data.get("reviewed_checksum", ""))):
            errors.append("reviewed_checksum must be a SHA-256 hex digest")

    if data.get("high_risk") is True and data.get("distribution") == "download":
        if data.get("review_status") != "advocate_reviewed":
            errors.append(
                "high-risk downloads must be advocate_reviewed and cleared"
            )
        if data.get("high_risk_cleared") is not True:
            errors.append("high-risk downloads need high_risk_cleared: true")
        if not data.get("high_risk_clearance_ref"):
            errors.append("high-risk downloads need high_risk_clearance_ref")

    if (
        data.get("distribution") == "download"
        and data.get("category") in RESTRICTED_CATEGORIES
    ):
        if data.get("review_status") != "advocate_reviewed":
            errors.append(
                "download in a restricted category must be advocate_reviewed, "
                "so the clearance is tied to the checksum-locked text"
            )
        if data.get("section_34_cleared") is not True:
            errors.append(
                "download in a restricted category needs section_34_cleared: true"
            )
        for field in ("section_34_clearance_ref", "section_34_scope", "not_for"):
            if not data.get(field):
                errors.append(
                    f"download in a restricted category needs {field}"
                )

    return errors


def check_notice(data: dict, body: str) -> list[str]:
    """The starter notice is mandatory for starters and forbidden after review."""
    status = data.get("review_status")
    if status == "starter" and STARTER_NOTICE not in body:
        return ["starter template is missing the not-reviewed notice block"]
    if status == "advocate_reviewed" and STARTER_NOTICE in body:
        return ["reviewed template still contains the starter notice; remove it before sign-off"]
    return []


def check_body(body: str) -> list[str]:
    errors: list[str] = []
    if body.count("[[") != body.count("]]"):
        errors.append("unbalanced [[placeholder]] brackets")
    if body.count("<mark>") != body.count("</mark>"):
        errors.append("unbalanced <mark> tags")
    if re.search(r"\[\[\s*\]\]", body):
        errors.append("empty placeholder [[]]")
    if "# " not in body:
        errors.append("body must contain a top-level title heading")
    return errors


PLACEHOLDER = re.compile(r"\[\[(.+?)\]\]")
NUMERIC = re.compile(r"^\d+(\.\d+)?$")


def review_digest(data: dict, body: str, readme: str, example: str = "") -> str:
    """SHA-256 of everything the reviewer approved: body, README, example and legal metadata."""
    locked = {field: data.get(field) for field in LOCKED_FIELDS}
    parts = [
        "body\n" + body.replace("\r\n", "\n"),
        "readme\n" + readme.replace("\r\n", "\n"),
        "metadata\n" + json.dumps(locked, sort_keys=True, ensure_ascii=False),
    ]
    if example:
        parts.append("example\n" + example.replace("\r\n", "\n"))
    return hashlib.sha256("\n\0\n".join(parts).encode("utf-8")).hexdigest()


def check_checksum(data: dict, body: str, readme: str, example: str = "") -> list[str]:
    if data.get("review_status") != "advocate_reviewed":
        return []
    if review_digest(data, body, readme, example) != data.get("reviewed_checksum"):
        return [
            "reviewed text changed since the advocate signed off (template body, "
            "README, example or legal metadata). Reset review_status to draft and re-review, "
            "or record a new checksum with the reviewer's approval."
        ]
    return []


def check_readme(text: str) -> list[str]:
    lowered = text.lower()
    return [
        f"README.md missing section: {section}"
        for section in REQUIRED_SECTIONS
        if section not in lowered
    ]


def read_template(folder: Path) -> tuple[dict, str, str, str]:
    """Frontmatter, body, README and example text for one template folder."""
    data, body = split_frontmatter((folder / "template.md").read_text(encoding="utf-8"))
    readme_path = folder / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""
    example_path = folder / "example.yaml"
    example = example_path.read_text(encoding="utf-8") if example_path.exists() else ""
    return data, body, readme, example


def load_example(text: str) -> dict:
    """The example map: placeholder label -> value, or a list filled in order of appearance."""
    loaded = yaml.safe_load(text) if text else {}
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ValueError("example.yaml must be a mapping of placeholder to value")
    return {str(key): value for key, value in loaded.items()}


def check_example(body: str, example_text: str) -> list[str]:
    """Every text placeholder needs a fictional example; numbers reuse their suggested figure."""
    if not example_text:
        return ["missing example.yaml (fictional details that show a completed document)"]
    try:
        example = load_example(example_text)
    except (yaml.YAMLError, ValueError) as exc:
        return [f"example.yaml: {exc}"]

    occurrences: dict[str, int] = {}
    for label in PLACEHOLDER.findall(body):
        occurrences[label] = occurrences.get(label, 0) + 1

    errors: list[str] = []
    for label in occurrences:
        if label not in example and not NUMERIC.match(label):
            errors.append(f"example.yaml has no value for [[{label}]]")
    for label, value in example.items():
        if label not in occurrences:
            errors.append(f"example.yaml value for [[{label}]] matches no placeholder")
            continue
        values = value if isinstance(value, list) else [value]
        if not values or any(not isinstance(v, (str, int, float)) or str(v).strip() == "" for v in values):
            errors.append(f"example.yaml value for [[{label}]] must be text or a list of text")
        elif isinstance(value, list) and len(value) > occurrences[label]:
            errors.append(f"example.yaml lists {len(value)} values for [[{label}]], which appears {occurrences[label]} times")
    return errors


def validate_all(
    templates: Path = TEMPLATES, today: date | None = None
) -> tuple[dict[str, list[str]], list[str], int]:
    """Return (failures by slug, warnings, number of templates)."""
    today = today or date.today()
    failures: dict[str, list[str]] = {}
    warnings: list[str] = []
    count = 0

    for folder in sorted(p for p in templates.iterdir() if p.is_dir()):
        count += 1
        if not (folder / "template.md").exists():
            failures[folder.name] = ["missing template.md"]
            continue
        try:
            data, body, readme, example = read_template(folder)
        except Exception as exc:  # noqa: BLE001 - surface any parse error
            failures[folder.name] = [str(exc)]
            continue
        errors = check_required_fields(data, folder.name)
        errors += check_notice(data, body)
        errors += check_body(body)
        errors += check_checksum(data, body, readme, example)
        errors += check_example(body, example)
        errors += check_readme(readme) if readme else ["missing README.md"]
        if data.get("review_status") == "advocate_reviewed":
            due = data.get("review_due")
            if valid_date(due) and date.fromisoformat(due) < today:
                warnings.append(
                    f"{folder.name}: review overdue since {due}; "
                    "advocates.ke shows it as a guide only until it is re-reviewed"
                )
        if data.get("review_status") == "draft":
            warnings.append(f"{folder.name}: draft, not publishable on advocates.ke")
        if data.get("review_status") == "starter":
            warnings.append(f"{folder.name}: starter, publishable with the not-reviewed disclaimer")
        if errors:
            failures[folder.name] = errors

    return failures, warnings, count


def check_packs(path: Path, templates: Path) -> list[str]:
    """Packs need unique slugs, a title, a description and at least one template."""
    if not path.exists():
        return ["missing packs.yaml"]
    packs = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    existing = {p.name for p in templates.iterdir() if p.is_dir()}
    errors: list[str] = []
    seen: set[str] = set()
    for pack in packs:
        slug = pack.get("slug", "")
        if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", slug) or slug in seen:
            errors.append(f"pack slug invalid or duplicated: {slug!r}")
        seen.add(slug)
        for field in ("title", "audience", "description"):
            if not pack.get(field):
                errors.append(f"pack {slug}: missing {field}")
        members = pack.get("templates") or []
        if not members:
            errors.append(f"pack {slug}: no templates")
        if not any(member in existing for member in members):
            errors.append(f"pack {slug}: none of its templates exist yet")
    return errors


def main() -> int:
    failures, warnings, count = validate_all()
    pack_errors = check_packs(ROOT / "packs.yaml", TEMPLATES)
    if pack_errors:
        failures["packs.yaml"] = pack_errors

    if failures:
        print("Validation failed:")
        for slug, errors in failures.items():
            print(f"\n  {slug}")
            for error in errors:
                print(f"    - {error}")
        return 1

    print(f"Validated {count} template(s).")
    for warning in warnings:
        print(f"warning: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

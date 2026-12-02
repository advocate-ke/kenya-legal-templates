#!/usr/bin/env python3
"""Build printable .docx files from the markdown templates.

Usage:
    python scripts/build_docx.py

Requires: python-docx, PyYAML.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import yaml
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"
PACKS = ROOT / "packs.yaml"
DIST = ROOT / "dist"

INLINE = re.compile(
    r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`|<mark>.+?</mark>|\[\[.+?\]\])"
)
HEADING = re.compile(r"^(#{1,4})\s+(.*)$")
BULLET = re.compile(r"^[-*]\s+(.*)$")
NUMBERED = re.compile(r"^\d+\.\s+(.*)$")
RULE = re.compile(r"^-{3,}\s*$")
SITE = "advocates.ke/templates"


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("template must start with frontmatter")
    _, frontmatter, body = text.split("---", 2)
    return yaml.safe_load(frontmatter) or {}, body.lstrip("\n")


def add_run(
    paragraph,
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    highlight: bool = False,
    code: bool = False,
) -> None:
    run = paragraph.add_run(text)
    if bold:
        run.bold = True
    if italic:
        run.italic = True
    if code:
        run.font.name = "Courier New"
        run.font.size = Pt(9.5)
    else:
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def add_inline(paragraph, text: str, *, bold: bool = False, italic: bool = False) -> None:
    position = 0
    for match in INLINE.finditer(text):
        if match.start() > position:
            add_run(
                paragraph,
                text[position : match.start()],
                bold=bold,
                italic=italic,
            )
        token = match.group(0)
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            add_inline(paragraph, token[2:-2], bold=True, italic=italic)
        elif token.startswith("`") and token.endswith("`"):
            add_run(paragraph, token[1:-1], bold=bold, italic=italic, code=True)
        elif token.startswith("*") and token.endswith("*"):
            add_inline(paragraph, token[1:-1], bold=bold, italic=True)
        elif token.startswith("<mark>") and token.endswith("</mark>"):
            add_run(
                paragraph,
                token[6:-7],
                bold=bold,
                italic=italic,
                highlight=True,
            )
        elif token.startswith("[[") and token.endswith("]]"):
            add_run(
                paragraph,
                f"[{token[2:-2]}]",
                bold=bold,
                italic=italic,
                highlight=True,
            )
        else:  # pragma: no cover - defensive
            add_run(paragraph, token, bold=bold, italic=italic)
        position = match.end()
    if position < len(text):
        add_run(paragraph, text[position:], bold=bold, italic=italic)


def add_bottom_border(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "999999")
    borders.append(bottom)
    p_pr.append(borders)


def add_hyperlink(paragraph, text: str, url: str) -> None:
    """Append a real external hyperlink, not a plain URL."""
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    run_props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "B42318")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    run_props.append(color)
    run_props.append(underline)
    run.append(run_props)
    text_element = OxmlElement("w:t")
    text_element.text = text
    run.append(text_element)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run()
    run.font.size = Pt(8)
    run.font.name = "Times New Roman"
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run._r.append(field_begin)
    run._r.append(instr)
    run._r.append(field_end)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    label = paragraph.add_run("Page ")
    label.font.size = Pt(8)
    label.font.name = "Times New Roman"
    add_field(paragraph, "PAGE")
    of = paragraph.add_run(" of ")
    of.font.size = Pt(8)
    of.font.name = "Times New Roman"
    add_field(paragraph, "NUMPAGES")


def starter_cover_note_lines(data: dict, slug: str) -> list[str]:
    """The disclaimer a starter template carries before any advocate review."""
    return [
        f"{data['title']}, version {data['version']}.",
        "This is a starter template. It has not been reviewed by an advocate.",
        "It is a starting point, not legal advice. It may not fit your facts or the current law. "
        "Using it does not create an advocate–client relationship with advocates.ke.",
        "Have a Kenyan advocate review and adapt it before you sign or rely on it.",
        "Choose a firm to review this document:",
        "Released under CC0 1.0.",
    ]


def cover_note_lines(data: dict, slug: str) -> list[str]:
    """Review credit for a reviewed template. Wording is approved in the review agreement."""
    return [
        f"{data['title']}, version {data['version']}.",
        f"Reviewed by {data['reviewed_by']}, Advocate (LSK {data['lsk_number']}, "
        f"practising year {data['practice_year']}), on {data['reviewed_on']}. "
        f"Next review due {data['review_due']}.",
        f"The review covers this version exactly as published at {SITE}/{slug}. "
        "Once you edit or fill in the document, it is no longer the reviewed text, "
        "and the reviewer has not reviewed your version.",
        "This template is general information, not legal advice. Using it does not "
        "create an advocate–client relationship with the reviewer or with advocates.ke. "
        "For advice on your situation, have an advocate review your final document.",
        "Released under CC0 1.0.",
    ]


def add_cover_note(document: Document, data: dict, slug: str, starter: bool = False) -> None:
    """A separate first page, so the status never sits on the contract a party signs."""
    heading = document.add_paragraph()
    heading.alignment = WD_ALIGN_PARAGRAPH.LEFT
    add_run(
        heading,
        "About this starter template — delete this page before you use it"
        if starter
        else "About this template — delete this page before you use it",
        bold=True,
    )
    for line in (starter_cover_note_lines(data, slug) if starter else cover_note_lines(data, slug)):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_run(paragraph, line)
        if starter and line == "Choose a firm to review this document:":
            add_hyperlink(
                paragraph,
                "Open the review page",
                f"https://advocates.ke/templates/{slug}/review?src=cover",
            )
    triggers = data.get("review_triggers") or []
    if triggers:
        label = document.add_paragraph()
        add_run(label, "Get advice before you sign if:", bold=True)
        for trigger in triggers:
            item = document.add_paragraph(style="List Bullet")
            add_run(item, str(trigger))


def example_for(folder: Path) -> dict:
    """Fictional details from example.yaml, shown on the website's filled example."""
    path = folder / "example.yaml"
    if not path.exists():
        return {}
    loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {
        str(key): [str(v) for v in value] if isinstance(value, list) else str(value)
        for key, value in loaded.items()
    }


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def configure(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size in (("Heading 1", 12), ("Heading 2", 11), ("Heading 3", 11)):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)

    for section in document.sections:
        section.top_margin = Cm(2.2)
        section.bottom_margin = Cm(2.2)
        section.left_margin = Cm(2.4)
        section.right_margin = Cm(2.4)


def build(template_path: Path, slug: str) -> dict:
    source = template_path.read_text(encoding="utf-8")
    data, body = split_frontmatter(source)

    document = Document()
    configure(document)

    document.core_properties.title = data["title"]
    document.core_properties.author = "Kenyan Legal Templates"
    document.core_properties.comments = (
        f"Template version {data['version']}. CC0-1.0. Not legal advice."
    )
    document.core_properties.subject = data["summary"]

    reviewed = data.get("review_status") == "advocate_reviewed"
    starter = data.get("review_status") == "starter"
    if reviewed or starter:
        add_cover_note(document, data, slug, starter=starter)

    lines = body.splitlines()
    if data.get("review_status") in ("starter", "advocate_reviewed"):
        lines = [
            line for line in lines
            if not line.startswith("> **Starter template — not reviewed by an advocate.**")
        ]
    title_seen = False
    paragraph_buffer: list[str] = []

    def flush() -> None:
        if not paragraph_buffer:
            return
        text = " ".join(part.strip() for part in paragraph_buffer).strip()
        paragraph_buffer.clear()
        if not text:
            return
        paragraph = document.add_paragraph()
        add_inline(paragraph, text)

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue

        if RULE.match(line.strip()):
            flush()
            add_bottom_border(document.add_paragraph())
            continue

        heading = HEADING.match(line)
        if heading:
            flush()
            level = len(heading.group(1))
            text = heading.group(2).strip()
            if level == 1 and not title_seen:
                title_seen = True
                paragraph = document.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = paragraph.add_run(text)
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(15)
                run.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
                paragraph.paragraph_format.space_after = Pt(10)
                if reviewed or starter:
                    paragraph.paragraph_format.page_break_before = True
                if data.get("review_status") == "draft":
                    banner = document.add_paragraph()
                    banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    banner_run = banner.add_run(
                        "DRAFT — pending review by a Kenyan advocate. Not legal advice."
                    )
                    banner_run.bold = True
                    banner_run.font.size = Pt(9)
                    banner_run.font.name = "Times New Roman"
                    banner_run.font.color.rgb = RGBColor(0xB4, 0x23, 0x18)
                elif data.get("review_status") == "starter":
                    banner = document.add_paragraph()
                    banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    banner_run = banner.add_run(
                        "STARTER TEMPLATE — not reviewed by an advocate. Not legal advice. "
                    )
                    banner_run.bold = True
                    banner_run.font.size = Pt(9)
                    banner_run.font.name = "Times New Roman"
                    banner_run.font.color.rgb = RGBColor(0xB4, 0x23, 0x18)
                    add_hyperlink(
                        banner,
                        "Choose a firm to review it",
                        f"https://advocates.ke/templates/{slug}/review?src=banner",
                    )
                    tail = banner.add_run(". Delete this note before signing.")
                    tail.bold = True
                    tail.font.size = Pt(9)
                    tail.font.name = "Times New Roman"
                    tail.font.color.rgb = RGBColor(0xB4, 0x23, 0x18)
                continue
            style = {2: "Heading 1", 3: "Heading 2", 4: "Heading 3"}.get(level, "Heading 3")
            paragraph = document.add_paragraph(style=style)
            add_inline(paragraph, text)
            for run in paragraph.runs:
                run.bold = True
            continue

        bullet = BULLET.match(line)
        if bullet:
            flush()
            paragraph = document.add_paragraph(style="List Bullet")
            add_inline(paragraph, bullet.group(1))
            continue

        numbered = NUMBERED.match(line)
        if numbered:
            flush()
            paragraph = document.add_paragraph(style="List Number")
            add_inline(paragraph, numbered.group(1))
            continue

        if line.startswith("> "):
            flush()
            paragraph = document.add_paragraph(style="Intense Quote")
            add_inline(paragraph, line[2:])
            continue

        paragraph_buffer.append(line)

    flush()

    footer = document.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    # The footer repeats on every signed page, so it carries no review credit.
    if reviewed:
        footer_text = f"Template v{data['version']} · CC0 1.0"
    elif starter:
        footer_text = "STARTER — not reviewed · CC0 1.0 · Not legal advice"
    else:
        footer_text = "DRAFT — not reviewed · CC0 1.0 · Not legal advice"
    credit = footer.add_run(footer_text)
    credit.font.size = Pt(8)
    credit.font.name = "Times New Roman"
    add_page_number(document.sections[0].footer.add_paragraph())

    DIST.mkdir(exist_ok=True)
    docx_path = DIST / f"{slug}.docx"
    document.save(docx_path)
    markdown_path = DIST / f"{slug}.md"
    markdown = source.replace(
        "https://advocates.ke/templates",
        f"https://advocates.ke/templates/{slug}/review?src=md",
    )
    markdown_path.write_text(markdown, encoding="utf-8")
    readme_path = DIST / f"{slug}.README.md"
    shutil.copyfile(template_path.parent / "README.md", readme_path)

    return {
        "slug": slug,
        "title": data["title"],
        "display_title": data.get("display_title", data["title"]),
        "short_description": data.get("short_description", data["summary"]),
        "search_terms": data.get("search_terms", []),
        "category": data["category"],
        "summary": data["summary"],
        "statutes": data["statutes"],
        "practice_areas": data.get("practice_areas", []),
        "review_triggers": data.get("review_triggers", []),
        "version": data["version"],
        "updated": data["updated"],
        "review_status": data["review_status"],
        "reviewed_by": data.get("reviewed_by"),
        "lsk_number": data.get("lsk_number"),
        "practice_year": data.get("practice_year"),
        "reviewed_on": data.get("reviewed_on"),
        "review_due": data.get("review_due"),
        "reviewed_checksum": data.get("reviewed_checksum"),
        "distribution": data["distribution"],
        "section_34_cleared": data.get("section_34_cleared", False),
        "section_34_scope": data.get("section_34_scope"),
        "high_risk": data.get("high_risk", False),
        "not_for": data.get("not_for"),
        "license": data["license"],
        "subcategory": data.get("subcategory"),
        "example": example_for(template_path.parent),
        "when_to_use": data.get("when_to_use"),
        "markdown": f"{slug}.md",
        "docx": f"{slug}.docx",
        "readme": f"{slug}.README.md",
        "sha256": {
            f"{slug}.md": sha256_file(markdown_path),
            f"{slug}.docx": sha256_file(docx_path),
            f"{slug}.README.md": sha256_file(readme_path),
        },
    }


def release_included(data: dict, include_drafts: bool = False) -> bool:
    """Drafts never ship in a release; local preview builds can opt in."""
    return include_drafts or data.get("review_status") != "draft"


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()

    include_drafts = "--include-drafts" in sys.argv[1:]
    index = []
    for folder in sorted(p for p in TEMPLATES.iterdir() if p.is_dir()):
        template_path = folder / "template.md"
        if not template_path.exists():
            print(f"skip {folder.name}: no template.md", file=sys.stderr)
            continue
        data, _ = split_frontmatter(template_path.read_text(encoding="utf-8"))
        if not release_included(data, include_drafts):
            print(f"skip {folder.name}: draft (use --include-drafts for a local preview)")
            continue
        index.append(build(template_path, folder.name))
        print(f"built {folder.name}")

    packs = yaml.safe_load(PACKS.read_text(encoding="utf-8")) or []
    (DIST / "index.json").write_text(
        json.dumps({"count": len(index), "templates": index, "packs": packs}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {DIST / 'index.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

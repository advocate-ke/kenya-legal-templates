# Contributing

Thank you for helping build a credible, open legal corpus for Kenya.

## Before you start

- Read the [editorial standards](docs/editorial-standards.md) and the [review process](docs/review-process.md).
- Open an issue describing the template you want to add or change. One template per pull request.
- Never paste text from a commercial template library, a paid document, or a client file. Contributions must be original, or carry a written licence that permits CC0 redistribution.
- Do not include personal data, client names, or matter facts in issues, commits or pull requests.

## Ways to contribute

- **Draft** a new template.
- **Review** a draft against current Kenyan law (advocates only).
- **Translate** a reviewed template into Kiswahili.
- **Improve** the build scripts, validation or documentation.
- **Report** a statutory change that makes a template out of date.

## Adding a template

1. Create `templates/<slug>/` using a lowercase hyphenated slug.
2. Add `template.md` with YAML frontmatter matching [`schema.json`](../schema.json).
3. Add `README.md` with these sections:
   - When to use
   - Key clauses
   - Kenyan law notes
   - Execution notes
   - Not legal advice
4. Set `review_status: draft` and `distribution: download` or `guide_only`. Do not claim an advocate review you do not have.
5. Run the checks:

```bash
pip install python-docx pyyaml
python scripts/validate.py
python scripts/build_docx.py
```

6. Sign off your commit: `git commit -s`. This is a Developer Certificate of Origin assertion that you wrote the contribution or have the right to submit it.

## Drafting rules

- Plain English. Short sentences. One idea per clause.
- Number clauses (`1.`, `1.1`, `1.2`) so they can be referenced.
- Define a term once, then use it consistently.
- Put every field to be filled in inside double square brackets: `[[Employer name]]`.
- Cite the Act by name and year. Add the section where it helps the reader.
- Include the practical step: who signs, whether a witness is needed, whether stamp duty applies.
- Do not hide statutory rights. Do not draft clauses that are void or unenforceable and present them as effective.
- Mark optional clauses clearly and explain when to delete them.

## Review and status

Optional `display_title`, `short_description` and `search_terms` in frontmatter
control the library's labels and search aliases. Use ordinary names and
situations, not keyword stuffing. They are included in the review checksum.
The full `title` and template body remain the legal document.

A template moves from `draft` to `advocate_reviewed` only when:

- a named advocate with a current LSK practising certificate has reviewed the full text;
- the frontmatter records `reviewed_by`, `lsk_number`, `practice_year`, `reviewed_on` and `review_due`;
- `reviewed_checksum` matches the body, README, example and legal metadata (run `python3 scripts/checksum.py templates/<slug>`);
- the reviewer has checked the statutes against the latest amendments.

Reviewers should follow the checklist in [docs/review-process.md](docs/review-process.md).

## Translations

Kiswahili versions use `template.sw.md` in the same folder. Translate the legal effect, not word for word. Keep defined terms consistent and add a short translator's note for terms with no settled Kiswahili equivalent. The English text prevails if there is a conflict, and the template must say so.

## Code of conduct

By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

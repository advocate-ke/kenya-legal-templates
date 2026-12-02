# Kenyan Legal Templates

Free, open-source legal templates drafted for Kenyan law. Every template is written in plain English, cites the relevant Kenyan statutes, and is reviewed by a named advocate before it is marked as reviewed.

**Status: v0.1 starter release — all ten templates are starter templates. They have not been reviewed by an advocate. They are free starting points, not legal advice. The Starter Pack's three documents are the first advocate-review target. `review_status: advocate_reviewed` is the higher tier.**

Inspired by [General Legal's legal-templates](https://github.com/General-Legal/legal-templates) (CC0). This project is independent and not affiliated with General Legal.

## Why this exists

Most free templates used in Kenya are American or British boilerplate with Kenyan names pasted in. They miss the things that decide whether a document works here:

- the right statute and the current amendment
- mandatory particulars (for example, section 10 of the Employment Act, 2007)
- statutory deductions such as PAYE, NSSF, SHIF and the Affordable Housing Levy
- execution formalities: witnesses, commissioners for oaths, company seals, stamp duty
- data protection duties under the Data Protection Act, 2019
- enforceability limits, such as unreasonable restraints of trade

This repository is a small, curated, machine-readable corpus. Quality over volume.

## Templates

| Template | Category | Pack | Status |
| --- | --- | --- | --- |
| [Mutual Non-Disclosure Agreement](templates/mutual-nda/) | Commercial | Starter, Freelancer | starter |
| [Employment Contract (Permanent)](templates/employment-contract/) | Employment | Starter, First-Hire | starter |
| [Privacy Policy (Kenya)](templates/privacy-policy-dpa/) | Privacy & Data | Starter, SaaS Launch | starter |
| [Independent Contractor Agreement](templates/contractor-agreement/) | Commercial | Freelancer | starter |
| [Statement of Work](templates/statement-of-work/) | Commercial | Freelancer | starter |
| [Employment Offer Letter](templates/offer-letter/) | Employment | First-Hire | starter |
| [Employee IP and Confidentiality Agreement](templates/employee-ip-nda/) | Employment | First-Hire | starter |
| [Website and App Terms of Use](templates/terms-of-use/) | Commercial | SaaS Launch | starter |
| [Data Processing Agreement](templates/data-processing-agreement/) | Privacy & Data | SaaS Launch | starter |
| [Cookie Notice](templates/cookie-notice/) | Privacy & Data | SaaS Launch | starter |

### Packs

- **Starter Pack** — first NDA, employment contract and privacy policy.
- **Freelancer Pack** — NDA, contractor agreement and statement of work.
- **First-Hire Pack** — offer letter, employment contract and employee IP/confidentiality agreement.
- **SaaS Launch Pack** — privacy policy, terms of use, data processing agreement and cookie notice.

A pack is available on `advocates.ke/templates` when every document in it is downloadable. Until a document is advocate-reviewed, it is a starter template with a clear not-reviewed disclaimer.

Each template folder contains:

- `README.md` — when to use it, key clauses, Kenyan law notes, execution notes and pitfalls
- `template.md` — the full text in LLM-friendly markdown, with `[[placeholders]]`
- `example.yaml` — fictional details that show a completed document
- a generated `.docx` in the `dist/` artifact

## How to use a template

1. Read the template's `README.md` first. It tells you what the document does and does not cover.
2. Download the `.docx` from the latest build artifact or release.
3. Replace every highlighted `[[placeholder]]`.
4. Delete optional clauses that do not apply. Do not leave square brackets in a signed document.
5. For anything high-value, disputed, or land-related, have an advocate review the final document.

A template is a starting point, not legal advice. See the disclaimer below.

## License

- **Templates and documentation:** [CC0 1.0 Universal](LICENSE). You can copy, modify and distribute them for any purpose, including commercially, without attribution.
- **Scripts and tooling:** [MIT](LICENSE-CODE).

Starter templates open with a cover page that says they have not been reviewed and are not legal advice. Reviewed templates open with a cover page that names the reviewing advocate and the version. Delete the cover page before you use the document: once you edit a template, it is no longer the reviewed or published text. If you republish a template unchanged, we ask, but do not require, that you keep the cover page and link back to advocates.ke/templates.

## Contributing

Advocates, paralegals, translators and developers are all welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

The short version:

- Do not paste text from a commercial template library. Every contribution must be original or licensed for reuse.
- Use the `[[placeholder]]` convention and the frontmatter in `schema.json`. Each template declares canonical `practice_areas` for directory matching and 3–5 `review_triggers` for the “Get advice if…” list.
- A template only becomes `advocate_reviewed` after a named advocate who is admitted, on the Roll and holds a current practising certificate has reviewed it.
- Sign off your commits with `git commit -s`.

## For developers and AI tools

The markdown is the source of truth. Frontmatter is validated in CI.

```bash
pip install python-docx pyyaml
python scripts/validate.py
python scripts/build_docx.py   # writes dist/*.docx and dist/index.json
```

Machine-readable entry points:

- [`schema.json`](schema.json) — metadata contract
- [`llms.txt`](llms.txt) — short index for AI crawlers
- `dist/index.json` — generated index of every template

## Quality rules

- Kenyan law only. No generic common-law filler.
- Cite the Act and, where useful, the section.
- State the review date and the reviewing advocate, with their LSK number, practising year and confirmation that they are on the Roll with a current practising certificate.
- Lock the reviewed text with a checksum, so CI catches an unreviewed edit.
- Record material statutory changes in the template's changelog.
- Flag anything that must be prepared by an advocate under section 34 of the Advocates Act.

## Roadmap

See [docs/roadmap.md](docs/roadmap.md).

## Disclaimer

The materials in this repository are general legal information and templates. They are not legal advice, do not create an advocate–client relationship, and may not fit your facts. Statutes and practice change. Have a qualified Kenyan advocate review any document before you sign or rely on it.

## Contact

Open an issue, or email hello@advocates.ke.

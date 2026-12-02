# Editorial standards

The goal is not the longest template. It is the shortest document that a competent Kenyan advocate would be comfortable signing off, with the practical details a non-lawyer would otherwise miss.

## Structure

Every template follows this order:

1. Title, parties, date and recitals.
2. Definitions.
3. Operative clauses, numbered.
4. Boilerplate: notices, assignment, entire agreement, severability, counterparts, governing law.
5. Signature blocks, with witnesses where appropriate.
6. Schedules, if needed.

The folder `README.md` carries the explanation: when to use, key clauses, Kenyan law notes, execution notes and pitfalls. Do not put commentary inside the template itself, except short optional-clause notes that the drafter must see and delete.

## Drafting rules

- **Plain English.** Write for a smart reader who is not a lawyer. Prefer the active voice.
- **One idea per clause.** If a clause contains "and" joining two obligations, split it.
- **Define once.** Defined terms are in quotes and bold on first use, then capitalised.
- **Be precise about money.** State the currency (KES), the amount in figures and words for material sums, and whether VAT is inclusive.
- **Be precise about time.** Use "days" and state whether they are calendar or business days.
- **Be precise about law.** Cite the Act by name and year. Add the section where it helps. Never cite a repealed Act (for example, do not cite NHIF; use SHIF).
- **No hidden waivers.** Do not draft a clause that purports to remove a statutory right. Explain the statutory floor in the README instead.
- **Optional clauses are labelled.** Use `[Optional: ...]` and say when to delete it.

## Placeholders

- Fields go in double square brackets: `[[Employer name]]`.
- One field per bracket. Do not join two fields in one bracket.
- Do not leave square brackets in a signed document; the README and the draft banner say so.
- Use consistent field names across templates: `[[Party A legal name]]`, `[[Effective date]]`, `[[Governing law]]`.

### Filled example (`example.yaml`)

Every template has an `example.yaml` with a fictional value for each text placeholder, so readers can see how a completed document reads. advocates.ke shows it beside the blank template.

- Use clearly fictional details: invented organisations (for example Mfano Technologies Limited), `.example` email domains, `+254 700 000 000`, `P.O. Box 00000-00100`, registration numbers such as `PVT-EXAMPLE01`. Never a real person, company, ID number or account.
- A placeholder that is only a number (`[[3]]`) already holds the suggested figure and needs no entry.
- Where one label repeats with different meanings (signature blocks), give a list; values fill the occurrences in order.
- Keep the example consistent with the clauses and the law: dates in order, salaries and notice periods above statutory minimums.
- The example is part of the reviewed text: changing it after sign-off breaks the review lock.

## Formatting

- Markdown is the source of truth. Use `#` once for the document title, `##` for clause groups, and `###` sparingly.
- Number clauses manually: `1.`, `1.1`, `1.2`. Do not rely on markdown list numbering for legal numbering.
- Use `-` for genuine lists inside a clause.
- Keep lines short enough to review in a diff.
- No tables in `template.md` unless the table is part of the document (for example, a schedule of equipment). The builder does not yet render markdown tables.

## Kenya-specific checks

Every template must address, where relevant:

- the governing statute and any recent amendment
- licensing or registration (for example, ODPC registration, NTSA, BRS)
- statutory deductions and contributions
- stamp duty and whether the instrument must be stamped
- execution: signature, witness, company seal, commissioner for oaths
- electronic signature and counterpart clauses
- dispute forum: courts, ELRC, Rent Tribunal, arbitral tribunal or ODPC
- data protection where personal data is processed

## Prohibited content

- Text copied from a commercial template library, a paid precedent bank, or a client file.
- US or UK boilerplate presented as Kenyan law.
- "This is legal advice" or any wording that creates an advocate–client relationship.
- Names, ID numbers, phone numbers or addresses of real people.
- Guarantees of enforceability or tax outcomes.
- Clauses that purport to oust the jurisdiction of a statutory court or tribunal.

## Versioning

- `version` follows semantic versioning: `0.x.y` for drafts, `1.0.0` for the first advocate-reviewed release.
- A substantive legal change bumps the minor version. Typos and formatting bump the patch.
- Every substantive change updates `updated` and, for reviewed templates, returns `review_status` to `draft` until the reviewer signs off again with a new `reviewed_on`, `review_due` and `reviewed_checksum`.

## Starter templates and high-risk documents

- A `starter` template keeps the exact notice block at the top of `template.md`:

  `> **Starter template — not reviewed by an advocate.** This is a starting point, not legal advice. Have a Kenyan advocate review and adapt it before you use it. Find an advocate: https://advocates.ke/find`

- The build removes that notice from the Word body because the cover page and banner carry it. The `.md` asset keeps it.
- A reviewed template must remove the starter notice before sign-off. The validator rejects a reviewed template that still contains it.
- `high_risk: true` covers founder, shareholder, ESOP, term-sheet and similar documents. A high-risk template is `guide_only` unless it is `advocate_reviewed`, `high_risk_cleared: true` and has a `high_risk_clearance_ref`.

## Distribution and section 34

- `distribution: download` means the document is safe to download and fill without an advocate. Use it for commercial, employment and data-protection documents that are not restricted by section 34 of the Advocates Act.
- `distribution: guide_only` means the page explains the document and routes the reader to an advocate. It is the default for Property, Family and Litigation categories.
- A Property, Family or Litigation template may become `download` only if it is `advocate_reviewed`, with `section_34_cleared: true`, a `section_34_clearance_ref` pointing to written advice, and a `section_34_scope` that states exactly what was cleared. The template's `not_for` must mirror that scope. Do not rely on a category label alone; the advice must classify the specific document.
- A tenancy agreement is not automatically safe to self-serve. The advice letter must decide whether the specific instrument falls within section 34, and should cover stamp duty, registration of longer leases, the Rent Restriction Act (Cap. 296) and business premises (Cap. 301).

## Accessibility

- Downloadable Word files use Times New Roman 11pt, 1.5 line spacing and highlighted placeholders.
- Documents should remain readable when printed in black and white. Do not rely on colour alone to convey meaning.

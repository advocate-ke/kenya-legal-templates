# Review process

A template is only useful if a Kenyan advocate will put their name to it. The review is the product.

Read [legal-verification.md](legal-verification.md) before starting a review. It records what has been checked against primary sources and what remains open.

## Starter publication

A low-risk template may be published as `starter` before an advocate review. A starter template:

- carries the not-reviewed disclaimer cover page, banner and footer;
- has no reviewer name, LSK number or review date;
- carries a “have an advocate review this” call to action;
- is not described as advocate-reviewed;
- remains `starter` until a named advocate signs it off; and
- may be downloaded from a tagged release.

High-risk categories (Property, Family, Litigation, founder/shareholder/ESOP/term-sheet material) stay `guide_only` until the advice letter clears them. A starter template is never a substitute for the advocate review.

## Roles

- **Drafter** — prepares the template and the folder README.
- **Technical reviewer** — checks frontmatter, placeholders, build output and statutory citations.
- **Advocate reviewer** — a Kenyan advocate with a current LSK practising certificate. Checks legal effect, enforceability and execution formalities.
- **Maintainer** — merges, tags the release and updates the public index.

One person may hold more than one role, except that the advocate reviewer must be independent of the drafter for a `1.0.0` release.

## Status transitions

```text
draft -> technical review -> advocate review -> advocate_reviewed
```

A template can move back to `draft` at any time if the law changes or a material error is found.

## Checklist

### Drafter

- [ ] Original text; no copied third-party precedent.
- [ ] Frontmatter validates.
- [ ] Every field is a `[[placeholder]]`.
- [ ] The README covers when to use, key clauses, Kenyan law, execution and pitfalls.
- [ ] `example.yaml` is plainly fictional, consistent with the clauses (dates, notice periods, amounts) and lawful as filled in. The website shows it as a filled example of the template.
- [ ] Optional clauses are labelled.
- [ ] The template says it is not legal advice.

### Technical reviewer

- [ ] `python scripts/validate.py` passes.
- [ ] `python scripts/build_docx.py` produces a readable Word file.
- [ ] Placeholders are highlighted and nothing is left unformatted.
- [ ] Statute names, years and sections are correct and current.
- [ ] No personal data, secrets or third-party text.

### Advocate reviewer

- [ ] The parties, recitals and definitions match the intended transaction.
- [ ] Obligations are clear, mutual where intended, and enforceable.
- [ ] Statutory floors are respected (notice, leave, deductions, data subject rights).
- [ ] Restrictive covenants are reasonable in scope, duration and geography.
- [ ] Dispute forum is correct and not ousted.
- [ ] Execution formalities are stated: signature, witness, seal, oath, stamp duty.
- [ ] Tax treatment and registration duties are flagged, not guessed.
- [ ] Anything that must be prepared by an advocate under section 34 of the Advocates Act is routed to an advocate.
- [ ] `distribution` is `download` only if the document is safe to self-serve. Otherwise it is `guide_only`.
- [ ] For a restricted-category download, the text is `advocate_reviewed`, `section_34_scope` states the cleared scope, and `not_for` mirrors it.
- [ ] A high-risk document is `guide_only` unless it is `advocate_reviewed`, `high_risk_cleared: true` and has a `high_risk_clearance_ref`.
- [ ] The starter notice has been removed from a reviewed template.
- [ ] The disclaimer is adequate.

When the review is complete, update the frontmatter:

```yaml
review_status: advocate_reviewed
reviewed_by: "Advocate full name"
lsk_number: "P.000/00000/00"
practice_year: "2026"
reviewed_on: "2026-11-30"
review_due: "2027-11-30"
reviewed_checksum: "<run python3 scripts/checksum.py templates/<slug>>"
updated: "2026-11-30"
```

`practice_year` is the LSK practising year the reviewer held at the time of review. Certificates expire on 31 December, so check the current year roster. `reviewed_checksum` locks everything the advocate approved: the template body, the folder README (Kenyan law notes, execution notes, pitfalls), the filled example (`example.yaml`) and the legal metadata (`title`, `category`, `practice_areas`, `review_triggers`, `statutes`, `version`, `summary`, `when_to_use`, `not_for`, `distribution` and the `section_34_*` fields). CI fails if any of them changes while the template is still marked reviewed. Record the checksum last, after every other field is final. If a change is approved, record a new checksum and a new `reviewed_on`; if it is not, set `review_status: draft` first.

For a restricted-category download, also record the scope cleared by the written advice:

```yaml
section_34_cleared: true
section_34_clearance_ref: "Advice dated 2026-12-01, paragraph 12"
section_34_scope: "residential, short fixed term, unregistered"
```

The template's `not_for` must mirror that scope. The clearance is tied to the checked-in text: if the checksum changes, the clearance falls away with the review.

## Reviewer agreement

The reviewer is engaged by advocates.ke under a written agreement. The agreement must:

- assign copyright in the reviewer's edits to advocates.ke, or grant a CC0-compatible licence, so the reviewed text can be published under CC0;
- consent to the name credit on the template;
- state that no advocate–client relationship arises with anyone who downloads or uses a template;
- require the reviewer to check the current practising certificate and record the practising year;
- confirm professional indemnity cover for template review;
- approve the wording of the cover note below.

### Where the credit appears

The review credit is printed on a separate first page of the Word file, headed "About this template — delete this page before you use it". It never appears on the contract pages or in the page footer, because people fill in and sign these documents: a signed agreement must not look as if the reviewer reviewed it, and edited copies must not carry the credit. The footer shows only the template version and the licence.

The cover note says, with the template's details filled in (see `cover_note_lines` in `scripts/build_docx.py`):

> [Title], version [x.y.z].
> Reviewed by [Name], Advocate (LSK [number], practising year [year]), on [date]. Next review due [date].
> The review covers this version exactly as published at advocates.ke/templates/[slug]. Once you edit or fill in the document, it is no longer the reviewed text, and the reviewer has not reviewed your version.
> This template is general information, not legal advice. Using it does not create an advocate–client relationship with the reviewer or with advocates.ke. For advice on your situation, have an advocate review your final document.
> Released under CC0 1.0.

Do not describe the review as “independent” on the site. Say “Reviewed by [Name], Advocate”. Advocates.ke pays the reviewer, so the honest claim is a named review, not independence.

## Statutory watch

The optional discovery fields `display_title`, `short_description` and
`search_terms` also form part of the review checksum. They must describe the
template's actual scope; the website does not maintain a separate hard-coded
list of marketing names or aliases.

Review the corpus at least every 12 months, and immediately after:

- the Finance Act and any tax or levy changes
- employment law amendments (NSSF, SHIF, housing levy, leave, wages)
- data protection regulations and ODPC guidance
- land, stamp duty and registration changes, including stamp duty and registration of leases
- controlled tenancies (Rent Restriction Act, Cap. 296) and business premises (Cap. 301)
- company law amendments

Record the change in the template's `version` and `updated`. If the change is material, set the status back to `draft` and clear the review fields until an advocate re-reviews it. The `review_due` date is a reminder, not a substitute for this check.

## Release

1. All checks pass in CI.
2. `dist/index.json` is regenerated.
3. Tag the release: `v0.1.0`, `v0.2.0`, `v1.0.0`.
4. Publish the Word files and the markdown on the public site.
5. Announce only the templates that are `advocate_reviewed`.

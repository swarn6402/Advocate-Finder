# CONTEXT.md

## 1. Product Context

Advocate Finder helps users find relevant advocates based on information such as location, legal need, and other profile attributes. This repository currently focuses on the Bihar advocate data layer; it does not implement the full product experience.

The target Advocate Finder product is advocate-centered. Cases are the underlying official evidence used to construct an advocate profile. Future advocate profiles should use verified evidence for years or periods of representation where officially supportable, total cases, pending/disposed/unknown case status, case-type distribution, year-wise case history, official disposal/nature information, explicitly supported outcome categories, case duration where the required dates exist, case activity/history, and source/provenance information.

The future "Advocate Accountability" score out of 100 is not implemented and should not be designed until official case-data availability, coverage completeness, outcome support, and evidence-quality limitations are established. The score must never be presented as an objective measurement of legal ability or as proof that one advocate is legally better than another.

## 2. Data-Layer Responsibility

The data layer is responsible for source discovery, document acquisition, extraction, cleaning, normalization, validation, deduplication, storage/output, and data provenance.

The sanctity of data is paramount. Production data must come only from official, authoritative, verifiable sources. Do not use dummy data, synthetic production data, fabricated data, guessed values, assumed factual values, AI/LLM-generated factual values, unverified advocate-case relationships, or cooked/manually altered factual data. If an official source does not provide a field, leave it unavailable or unknown.

Examples:

- Bar/enrollment year must not automatically be treated as first year of court representation.
- A disposed case must not automatically be treated as a win or loss.
- Name similarity must not establish an advocate-case relationship.
- Shared source documents must not establish an advocate-case relationship unless the source explicitly does so.
- Missing dates must remain missing.
- Unsupported statistics must not be manufactured.

Test fixtures may use representative/sample values only for testing parser behavior. They must never be presented or exported as real production data.

## 3. Current Scope

Immediate: 7-8 prominent Bihar districts for the first working product dataset.

Long-term: all 38 Bihar districts. The current `config.py` district mapping should be checked for the remaining district before the all-district rollout.

## 4. Source Strategy

Primary source: official eCourts / Bihar District Court websites.

Document path:

```text
District Court
-> Documents
-> Pleaders and Bar Association
-> Advocate-related documents
```

Important known document: `List of Advocate registered in Case Information System`.

Do not assume every district has identical documents or formatting. The implementation should be robust to reasonable variation.

Verified case-level source capability, not yet implemented: Patna District Court `Case Status -> Search by Advocate` at:

```text
https://patna.dcourts.gov.in/case-status-search-by-advocate/
```

This source was manually inspected through the official Patna District Court website. The workflow requires Court Complex, search method, advocate name or Bar Code, Pending/Disposed/Both, and CAPTCHA. The official advocate-search result page was manually verified to expose serial number, Case Type, Case Number, Case Year, Petitioner versus Respondent, Advocate, and View/case-detail access.

The individual official case-detail page was manually verified to expose:

- Case details: Case Type, Filing Number, Filing Date, Registration Number, Registration Date, CNR Number.
- Case status: First Hearing Date, Decision Date, Case Status, Nature of Disposal, Court Number and Judge.
- Advocate/party information: petitioner and advocate, respondent and advocate.
- Case history: Registration Number, Judge, Business On Date, Hearing Date, Purpose of hearing.

The official Patna case detail therefore provides explicit evidence connecting an advocate to a specific case. This has been manually verified for Patna only; do not claim that the same fields or workflow have been verified for all Bihar districts.

The official advocate-search workflow uses CAPTCHA. The project must not solve or defeat CAPTCHA automatically, bypass CAPTCHA, circumvent access controls, evade authentication/session controls, or use questionable workarounds to defeat anti-automation mechanisms. The engineering goal is to determine a legitimate and technically appropriate acquisition workflow. Possible legitimate mechanisms may be investigated later, but must be verified rather than assumed. During source investigation, document CAPTCHA presence, JavaScript requirements, session requirements, pagination/load-more behavior, network/request behavior, rate limits or other restrictions, and any official/authorized access mechanisms. Do not claim that an automated acquisition mechanism exists until it has been technically verified.

## 5. Important Architectural Decision

The pilot is not a separate scraper. It is a configurable subset of the future 38-district pipeline.

District selection is configuration/data-driven through `DISTRICT_SETS` and `PILOT_DISTRICTS` in `config.py`.

## 6. Data Flow

Implemented advocate pipeline:

```text
district selection
-> advocate category URL construction
-> advocate document discovery
-> PDF download
-> PDF text extraction
-> row normalization
-> validation
-> deduplication
-> CSV/JSON output
```

Implemented legacy document pipeline:

```text
district discovery
-> public document/category discovery
-> HTML record parsing
-> deduplication
-> CSV/JSON output
```

Planned but not implemented: richer validation, incremental updates, database integration, API integration, and verification workflows.

Target / next-stage case intelligence flow, not yet implemented:

```text
official advocate registry
-> advocate identity
-> official Case Status: Search by Advocate
-> advocate's case list
-> individual official case details
-> case history
-> orders/judgments where required
-> normalized case records
-> verified Advocate ↔ Case relationships
-> advocate-level aggregation
-> advocate profile / visualizations
-> future accountability score
```

The first implementation goal for this next stage is one advocate -> complete verified case extraction. Do not optimize for scale before correctness.

## 7. Data Model

Current advocate fields:

- `district`
- `advocate_name`
- `bar_registration_number`
- `mobile_number`
- `email`
- `source_website`
- `source_category_url`
- `source_document_url`
- `source_document_title`
- `source_document_date`
- `retrieved_at`
- `raw_text`

Fields unavailable from official source documents remain empty. Do not invent profile fields from product vision alone.

## 8. Provenance

Every normalized advocate record should, where practical, be traceable back to district, source website, source document, document date, and retrieval date. The current `AdvocateRecord` stores these values directly.

For future case intelligence, every factual value and derived metric must be traceable to underlying verified official source records. Preserve the original source URL/document/page wherever practical, retrieval/access metadata, and raw source information needed for reprocessing/debugging. Normalize data without destroying the original official value. Preserve official `Nature of Disposal` rather than reducing every disposal to won/lost. Won/lost classifications must only be made when supported by explicit official evidence.

## 9. Pilot Districts

The pilot district set is defined once in `config.py`:

- Patna
- Gaya
- Aurangabad
- Buxar
- Madhubani
- Saharsa
- Saran
- East Champaran

These districts are present in the repository's existing `DISTRICTS` mapping and were selected after checking the live Pleaders and Bar Association category for advocate-like documents. Switch from pilot to all districts with:

```bash
python main.py --pipeline advocates --district-set all
```

## 10. Known Limitations

- The repository has an offline pytest baseline under `tests/` using representative local HTML/PDF fixtures.
- Existing generated output and logs are local artifacts and are ignored by git.
- Some district advocate documents are forms, panel lists, or bar association lists rather than full CIS advocate lists.
- PDF text extraction can be imperfect, especially with wrapped names or irregular tables.
- `pypdf` is pinned to `6.14.2` because real pilot fixtures showed `4.3.1` produced materially worse/no parseable text for current source PDFs.
- Scanned PDFs without a text layer are not handled.
- The currently implemented advocate-list pipeline does not use CAPTCHA-protected workflows.

## 11. Future Work

Potential future work may include all 38 districts, better data quality validation, incremental updates, database integration, API integration, additional advocate attributes from legitimate sources, and verification workflows.

Do not implement these merely because they appear in this section.

Next-stage development strategy:

1. Select a known advocate from the verified Patna advocate registry.
2. Legitimately perform the official Search by Advocate workflow.
3. Obtain the advocate's case-list results.
4. Determine how the result data is technically delivered.
5. Extract the case-list fields.
6. Follow individual View links/details.
7. Extract case details and case history.
8. Preserve official source/provenance for every record.
9. Validate extracted output against the official website.
10. Only after one advocate is correctly extracted should the implementation be scaled to more Patna advocates.
11. Only after Patna is proven should the approach be generalized to additional districts.

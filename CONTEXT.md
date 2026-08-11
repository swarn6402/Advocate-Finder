# CONTEXT.md

## 1. Product Context

Advocate Finder helps users find relevant advocates based on information such as location, legal need, and other profile attributes. This repository currently focuses on the Bihar advocate data layer; it does not implement the full product experience.

## 2. Data-Layer Responsibility

The data layer is responsible for source discovery, document acquisition, extraction, cleaning, normalization, validation, deduplication, storage/output, and data provenance.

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
- No CAPTCHA-protected workflows are used.

## 11. Future Work

Potential future work may include all 38 districts, better data quality validation, incremental updates, database integration, API integration, additional advocate attributes from legitimate sources, and verification workflows.

Do not implement these merely because they appear in this section.

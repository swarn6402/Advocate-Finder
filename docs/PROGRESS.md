# Advocate Finder Bihar Data Pipeline - Progress Record

Last updated: 2026-08-11

## Change Log

| Date | Change | Notes |
| --- | --- | --- |
| 2026-08-11 | Corrected Bihar long-term district count in current docs from 37 to 38. | Current `config.py` still contains 37 district URLs and needs the remaining district verified before all-district rollout. |
| 2026-08-10 | Added parser/data-quality baseline tests. | Added offline fixtures, pinned `pypdf==6.14.2`, verified `9 passed / 0 failed`, and restored the 8-district pilot baseline. |
| 2026-08-08 | Prepared repository for pilot collaboration. | Added advocate pilot pipeline, config-driven pilot district set, README/context/agent docs, PR template, and legacy README preservation. |

## Summary

The repository is pilot-ready for the Bihar advocate data pipeline. It uses official eCourts / Bihar District Court sources and currently supports an 8-district advocate-list pilot using the same configurable architecture intended for the 38-district rollout.

## Current Scope

Pilot districts:

- Patna
- Gaya
- Aurangabad
- Buxar
- Madhubani
- Saharsa
- Saran
- East Champaran

Long-term scope: all 38 Bihar districts. The current `config.py` mapping contains 37 district URLs and should be checked for the remaining district before the all-district rollout.

## Source Strategy

Primary source:

```text
official Bihar District Court websites
-> Documents
-> Pleaders and Bar Association
-> advocate-related PDFs
```

No unrelated external lawyer directories are used.

## Implemented Pipeline

```text
district selection
-> advocate category URL construction
-> advocate document discovery
-> PDF download
-> PDF text extraction
-> advocate row parsing
-> validation
-> deduplication
-> CSV/JSON output
```

Raw downloaded PDFs are stored separately from normalized output.

## Output Files

Pilot output:

```text
output/advocates_pilot.csv
output/advocates_pilot.json
output/raw/advocate_documents/
```

These are generated artifacts and should not be committed unless the team explicitly decides to share a dataset artifact through git.

## Current Advocate Schema

| Field | Description | Notes |
| --- | --- | --- |
| `district` | Bihar district name | From configured district metadata. |
| `advocate_name` | Parsed advocate name | Required for exported records. |
| `bar_registration_number` | Bar/enrollment registration number | Empty when missing or not parseable. |
| `mobile_number` | Mobile number from source PDF | Empty when absent. |
| `email` | Email from source PDF | Empty when absent. |
| `source_website` | District Court website URL | Provenance. |
| `source_category_url` | Pleaders/Bar Association category URL | Provenance. |
| `source_document_url` | Source PDF URL | Provenance. |
| `source_document_title` | Title shown on District Court document page | Provenance. |
| `source_document_date` | Document date shown by source page | Empty when absent. |
| `retrieved_at` | UTC retrieval timestamp | Set at scrape time. |
| `raw_text` | Raw parsed PDF row text | Preserved for debugging/reprocessing. |

Missing factual values are left empty. The pipeline does not fabricate advocate attributes.

## Latest Verified Pilot Baseline

Command:

```bash
python main.py --pipeline advocates --district-set pilot
```

Verified result:

| Metric | Count |
| --- | ---: |
| Districts processed | 8 |
| Documents found/downloaded | 13 |
| Document failures | 0 |
| Records extracted | 11,061 |
| Unique records exported | 10,296 |
| Duplicates removed | 765 |

Records by district:

| District | Exported records |
| --- | ---: |
| Patna | 3,688 |
| Gaya | 1,230 |
| Aurangabad | 846 |
| Buxar | 928 |
| Madhubani | 977 |
| Saharsa | 744 |
| Saran | 1,783 |
| East Champaran | 100 |

## Test Baseline

Offline tests were added under `tests/`.

Command:

```bash
python -m pytest
```

Latest verified result:

```text
9 passed / 0 failed
```

Covered behaviors:

- Advocate document discovery from local HTML fixture.
- Normal advocate-list PDF extraction.
- Wrapped names from real PDFs.
- Missing/irregular registration values.
- Current deduplication rule.
- Zero-row documents.
- Image-only/no-text documents.
- Malformed text input.
- Local PDF-to-`AdvocateRecord` integration path.

## Data-Quality Baseline

Latest lightweight inspection of `output/advocates_pilot.csv`:

| Check | Result |
| --- | ---: |
| CSV rows | 10,296 |
| JSON rows | 10,296 |
| Empty names | 0 |
| Missing registration numbers | 183 |
| Missing mobile numbers | 5,092 |
| Missing emails | 7,891 |
| Unexpected district values | 0 |
| Malformed source/category URLs | 0 |
| Duplicate district + registration keys after export | 0 |
| Duplicate district + name keys after export | 732 |
| Suspicious names with registration/email-like remnants | 131 |

Duplicate names are not automatically errors because different advocates can share names. Registration-based duplicate handling remains the current deterministic rule.

## Important Findings

- `pypdf` is pinned to `6.14.2`. Real pilot fixtures showed `pypdf==4.3.1` produced materially worse extraction and broke the parser baseline.
- Some official PDFs are forms, association summaries, or image-only documents and validly produce zero advocate rows.
- Some source rows contain irregular registration values that the current parser does not fully separate from names.
- No OCR, database, API layer, or external data source has been added.

## Known Limitations

- Scanned/image-only PDFs are not parsed.
- Irregular registration formats need a future parsing decision.
- Wrapped PDF text is handled for observed fixtures, but other layouts may need additional targeted tests.
- Generated datasets are local artifacts unless the team decides on an artifact-sharing process.

## How To Run

Install:

```bash
cd "D:\Ecourts scraper"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run tests:

```bash
python -m pytest
```

Run pilot:

```bash
python main.py --pipeline advocates --district-set pilot
```

## Recommended Next Engineering Step

Add a small data-quality report command that reads `output/advocates_pilot.csv` and emits the baseline checks above deterministically for every pilot run.

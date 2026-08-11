# Advocate Finder - Bihar Advocate Data Pipeline

This repository builds the Bihar advocate data layer for Advocate Finder.

## Current Objective

Build a working pilot dataset from official eCourts / District Court advocate data for 7-8 prominent Bihar districts. The pilot is a configurable subset of the eventual 38-district pipeline, not a separate implementation.

## Long-Term Objective

Extend the same pipeline to all 38 Bihar districts and the advocates working in those districts.

## Current Data Source

The project uses official eCourts / Bihar District Court sources:

```text
Bihar
-> District
-> District Court website
-> Documents
-> Pleaders and Bar Association
-> Advocate list / relevant advocate document
```

The known high-value document title is `List of Advocate registered in Case Information System`. Districts do not all use the same title or PDF format.

## Current Status

Pilot scope: configured in `config.py` as `PILOT_DISTRICTS`.

Long-term scope: all 38 Bihar districts. The current `DISTRICTS` mapping should be checked for the remaining district before the all-district rollout.

Implemented:

- Existing public document metadata scraper for Bihar district court pages.
- Advocate pilot pipeline for configured district sets.
- Advocate document discovery from the Pleaders and Bar Association category.
- PDF download to `output/raw/advocate_documents/`.
- Text extraction with `pypdf`.
- First-pass advocate row normalization to CSV/JSON.
- Deterministic deduplication by district and bar registration number when available.
- Console/log summary with district, document, record, failure, and duplicate counts.

Pending:

- Better handling for scanned PDFs or irregular tables.
- Database/API integration.
- Full 38-district verification.

## Architecture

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

The older document metadata pipeline remains available:

```text
district discovery
-> document/category discovery
-> HTML record parsing
-> deduplication
-> CSV/JSON output
```

## Repository Structure

```text
advocate_scraper.py      Advocate-list pilot scraper.
config.py                District URLs, district sets, paths, request settings.
exporter.py              CSV/JSON exporters.
main.py                  CLI entry point.
models.py                CaseRecord and AdvocateRecord dataclasses.
parser.py                HTML parsing, PDF text row parsing, normalization helpers.
scraper.py               Existing public document metadata scraper.
utils.py                 Logging, text cleanup, path helpers.
requirements.txt         Python dependencies.
CONTEXT.md               Persistent product/data-layer context.
AGENTS.md                Instructions for future coding agents.
docs/LEGACY_README.md    Original README preserved verbatim.
docs/PROGRESS.md         Shareable project progress record and data schema.
tests/                   Offline pytest suite with representative parser fixtures.
```

Generated files are written under `output/` and logs under `logs/`; both are ignored by git.

## Setup

Use Python 3.10 or later.

```bash
cd "D:\Ecourts scraper"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Pilot Execution

Run the 8-district advocate pilot:

```bash
python main.py --pipeline advocates --district-set pilot
```

Run one district:

```bash
python main.py --pipeline advocates --district Patna
```

Apply an export cap for a small smoke test:

```bash
python main.py --pipeline advocates --district Patna --limit 20
```

Outputs:

```text
output/advocates_pilot.csv
output/advocates_pilot.json
output/raw/advocate_documents/
logs/scraper.log
```

The command prints a summary covering processed districts, found/downloaded/failed documents, extracted records, exported records, duplicates removed, and output paths.

## Existing Document Scraper

The pre-existing document metadata scraper is still available:

```bash
python main.py --pipeline documents --limit 150
python main.py --pipeline documents --district Patna --limit 50
```

It exports:

```text
output/cases.csv
output/cases.json
```

## Tests And Checks

Run the offline parser/data-quality baseline tests:

```bash
pytest
```

If the `pytest` script is not on PATH in your local Python install, use:

```bash
python -m pytest
```

Run the compile check:

```bash
python -m compileall .
```

Run a smoke scrape:

```bash
python main.py --pipeline advocates --district Patna --limit 20
```

Inspect generated output:

```bash
dir output
python -c "import csv; rows=list(csv.DictReader(open('output/advocates_pilot.csv', encoding='utf-8'))); print(len(rows)); print(rows[0])"
```

## Adding Another District

Add or verify the district in `DISTRICTS`.

To include it in the pilot, add only its district name to `PILOT_DISTRICTS`. Do not add district-specific scraper branches.

To run every configured district:

```bash
python main.py --pipeline advocates --district-set all
```

## Data Quality

Source provenance:

- Each normalized advocate row stores district, source website, category URL, PDF URL, document title, document date, retrieval timestamp, and raw parsed row text.

Normalization:

- Extracted fields are currently advocate name, bar registration number, mobile number, and email where present in the PDF text.

Validation:

- Rows without an advocate name are rejected.
- Missing mobile/email/bar registration values are left empty.

Duplicate handling:

- Primary key: district plus bar registration number.
- Fallback key: district plus advocate name plus source document URL.

Known limitations:

- Some district PDFs are scanned or formatted irregularly.
- Some documents are forms or panel lists rather than full CIS advocate lists.
- PDF text extraction can split names across lines; `raw_text` is preserved for review.
- No AI or guessed enrichment is used for missing factual fields.

## Collaboration Workflow

```text
main
  ->
feature/<short-description>
  ->
Pull Request
  ->
review
  ->
merge
```

Engineers should create a feature branch, make focused changes, avoid committing generated datasets unless explicitly intended, run checks before opening a PR, describe what changed, describe how it was tested, and mention known limitations.

PR checklist:

- Tests/checks pass.
- No secrets committed.
- No unrelated changes.
- Data/source changes documented.
- README/context updated if necessary.

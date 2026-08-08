# Bihar eCourts Public Document Scraper

This project is a Python scraper for public Bihar district court websites.

The scraper collects a small, representative data set. It does not try to collect all court data.

The project is built for a take-home assignment. It shows site study, navigation, parsing, data cleanup, error handling, logging, and export.

The text in this file uses a simplified technical style. Sentences are short. Each section has one clear purpose.

## 1. Project Goal

The goal is to collect public court document records from Bihar district court websites.

The output is:

- `output/cases.csv`
- `output/cases.json`
- `logs/scraper.log`

The data set has records from public document pages. These pages have downloadable PDF files.

The data set is not a full live case-history data set.

## 2. Important Result of Site Study

The first task was to inspect the website.

The Bihar eCourts portal is an index page. It links to district court websites.

The district court websites have two types of public pages:

- Public document pages.
- Search forms for case status, court orders, and cause lists.

The search forms use CAPTCHA.

The scraper does not solve CAPTCHA. It does not bypass CAPTCHA. It does not automate CAPTCHA-protected searches.

Because of this, the scraper uses only public pages that are available without CAPTCHA.

## 3. What the Scraper Collects

The scraper collects records from pages such as:

- `document-category/circular-notices/`
- `document-category/notification/`
- some `/document/...` detail pages

These pages usually have tables. Each table row can contain:

- a document title
- a document date
- a PDF link

The scraper exports one record for each valid table row or document detail page.

## 4. What the Scraper Does Not Collect

The scraper does not export website navigation links.

It does not export these pages as records:

- `case-status-search-by-case-number`
- `court-orders-search-by-order-date`
- `cause-list-*`
- `document-category/...` page links
- menu links
- sitemap links
- help pages
- manual pages

The scraper can visit category pages. But it does not treat category links as records.

## 5. Why Some Case Fields Are Empty

The assignment schema has case fields such as:

- `case_number`
- `case_year`
- `case_type`
- `case_status`
- `filing_date`
- `next_hearing_date`
- `disposal_date`
- `party_names`
- `advocate_name`
- `cnr_number`
- `fir_number`

Most public document rows do not show these values.

The scraper leaves these fields empty when the source page does not show them.

This is intentional.

The scraper does not infer a value from a title unless the title clearly contains that value.

For example:

- `Circular Order no. 02 of 2026` is an order number.
- It is not a case number.
- The scraper puts this value in `document_number`.
- It leaves `case_number` empty.

## 6. Added Document Fields

The original schema is case-oriented. The public source data is document-oriented.

For that reason, the project keeps the original fields and adds document fields.

The added fields are:

- `document_title`
- `document_date`
- `document_type`
- `document_number`

These fields make the data more honest.

They prevent document metadata from being put into incorrect case fields.

## 7. Data Schema

### 7.1 Original Case Fields

| Field | Meaning | When It Is Filled |
| --- | --- | --- |
| `district` | Bihar district name. | Always, when known from the crawl list. |
| `court_name` | Specific court name. | Usually empty. The public row does not give it. |
| `case_number` | Case number. | Only when the title has a clear case reference. |
| `case_year` | Year from the case number. | Only when `case_number` is found. |
| `case_type` | Civil, Criminal, or Bail. | Only when `case_number` is found. |
| `case_status` | Pending or disposed status. | Empty. The public document rows do not show it. |
| `filing_date` | Case filing date. | Empty. The public document rows do not show it. |
| `next_hearing_date` | Next hearing date. | Empty. The public document rows do not show it. |
| `disposal_date` | Disposal date. | Empty. The public document rows do not show it. |
| `party_names` | Parties in the case. | Only if the title has a clear `X vs Y` pattern. |
| `advocate_name` | Advocate name. | Empty. The public document rows do not show it. |
| `source_url` | Page where the record was found. | Always. |
| `scraped_at` | UTC time when the run started. | Always. |
| `cnr_number` | CNR number. | Empty. The public document rows do not show it. |
| `fir_number` | FIR number. | Empty. The public document rows do not show it. |
| `document_link` | Direct PDF link. | Always for exported rows. |

### 7.2 Added Document Fields

| Field | Meaning | When It Is Filled |
| --- | --- | --- |
| `document_title` | Title from the public table or detail page. | Always for exported rows. |
| `document_date` | Date shown in the public row or title. | When a date exists. |
| `document_type` | Type such as Notice, Order, Judgment, Cause List, or Bail. | When the title has a clear type word. |
| `document_number` | Order or notice number. | When the title explicitly gives one. |

## 8. Project Structure

```text
Bihar eCourts Public Judicial Document Scraper/
    main.py
    scraper.py
    parser.py
    models.py
    exporter.py
    config.py
    utils.py
    requirements.txt
    README.md
    output/
        cases.csv
        cases.json
    logs/
        scraper.log
```

## 9. File Descriptions

### 9.1 `main.py`

This file is the program entry point.

It does these steps:

1. Read command-line arguments.
2. Start logging.
3. Create the scraper.
4. Run the scraper.
5. Export records to CSV.
6. Export records to JSON.
7. Print final log messages.

Important function:

- `main()`

Important command:

```bash
python main.py --limit 150
```

You can also scrape one district:

```bash
python main.py --district Araria --limit 10
python main.py --district Patna --limit 100
```

### 9.2 `scraper.py`

This file controls the scrape process.

It does not parse fields by itself. It calls functions from `parser.py`.

It does these steps:

1. Get the Bihar portal page.
2. Verify district links.
3. Use the configured district list.
4. Fetch each district homepage.
5. Discover public document pages.
6. Fetch document pages.
7. Follow pagination up to the configured limit.
8. Send HTML to the parser.
9. Deduplicate records by document link.
10. Stop when the target record count is reached.

Important class:

- `BiharEcourtsScraper`

Important methods:

- `scrape()`
- `_scrape_record_page()`
- `_load_districts()`
- `_get()`

`_get()` handles HTTP requests, retries, timeouts, and HTTP errors.

### 9.3 `parser.py`

This file converts HTML into structured data.

It has three main responsibilities.

First, it finds district links from the Bihar portal page.

Second, it finds public document pages on a district homepage.

Third, it parses actual document records from table rows or document detail pages.

Important functions:

- `parse_district_links()`
- `parse_record_page_links()`
- `parse_document_records()`
- `parse_next_page()`

Important helper functions:

- `_find_document_link()`
- `_is_public_record_title()`
- `_record_from_entry()`
- `_extract_case_number()`
- `_extract_date()`
- `_extract_case_type()`
- `_extract_document_type()`
- `_extract_document_number()`
- `_extract_parties()`

The parser rejects pages that are not records.

The parser also rejects known non-record material, such as manuals and management tools.

### 9.4 `models.py`

This file defines the data model.

It has one dataclass:

- `CaseRecord`

The class stores all fields for one exported row.

The method `to_dict()` converts a record to a dictionary.

CSV and JSON export use this dictionary.

### 9.5 `exporter.py`

This file writes the final data set.

It exports:

- CSV
- JSON

Important functions:

- `export_csv()`
- `export_json()`

The file also defines `FIELDNAMES`.

`FIELDNAMES` controls the CSV column order.

### 9.6 `config.py`

This file stores configuration values.

It includes:

- output paths
- log path
- Bihar portal URL
- request timeout
- retry count
- backoff time
- target record count
- user agent
- Bihar district URLs
- maximum pages per category

Important values:

- `TARGET_RECORDS = 150`
- `REQUEST_TIMEOUT = 20`
- `MAX_RETRIES = 3`
- `MAX_PAGES_PER_CATEGORY = 5`

### 9.7 `utils.py`

This file has shared helper functions.

Important functions:

- `setup_logging()`
- `clean_text()`
- `ensure_parent()`

`setup_logging()` writes logs to the console and to `logs/scraper.log`.

`clean_text()` removes extra whitespace.

`ensure_parent()` creates parent folders before export.

### 9.8 `requirements.txt`

This file lists package dependencies.

Current dependencies:

- `requests`
- `beautifulsoup4`

### 9.9 `output/`

This folder has scraper outputs.

Files:

- `cases.csv`
- `cases.json`

These files are generated when you run the scraper.

### 9.10 `logs/`

This folder has runtime logs.

File:

- `scraper.log`

The log shows each major scrape step.

## 10. How the Scraper Works

This section shows the full scraper flow.

### Step 1: Start the Program

Run this command:

```bash
python main.py --limit 150
```

`main.py` reads the limit.

Then it starts logging.

Then it creates a `BiharEcourtsScraper` object.

If `--district` is set, `main.py` gives that district name to the scraper.

### Step 2: Discover Districts

The scraper requests the Bihar eCourts portal page.

It parses district links from that page.

It uses this step as a site check.

Then it uses the configured district list from `config.py`.

This makes the scraper stable if the portal markup changes.

### Step 3: Fetch District Homepages

The scraper loops through the configured Bihar district URLs.

For each district, it fetches the homepage.

The homepage is not exported as a record.

It is only used to find public document pages.

### Step 4: Discover Public Record Pages

The parser scans district homepage links.

It keeps links that point to:

- `/document-category/...`
- `/document/...`

It rejects known non-record categories.

Examples of rejected categories:

- `management-tools`
- `performance-measurement-report`
- `rules-and-regulations`
- `statistical-reports`
- `pleaders-and-bar-association`

### Step 5: Fetch Record Pages

The scraper fetches each discovered record page.

If the page has pagination, the scraper follows the `Next` link.

It stops after `MAX_PAGES_PER_CATEGORY` pages.

The default value is 5.

### Step 6: Parse Records

The parser looks for rows in tables inside the `main` page content.

For each row, it tries to find:

- the title cell
- the date cell
- a PDF link

The row becomes a record only if it has a valid title and a document link.

The parser also checks the title for record-related words.

Examples:

- `order`
- `notice`
- `judgment`
- `cause list`
- `bail`
- `hearing`
- `civil`
- `criminal`

### Step 7: Normalize Fields

The parser extracts only source-supported values.

It extracts:

- `document_title`
- `document_date`
- `document_type`
- `document_number`
- `case_number`, only when the title has a clear case number
- `case_year`, only from a real case number
- `case_type`, only when there is a real case number
- `party_names`, only from a clear `X vs Y` pattern

It does not guess missing fields.

### Step 8: Deduplicate Records

The scraper uses `document_link` as the deduplication key.

If two pages link to the same PDF, only one row is exported.

### Step 9: Stop at the Target Count

The scraper stops when it reaches the target count.

The default target is 150 records.

You can change it with:

```bash
python main.py --limit 50
```

You can also limit the scrape to one district:

```bash
python main.py --district Patna
```

In this mode, the same record limit applies.

For example, this command exports at most 10 records from Araria:

```bash
python main.py --district Araria --limit 10
```

### Step 10: Export Data

The exporter writes:

- `output/cases.csv`
- `output/cases.json`

The console log shows when each export starts and completes.

## 11. Logging

The project logs important steps.

Logs go to:

- the console
- `logs/scraper.log`

The logs show:

- scrape start
- district discovery
- URL fetch attempts
- successful fetch status and byte count
- category discovery
- page fetches
- parsing counts
- pagination
- record count progress
- export start
- export completion

Example log messages:

```text
Starting Bihar eCourts public document scrape with limit=150
District discovery complete: 37 districts queued
Category discovery complete for Araria: 2 pages
Parsed 5 records from https://araria.dcourts.gov.in/document-category/circular-notices/
Exporting 150 records to CSV
Scrape finished successfully with 150 records
```

## 12. Install the Project

Use Python 3.10 or later.

Go to the project folder:

```bash
cd "D:\Ecourts scraper\Bihar eCourts Public Judicial Document Scraper"
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 13. Run the Scraper

Run the standard scrape:

```bash
python main.py --limit 150
```

Run the standard scrape with the default limit:

```bash
python main.py
```

Run a small test:

```bash
python main.py --limit 10
```

Run one district:

```bash
python main.py --district Patna
```

Run one district with a smaller limit:

```bash
python main.py --district Araria --limit 10
```

Run all districts with a different limit:

```bash
python main.py --limit 100
```

The command prints progress logs.

The command writes the output files.

If the district name is not valid, the scraper stops.

It prints a helpful error with the available district names.

## 14. Verify the Output

Check that the files exist:

```bash
dir output
```

Check the first rows:

```bash
python - << "PY"
import csv

with open("output/cases.csv", newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

print(len(rows))
print(rows[0])
PY
```

Check that all exported rows have PDF links:

```bash
python - << "PY"
import csv

with open("output/cases.csv", newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

print(all(row["document_link"].lower().endswith(".pdf") for row in rows))
PY
```

## 15. Why HTTP Requests Are Used

The public document pages are server-rendered HTML.

They do not need browser automation.

`requests` is enough to fetch the pages.

`BeautifulSoup` is enough to parse the HTML.

Playwright would add complexity without a benefit for this public data path.

## 16. Why CAPTCHA Is Not Automated

The live case search forms use CAPTCHA.

CAPTCHA is a security control.

This project does not bypass security controls.

Because of this, the scraper does not collect full live case histories.

It collects public downloadable document records instead.

This is a correct engineering choice for a take-home assignment.

## 17. Error Handling

The scraper has error handling at the page level.

If one page fails, the scraper logs the failure.

Then it continues with the next page or district.

The scraper uses:

- request timeouts
- retry attempts
- backoff between retries
- warnings for skipped pages

One failed page does not stop the full run.

## 18. Data Quality Rules

The scraper uses conservative data rules.

It follows these rules:

1. Do not create records from navigation links.
2. Do not use a category page as a record.
3. Do not use a menu label as a record.
4. Do not put order numbers into `case_number`.
5. Do not put notice numbers into `case_number`.
6. Do not set `court_name` from the district name.
7. Do not set `case_type` unless a real case number is present.
8. Leave missing fields empty.
9. Keep document metadata in document fields.
10. Export only records with a document link.

## 19. Known Limitations

This scraper has limits by design.

It does not collect all Bihar court records.

It does not collect CAPTCHA-protected case details.

It does not read PDF text.

It uses only the metadata visible on public HTML pages.

Some public documents are administrative documents.

Some rows do not have full case metadata.

Some district websites can change their page layout.

The scraper handles many layout changes, but it cannot handle all future changes.

## 20. Possible Improvements

These are possible future improvements.

They are not part of the current scope.
- Add a human-assisted Playwright mode for CAPTCHA-protected case searches while  respecting the site's access controls.
- Add tests with saved HTML fixtures.
- Add PDF text extraction for selected documents.
- Add a stricter allowlist of document categories.
- Add command-line options for district selection.
- Add a dry-run mode.
- Add a summary report after export.
- Add structured JSON logs.

Do not add these features unless the assignment asks for them.

## 21. Interview Questions and Answers

### Question: What does this scraper collect?

It collects public document records from Bihar district court websites.

Each exported row has a public PDF link.

### Question: Does it collect live case status?

No.

Live case status search uses CAPTCHA.

The scraper does not automate CAPTCHA.

### Question: Why are many case fields empty?

The public document rows do not show those fields.

The scraper leaves missing fields empty.

It does not guess.

### Question: Why did you add document fields?

The source data is document-oriented.

The assignment schema is case-oriented.

The added fields keep document metadata in correct columns.

### Question: Why is `court_name` empty?

The public table rows usually do not show a specific court name.

The district name is not the same as the court name.

The scraper does not guess it.

### Question: Why is an order number not a case number?

An order number identifies a document or circular.

A case number identifies a case.

They are different values.

The scraper stores order numbers in `document_number`.

### Question: Why use `requests` instead of Playwright?

The public document pages are normal HTML pages.

They do not need JavaScript execution for the data path used here.

HTTP requests are simpler and more reliable for this scope.

### Question: How does the scraper avoid duplicate records?

It uses the PDF URL as the deduplication key.

If two pages link to the same PDF, only one record is exported.

### Question: What happens if a page fails?

The scraper logs a warning.

Then it continues with the next page.

One failed page does not stop the run.

### Question: What is the most important design decision?

The most important decision is to avoid CAPTCHA-protected flows.

The scraper uses only public document pages that do not need CAPTCHA.

### Question: What would you improve with more time?

I would add tests with saved HTML fixtures.

I would also add PDF text extraction if the assignment allowed it.

## 22. Commands Summary

Install:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run:

```bash
python main.py --limit 150
```

Run one district:

```bash
python main.py --district Patna
```

Run one district with a limit:

```bash
python main.py --district Araria --limit 10
```

Compile check:

```bash
python -m compileall .
```

View outputs:

```bash
dir output
```

## 23. Final Notes

This project favors correctness over volume.

It does not force unavailable data into the schema.

It documents why some fields are empty.

It keeps the code modular.

It logs each major step.

It produces a clean, reviewable data set.

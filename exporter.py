"""Export records to CSV and JSON."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from models import AdvocateRecord, CaseRecord
from utils import ensure_parent


FIELDNAMES = [
    "district",
    "court_name",
    "case_number",
    "case_year",
    "case_type",
    "case_status",
    "filing_date",
    "next_hearing_date",
    "disposal_date",
    "party_names",
    "advocate_name",
    "source_url",
    "scraped_at",
    "cnr_number",
    "fir_number",
    "document_link",
    "document_title",
    "document_date",
    "document_type",
    "document_number",
]

ADVOCATE_FIELDNAMES = [
    "district",
    "advocate_name",
    "bar_registration_number",
    "mobile_number",
    "email",
    "source_website",
    "source_category_url",
    "source_document_url",
    "source_document_title",
    "source_document_date",
    "retrieved_at",
    "raw_text",
]


def export_csv(records: list[CaseRecord], path: Path) -> None:
    ensure_parent(path)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        for record in records:
            writer.writerow(record.to_dict())


def export_json(records: list[CaseRecord], path: Path) -> None:
    ensure_parent(path)
    with path.open("w", encoding="utf-8") as file:
        json.dump([record.to_dict() for record in records], file, ensure_ascii=False, indent=2)


def export_advocates_csv(records: list[AdvocateRecord], path: Path) -> None:
    ensure_parent(path)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=ADVOCATE_FIELDNAMES)
        writer.writeheader()
        for record in records:
            writer.writerow(record.to_dict())


def export_advocates_json(records: list[AdvocateRecord], path: Path) -> None:
    ensure_parent(path)
    with path.open("w", encoding="utf-8") as file:
        json.dump([record.to_dict() for record in records], file, ensure_ascii=False, indent=2)

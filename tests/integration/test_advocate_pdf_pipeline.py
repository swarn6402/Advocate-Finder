from __future__ import annotations

from pathlib import Path

from advocate_scraper import AdvocateEcourtsScraper
from parser import parse_advocate_pdf_text


PDFS = Path(__file__).resolve().parents[1] / "fixtures" / "pdfs"


def test_fixture_pdf_to_advocate_records_pipeline() -> None:
    scraper = AdvocateEcourtsScraper(logger=_NullLogger())
    pdf_bytes = (PDFS / "patna_advocate_list.pdf").read_bytes()

    text = scraper._extract_pdf_text(pdf_bytes)
    records = parse_advocate_pdf_text(
        text,
        district="Patna",
        source_website="https://patna.dcourts.gov.in/",
        source_category_url="https://patna.dcourts.gov.in/document-category/pleaders-and-bar-association/",
        source_document_url="https://example.test/patna_advocate_list.pdf",
        source_document_title="List of Advocate registered in Case Information System",
        source_document_date="2025-01-10",
        retrieved_at="2026-08-10T00:00:00+00:00",
    )

    assert len(records) > 100
    assert records[0].advocate_name == "Raj Keshery Kumar"
    assert records[0].source_website == "https://patna.dcourts.gov.in/"
    assert records[0].source_document_title == "List of Advocate registered in Case Information System"


class _NullLogger:
    def info(self, *args, **kwargs) -> None:
        pass

    def warning(self, *args, **kwargs) -> None:
        pass

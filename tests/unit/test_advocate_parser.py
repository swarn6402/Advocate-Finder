from __future__ import annotations

from pathlib import Path

import pytest
from pypdf import PdfReader

from advocate_scraper import AdvocateEcourtsScraper
from models import AdvocateRecord
from parser import parse_advocate_document_links, parse_advocate_pdf_text


FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
PDFS = FIXTURES / "pdfs"


def _pdf_text(name: str, *, pages: int | None = None) -> str:
    reader = PdfReader(str(PDFS / name))
    selected_pages = reader.pages if pages is None else reader.pages[:pages]
    return "\n".join(page.extract_text() or "" for page in selected_pages)


def _parse(text: str, *, district: str = "Patna") -> list[AdvocateRecord]:
    return parse_advocate_pdf_text(
        text,
        district=district,
        source_website=f"https://{district.casefold().replace(' ', '')}.dcourts.gov.in/",
        source_category_url="https://example.test/document-category/pleaders-and-bar-association/",
        source_document_url="https://example.test/source.pdf",
        source_document_title="Fixture advocate list",
        source_document_date="2025-01-10",
        retrieved_at="2026-08-10T00:00:00+00:00",
    )


def test_discovers_advocate_pdf_links_from_category_html() -> None:
    html = (FIXTURES / "html" / "patna_pleaders_category.html").read_text(encoding="utf-8")

    documents = parse_advocate_document_links(
        html,
        category_url="https://patna.dcourts.gov.in/document-category/pleaders-and-bar-association/",
    )

    assert len(documents) == 1
    assert documents[0]["title"] == "List of Advocate registered in Case Information System"
    assert documents[0]["date"] == "2025-01-10"
    assert documents[0]["url"].endswith("2025082395.pdf")


def test_normal_advocate_extraction_populates_required_fields() -> None:
    records = _parse(_pdf_text("patna_advocate_list.pdf", pages=1), district="Patna")

    assert records
    first = records[0]
    assert first.advocate_name == "Raj Keshery Kumar"
    assert first.bar_registration_number == "BR/1048/1998"
    assert first.district == "Patna"
    assert first.source_category_url
    assert first.source_document_url
    assert first.source_document_title
    assert first.retrieved_at
    assert first.raw_text == "1 Raj Keshery Kumar BR/1048/1998"
    assert all(record.advocate_name for record in records)


def test_line_wrapped_names_are_coalesced_when_row_continues_before_mobile_and_registration() -> None:
    records = _parse(_pdf_text("madhubani_wrapped_names.pdf", pages=1), district="Madhubani")

    assert records[0].raw_text.startswith("1 Revati Raman Jha")
    assert records[0].advocate_name == "Revati Raman Jha"
    assert records[0].mobile_number == "9931069372"
    assert records[0].email == "revatiramanadvocate@gmail.com"
    assert records[0].bar_registration_number == "BR/2194/2006"


def test_missing_or_irregular_registration_does_not_crash_or_get_fabricated() -> None:
    records = _parse(_pdf_text("saharsa_irregular_missing_registration.pdf"), district="Saharsa")

    target = next(record for record in records if record.raw_text.startswith("413 Ranjana Kumari I "))
    assert target.advocate_name == "Ranjana Kumari I"
    assert target.mobile_number == "9430500376"
    assert target.bar_registration_number is None


def test_deduplication_key_keeps_one_duplicate_registration_and_keeps_nearby_non_duplicate() -> None:
    scraper = AdvocateEcourtsScraper(logger=_NullLogger())
    original = _record("Patna", "Asha Kumari", "BR/100/2020", "doc-a.pdf")
    duplicate = _record("Patna", "Asha K.", "BR/100/2020", "doc-b.pdf")
    different_district = _record("Gaya", "Asha Kumari", "BR/100/2020", "doc-c.pdf")
    no_registration_same_name_different_doc = _record("Patna", "Asha Kumari", None, "doc-d.pdf")

    retained = []
    seen = set()
    for record in [original, duplicate, different_district, no_registration_same_name_different_doc]:
        key = scraper._dedupe_key(record)
        if key in seen:
            continue
        seen.add(key)
        retained.append(record)

    assert retained == [original, different_district, no_registration_same_name_different_doc]


@pytest.mark.parametrize(
    "fixture_name",
    [
        "buxar_zero_row_form.pdf",
        "buxar_image_only_bar_associations.pdf",
    ],
)
def test_zero_row_documents_return_empty_results(fixture_name: str) -> None:
    assert _parse(_pdf_text(fixture_name), district="Buxar") == []


def test_malformed_or_incomplete_text_returns_empty_results() -> None:
    text = "Advocate Name Mobile No. Email Bar Regn. No.\nnot a numbered row\nBR/123/2020"

    assert _parse(text) == []


def _record(
    district: str,
    name: str,
    registration: str | None,
    document_url: str,
) -> AdvocateRecord:
    return AdvocateRecord(
        district=district,
        advocate_name=name,
        bar_registration_number=registration,
        mobile_number=None,
        email=None,
        source_website="https://example.test/",
        source_category_url="https://example.test/category/",
        source_document_url=document_url,
        source_document_title="Fixture",
        source_document_date=None,
        retrieved_at="2026-08-10T00:00:00+00:00",
        raw_text=name,
    )


class _NullLogger:
    def info(self, *args, **kwargs) -> None:
        pass

    def warning(self, *args, **kwargs) -> None:
        pass

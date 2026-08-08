"""Data models used by the scraper."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Optional


@dataclass(slots=True)
class CaseRecord:
    district: str
    court_name: Optional[str]
    case_number: Optional[str]
    case_year: Optional[str]
    case_type: Optional[str]
    case_status: Optional[str]
    filing_date: Optional[str]
    next_hearing_date: Optional[str]
    disposal_date: Optional[str]
    party_names: Optional[str]
    advocate_name: Optional[str]
    source_url: str
    scraped_at: str
    cnr_number: Optional[str] = None
    fir_number: Optional[str] = None
    document_link: Optional[str] = None
    document_title: Optional[str] = None
    document_date: Optional[str] = None
    document_type: Optional[str] = None
    document_number: Optional[str] = None

    def to_dict(self) -> dict[str, Optional[str]]:
        return asdict(self)


@dataclass(slots=True)
class AdvocateRecord:
    district: str
    advocate_name: str
    bar_registration_number: Optional[str]
    mobile_number: Optional[str]
    email: Optional[str]
    source_website: str
    source_category_url: str
    source_document_url: str
    source_document_title: str
    source_document_date: Optional[str]
    retrieved_at: str
    raw_text: str

    def to_dict(self) -> dict[str, Optional[str]]:
        return asdict(self)

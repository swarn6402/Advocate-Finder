"""Advocate-list scraper for Bihar District Court Pleaders/Bar documents."""

from __future__ import annotations

import io
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from pypdf import PdfReader

from config import (
    ADVOCATE_DOCUMENT_CATEGORY,
    BACKOFF_SECONDS,
    DISTRICTS,
    DISTRICT_SETS,
    MAX_RETRIES,
    RAW_DOWNLOAD_DIR,
    REQUEST_TIMEOUT,
    USER_AGENT,
)
from models import AdvocateRecord
from parser import parse_advocate_document_links, parse_advocate_pdf_text
from utils import ensure_parent


class AdvocateScraperError(RuntimeError):
    """Raised when advocate scraping cannot continue."""


@dataclass(slots=True)
class AdvocateScrapeSummary:
    districts_requested: list[str] = field(default_factory=list)
    districts_processed: list[str] = field(default_factory=list)
    documents_found: int = 0
    documents_downloaded: int = 0
    documents_failed: list[dict[str, str]] = field(default_factory=list)
    records_extracted: int = 0
    records_valid: int = 0
    duplicates_removed: int = 0
    records_by_district: dict[str, int] = field(default_factory=dict)
    output_csv: str | None = None
    output_json: str | None = None


class AdvocateEcourtsScraper:
    def __init__(
        self,
        logger: logging.Logger,
        *,
        district_set: str = "pilot",
        district_name: str | None = None,
        raw_download_dir: Path = RAW_DOWNLOAD_DIR,
    ) -> None:
        self.logger = logger
        self.district_set = district_set
        self.district_name = district_name.strip() if district_name else None
        self.raw_download_dir = raw_download_dir
        self.summary = AdvocateScrapeSummary()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/pdf",
                "Accept-Language": "en-US,en;q=0.9",
            }
        )

    def scrape(self) -> list[AdvocateRecord]:
        districts = self._select_districts()
        self.summary.districts_requested = list(districts)
        retrieved_at = datetime.now(timezone.utc).isoformat()
        records: list[AdvocateRecord] = []
        seen: set[str] = set()

        self.logger.info("Beginning advocate pilot pipeline for %s districts", len(districts))
        for district, base_url in districts.items():
            category_url = self._category_url(base_url)
            self.logger.info("District %s: fetching advocate category %s", district, category_url)
            try:
                html = self._get_text(category_url)
            except AdvocateScraperError as exc:
                self._record_document_failure(district, category_url, str(exc))
                continue

            documents = parse_advocate_document_links(html, category_url=category_url)
            self.summary.documents_found += len(documents)
            self.summary.districts_processed.append(district)
            self.logger.info("District %s: found %s advocate-related documents", district, len(documents))

            for document in documents:
                document_url = str(document["url"])
                title = str(document["title"])
                self.logger.info("District %s: downloading document %s", district, title)
                try:
                    pdf_bytes = self._get_bytes(document_url)
                    self._write_raw_pdf(district, document_url, pdf_bytes)
                    self.summary.documents_downloaded += 1
                    text = self._extract_pdf_text(pdf_bytes)
                except AdvocateScraperError as exc:
                    self._record_document_failure(district, document_url, str(exc))
                    continue

                parsed_records = parse_advocate_pdf_text(
                    text,
                    district=district,
                    source_website=base_url,
                    source_category_url=category_url,
                    source_document_url=document_url,
                    source_document_title=title,
                    source_document_date=document.get("date"),
                    retrieved_at=retrieved_at,
                )
                self.summary.records_extracted += len(parsed_records)
                self.logger.info(
                    "District %s: extracted %s advocate rows from %s",
                    district,
                    len(parsed_records),
                    title,
                )

                for record in parsed_records:
                    key = self._dedupe_key(record)
                    if key in seen:
                        self.summary.duplicates_removed += 1
                        continue
                    seen.add(key)
                    records.append(record)
                    self.summary.records_valid += 1
                    self.summary.records_by_district[district] = (
                        self.summary.records_by_district.get(district, 0) + 1
                    )

        self.logger.info(
            "Advocate scrape complete: districts=%s documents_found=%s records=%s duplicates=%s",
            len(self.summary.districts_processed),
            self.summary.documents_found,
            self.summary.records_valid,
            self.summary.duplicates_removed,
        )
        return records

    def _select_districts(self) -> dict[str, str]:
        if self.district_name:
            district_lookup = {name.casefold(): name for name in DISTRICTS}
            requested_key = self.district_name.casefold()
            if requested_key not in district_lookup:
                available = ", ".join(sorted(DISTRICTS))
                raise AdvocateScraperError(
                    f"Unknown district '{self.district_name}'. Use one of these district names: {available}"
                )
            district = district_lookup[requested_key]
            self.logger.info("Single district advocate mode enabled: %s", district)
            return {district: DISTRICTS[district]}

        if self.district_set not in DISTRICT_SETS:
            available_sets = ", ".join(sorted(DISTRICT_SETS))
            raise AdvocateScraperError(
                f"Unknown district set '{self.district_set}'. Use one of: {available_sets}"
            )

        selected = {}
        for district in DISTRICT_SETS[self.district_set]:
            if district not in DISTRICTS:
                raise AdvocateScraperError(f"Configured district is missing from DISTRICTS: {district}")
            selected[district] = DISTRICTS[district]
        self.logger.info("District set enabled: %s (%s districts)", self.district_set, len(selected))
        return selected

    def _category_url(self, base_url: str) -> str:
        return f"{base_url.rstrip('/')}/document-category/{ADVOCATE_DOCUMENT_CATEGORY}/"

    def _get_text(self, url: str) -> str:
        return self._request(url).text

    def _get_bytes(self, url: str) -> bytes:
        return self._request(url).content

    def _request(self, url: str) -> requests.Response:
        last_error: Exception | None = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = self.session.get(url, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_error = exc
                self.logger.warning("Fetch attempt %s/%s failed for %s: %s", attempt, MAX_RETRIES, url, exc)
                time.sleep(BACKOFF_SECONDS * attempt)
        raise AdvocateScraperError(str(last_error))

    def _write_raw_pdf(self, district: str, document_url: str, pdf_bytes: bytes) -> None:
        filename = Path(urlparse(document_url).path).name or "document.pdf"
        path = self.raw_download_dir / self._safe_name(district) / filename
        ensure_parent(path)
        path.write_bytes(pdf_bytes)

    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:  # pypdf raises several parser-specific exceptions.
            raise AdvocateScraperError(f"Could not extract PDF text: {exc}") from exc

    def _record_document_failure(self, district: str, url: str, error: str) -> None:
        self.logger.warning("District %s: failed document/category %s: %s", district, url, error)
        self.summary.documents_failed.append({"district": district, "url": url, "error": error})

    def _dedupe_key(self, record: AdvocateRecord) -> str:
        if record.bar_registration_number:
            return f"{record.district.casefold()}:{record.bar_registration_number.casefold()}"
        return f"{record.district.casefold()}:{record.advocate_name.casefold()}:{record.source_document_url}"

    def _safe_name(self, value: str) -> str:
        return "".join(char.lower() if char.isalnum() else "_" for char in value).strip("_")

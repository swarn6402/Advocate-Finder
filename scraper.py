"""HTTP scraper for public Bihar district court pages."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

import requests

from config import (
    BACKOFF_SECONDS,
    BIHAR_PORTAL_URL,
    DISTRICTS,
    MAX_PAGES_PER_CATEGORY,
    MAX_RETRIES,
    REQUEST_TIMEOUT,
    TARGET_RECORDS,
    USER_AGENT,
)
from models import CaseRecord
from parser import parse_district_links, parse_document_records, parse_next_page, parse_record_page_links


class ScraperError(RuntimeError):
    """Raised when an expected scraping step cannot be completed."""


class BiharEcourtsScraper:
    def __init__(
        self,
        logger: logging.Logger,
        target_records: int = TARGET_RECORDS,
        district_name: str | None = None,
    ) -> None:
        self.logger = logger
        self.target_records = target_records
        self.district_name = district_name.strip() if district_name else None
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def scrape(self) -> list[CaseRecord]:
        self.logger.info("Beginning scrape pipeline")
        scraped_at = datetime.now(timezone.utc).isoformat()
        districts = self._load_districts()
        districts = self._select_districts(districts)
        self.logger.info("District discovery complete: %s districts queued", len(districts))
        records: list[CaseRecord] = []
        seen_links: set[str] = set()

        for district_index, (district, base_url) in enumerate(districts.items(), start=1):
            if len(records) >= self.target_records:
                self.logger.info("Target record limit reached before next district: %s", self.target_records)
                break
            self.logger.info(
                "District %s/%s: fetching homepage for %s (%s)",
                district_index,
                len(districts),
                district,
                base_url,
            )
            try:
                homepage_html = self._get(base_url)
            except ScraperError as exc:
                self.logger.warning("Skipping district homepage %s: %s", base_url, exc)
                continue

            self.logger.info("Discovering record categories for district=%s", district)
            record_pages = parse_record_page_links(homepage_html, base_url)
            self.logger.info("Category discovery complete for %s: %s pages", district, len(record_pages))
            for page_index, page_url in enumerate(record_pages, start=1):
                if len(records) >= self.target_records:
                    self.logger.info("Target record limit reached while processing district=%s", district)
                    break
                self.logger.info(
                    "District %s: processing record page %s/%s: %s",
                    district,
                    page_index,
                    len(record_pages),
                    page_url,
                )
                for record in self._scrape_record_page(district, page_url, scraped_at):
                    if len(records) >= self.target_records:
                        break
                    key = record.document_link or f"{record.source_url}:{record.case_number}"
                    if key not in seen_links:
                        seen_links.add(key)
                        records.append(record)
                        if len(records) == 1 or len(records) % 25 == 0:
                            self.logger.info(
                                "Record count progress: %s/%s",
                                len(records),
                                self.target_records,
                            )
            self.logger.info(
                "Finished district=%s; cumulative records=%s",
                district,
                len(records),
            )

        self.logger.info("Collected %s records", len(records))
        return records

    def _select_districts(self, districts: dict[str, str]) -> dict[str, str]:
        if not self.district_name:
            return districts

        district_lookup = {name.casefold(): name for name in districts}
        requested_key = self.district_name.casefold()
        if requested_key not in district_lookup:
            available = ", ".join(sorted(districts))
            raise ScraperError(
                f"Unknown district '{self.district_name}'. "
                f"Use one of these district names: {available}"
            )

        district = district_lookup[requested_key]
        self.logger.info("Single district mode enabled: %s", district)
        return {district: districts[district]}

    def _scrape_record_page(self, district: str, page_url: str, scraped_at: str) -> list[CaseRecord]:
        records: list[CaseRecord] = []
        next_url: str | None = page_url
        pages_seen = 0

        while next_url and pages_seen < MAX_PAGES_PER_CATEGORY:
            pages_seen += 1
            self.logger.info(
                "Fetching paginated record page %s/%s for %s: %s",
                pages_seen,
                MAX_PAGES_PER_CATEGORY,
                district,
                next_url,
            )
            try:
                html = self._get(next_url)
            except ScraperError as exc:
                self.logger.warning("Skipping record page %s: %s", next_url, exc)
                break

            self.logger.info("Parsing records from %s", next_url)
            page_records = parse_document_records(
                html,
                district=district,
                page_url=next_url,
                scraped_at=scraped_at,
            )
            self.logger.info("Parsed %s records from %s", len(page_records), next_url)
            if page_records:
                records.extend(page_records)
            next_url = parse_next_page(html, next_url)
            if next_url:
                self.logger.info("Next page discovered for %s: %s", district, next_url)
            else:
                self.logger.info("No further pagination found for %s", page_url)

        self.logger.info("Completed record page %s with %s parsed records", page_url, len(records))
        return records

    def _load_districts(self) -> dict[str, str]:
        self.logger.info("Discovering Bihar district links from portal: %s", BIHAR_PORTAL_URL)
        try:
            html = self._get(BIHAR_PORTAL_URL)
        except ScraperError as exc:
            self.logger.warning("Could not refresh district list from portal: %s", exc)
            self.logger.info("Using configured district list: %s districts", len(DISTRICTS))
            return DISTRICTS

        self.logger.info("Parsing district links from portal response")
        parsed = parse_district_links(html, BIHAR_PORTAL_URL)
        if len(parsed) < 10:
            self.logger.warning("Portal district parse returned %s entries; using configured list", len(parsed))
            self.logger.info("Using configured district list: %s districts", len(DISTRICTS))
            return DISTRICTS
        self.logger.info("Verified %s district links on Bihar portal", len(parsed))
        self.logger.info("Using configured Bihar district list: %s districts", len(DISTRICTS))
        return DISTRICTS

    def _get(self, url: str) -> str:
        last_error: Exception | None = None
        for attempt in range(1, MAX_RETRIES + 1):
            self.logger.info("Fetching URL attempt %s/%s: %s", attempt, MAX_RETRIES, url)
            try:
                response = self.session.get(url, timeout=REQUEST_TIMEOUT)
                if response.status_code == 404:
                    raise ScraperError(f"404 Client Error: Not Found for url: {url}")
                response.raise_for_status()
                self.logger.info(
                    "Fetched URL successfully status=%s bytes=%s: %s",
                    response.status_code,
                    len(response.content),
                    url,
                )
                return response.text
            except ScraperError:
                raise
            except requests.RequestException as exc:
                last_error = exc
                self.logger.warning("Fetch attempt %s/%s failed for %s: %s", attempt, MAX_RETRIES, url, exc)
                time.sleep(BACKOFF_SECONDS * attempt)
        raise ScraperError(str(last_error))

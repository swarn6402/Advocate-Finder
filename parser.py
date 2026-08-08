"""HTML parsing and field normalization for public district court pages."""

from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from config import ADVOCATE_DOCUMENT_TITLE_KEYWORDS
from models import AdvocateRecord
from models import CaseRecord
from utils import clean_text


DATE_PATTERNS = (
    "%d.%m.%Y",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
)

CASE_NUMBER_RE = re.compile(
    r"\b(?:case\s*(?:no\.?|number)?|criminal\s+appeal\s+no\.?|civil\s+appeal\s+no\.?|"
    r"cr\.?\s*misc\.?|c\.?\s*w\.?\s*j\.?\s*c\.?)\s*[-:/]?\s*"
    r"([A-Z./ -]*\d+[A-Z./ -]*(?:/|\s+of\s+|-)\s*\d{4})",
    re.IGNORECASE,
)
YEAR_RE = re.compile(r"\b((?:19|20)\d{2})\b")
ORDER_NO_RE = re.compile(r"\b(?:order|notice)\s*(?:no\.?|number)?\s*[-:]?\s*([A-Z0-9./ -]+)", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
MOBILE_RE = re.compile(r"(?<!\d)(?:\+?91[-\s]?)?[6-9]\d{9}(?!\d)")
BAR_REGISTRATION_RE = re.compile(
    r"(?:\bBR\s*[-/]?\s*[A-Z]?\d+[A-Z]?(?:\s*[-/]\s*\d{2,4})+\b|\b\d{1,5}/(?:19|20)?\d{2}\b)",
    re.IGNORECASE,
)
ROW_START_RE = re.compile(r"^\s*(\d{1,5})\s+(.+)$")
DATE_TOKEN_RE = re.compile(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b")
DISALLOWED_CATEGORY_SLUGS = (
    "management-tools",
    "performance-measurement-report",
    "pleaders-and-bar-association",
    "rules-and-regulations",
    "statistical-reports",
)
DISALLOWED_TITLE_WORDS = (
    "manual",
    "case management through cis",
    "user manual",
    "rules for video conferencing",
    "sop for virtual",
)


def parse_district_links(html: str, base_url: str) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    districts: dict[str, str] = {}
    for option in soup.select("#sateist option[value]"):
        slug = clean_text(option.get("value"))
        name = clean_text(option.get_text(" "))
        if slug and name and slug != "Please Select Your District":
            districts[name] = f"https://{slug}.dcourts.gov.in/"
    for anchor in soup.select("a[href]"):
        href = anchor["href"]
        if ".dcourts.gov.in" in href:
            label = clean_text(anchor.get_text(" "))
            if label:
                districts.setdefault(label, href)
    return {name: urljoin(base_url, url) for name, url in districts.items()}


def parse_record_page_links(html: str, base_url: str) -> list[str]:
    """Return public document/category pages to visit.

    These links are crawl targets only. They are never exported as records.
    """
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    seen: set[str] = set()

    for anchor in soup.select("a[href]"):
        href = urljoin(base_url, anchor["href"])
        path = urlparse(href).path.lower()
        if not ("/document-category/" in path or "/document/" in path):
            continue
        if any(slug in path for slug in DISALLOWED_CATEGORY_SLUGS):
            continue
        if href in seen:
            continue
        seen.add(href)
        links.append(href)

    return links


def parse_advocate_document_links(html: str, *, category_url: str) -> list[dict[str, str | None]]:
    """Return advocate-related PDF documents from a Pleaders/Bar category page."""
    soup = BeautifulSoup(html, "html.parser")
    documents: list[dict[str, str | None]] = []
    seen: set[str] = set()

    for row in soup.select("main table tbody tr, main table tr"):
        cells = row.find_all("td")
        if len(cells) < 2:
            continue
        title_anchor = cells[0].find("a", href=True)
        title = clean_text(title_anchor.get_text(" ") if title_anchor else cells[0].get_text(" "))
        if not title or not _is_advocate_document_title(title):
            continue
        document_url = _find_pdf_link(row, category_url)
        if not document_url or document_url in seen:
            continue
        seen.add(document_url)
        documents.append(
            {
                "title": title,
                "date": _extract_date(clean_text(cells[1].get_text(" ")) or ""),
                "url": document_url,
                "category_url": category_url,
            }
        )

    return documents


def parse_advocate_pdf_text(
    text: str,
    *,
    district: str,
    source_website: str,
    source_category_url: str,
    source_document_url: str,
    source_document_title: str,
    source_document_date: str | None,
    retrieved_at: str,
) -> list[AdvocateRecord]:
    """Parse extractable advocate rows from a PDF text layer."""
    rows = _coalesce_numbered_rows(text)
    records: list[AdvocateRecord] = []

    for row in rows:
        parsed = _parse_advocate_row(row)
        if not parsed:
            continue
        records.append(
            AdvocateRecord(
                district=district,
                advocate_name=parsed["name"],
                bar_registration_number=parsed.get("bar_registration_number"),
                mobile_number=parsed.get("mobile_number"),
                email=parsed.get("email"),
                source_website=source_website,
                source_category_url=source_category_url,
                source_document_url=source_document_url,
                source_document_title=source_document_title,
                source_document_date=source_document_date,
                retrieved_at=retrieved_at,
                raw_text=row,
            )
        )

    return records


def parse_document_records(
    html: str,
    *,
    district: str,
    page_url: str,
    scraped_at: str,
) -> list[CaseRecord]:
    """Parse actual public document rows from a district court page."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[CaseRecord] = []
    seen: set[str] = set()

    for row in soup.select("main table tbody tr, main table tr"):
        cells = row.find_all("td")
        if len(cells) < 2:
            continue

        title_anchor = cells[0].find("a", href=True)
        title = clean_text(title_anchor.get_text(" ") if title_anchor else cells[0].get_text(" "))
        date_text = clean_text(cells[1].get_text(" ")) if len(cells) > 1 else None
        document_link = _find_document_link(row, page_url)
        if not title or not document_link or not _is_public_record_title(title):
            continue
        if document_link in seen:
            continue
        seen.add(document_link)
        records.append(
            _record_from_entry(
                district=district,
                title=title,
                document_link=document_link,
                source_url=page_url,
                scraped_at=scraped_at,
                row_date=date_text,
            )
        )

    if records:
        return records

    # Some document detail pages do not use tables; parse the main content as one
    # record only when it contains a concrete downloadable document link.
    main = soup.find("main")
    if not main:
        return []
    title_node = main.find(["h1", "h2"])
    title = clean_text(title_node.get_text(" ") if title_node else None)
    document_link = _find_document_link(main, page_url)
    if title and document_link and _is_public_record_title(title):
        return [
            _record_from_entry(
                district=district,
                title=title,
                document_link=document_link,
                source_url=page_url,
                scraped_at=scraped_at,
                row_date=None,
            )
        ]
    return []


def parse_next_page(html: str, base_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    for anchor in soup.select(".pagination a[href], a[href]"):
        text = clean_text(anchor.get_text(" "))
        if text and text.lower() == "next":
            return urljoin(base_url, anchor["href"])
    return None


def _find_document_link(node, page_url: str) -> str | None:
    for anchor in node.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        path = urlparse(href).path.lower()
        if "static/manuals" in path or "manual" in path:
            continue
        if path.endswith(".pdf") or "/document/" in path:
            return href
    return None


def _find_pdf_link(node, page_url: str) -> str | None:
    for anchor in node.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        if urlparse(href).path.lower().endswith(".pdf"):
            return href
    return None


def _is_advocate_document_title(label: str) -> bool:
    label_lower = label.lower()
    if "form" in label_lower and not any(word in label_lower for word in ("list", "code")):
        return False
    return any(keyword in label_lower for keyword in ADVOCATE_DOCUMENT_TITLE_KEYWORDS)


def _coalesce_numbered_rows(text: str) -> list[str]:
    rows: list[str] = []
    current: list[str] = []

    for raw_line in text.splitlines():
        line = clean_text(raw_line)
        if not line or _is_advocate_header_line(line):
            continue
        if ROW_START_RE.match(line):
            if current:
                rows.append(clean_text(" ".join(current)) or "")
            current = [line]
        elif current:
            current.append(line)

    if current:
        rows.append(clean_text(" ".join(current)) or "")
    return [row for row in rows if row]


def _is_advocate_header_line(line: str) -> bool:
    lowered = line.lower()
    header_words = ("sl no", "sl.", "advocate code", "name of advocate", "bar regn", "mobile no")
    return any(word in lowered for word in header_words) and not ROW_START_RE.match(line)


def _parse_advocate_row(row: str) -> dict[str, str] | None:
    match = ROW_START_RE.match(row)
    if not match:
        return None

    body = clean_text(match.group(2)) or ""
    email_match = EMAIL_RE.search(body)
    email = email_match.group(0) if email_match else None
    if email:
        body = clean_text(body.replace(email, " ")) or ""

    mobile_match = MOBILE_RE.search(body)
    mobile = mobile_match.group(0) if mobile_match else None
    if mobile:
        body = clean_text(body.replace(mobile, " ")) or ""

    registration = _extract_bar_registration(body)
    if registration:
        body = clean_text(body.replace(registration, " ")) or ""

    body = DATE_TOKEN_RE.sub(" ", body)
    body = re.sub(r"\b(?:male|female|other)\b", " ", body, flags=re.IGNORECASE)
    name = clean_text(body.strip(" -:.,"))
    if not name or len(name) < 2 or name.lower() in {"advocate", "name"}:
        return None

    parsed = {"name": name}
    if registration:
        parsed["bar_registration_number"] = clean_text(registration.upper().replace(" ", "")) or registration
    if mobile:
        parsed["mobile_number"] = mobile
    if email:
        parsed["email"] = email
    return parsed


def _extract_bar_registration(value: str) -> str | None:
    matches = list(BAR_REGISTRATION_RE.finditer(value))
    if not matches:
        return None
    return clean_text(matches[-1].group(0))


def _is_public_record_title(label: str) -> bool:
    keywords = (
        "case",
        "order",
        "judgment",
        "judgement",
        "notice",
        "cause list",
        "daily board",
        "bail",
        "criminal",
        "civil",
        "magistrate",
        "hearing",
    )
    label_lower = label.lower()
    if any(word in label_lower for word in DISALLOWED_TITLE_WORDS):
        return False
    return any(word in label_lower for word in keywords)


def _record_from_entry(
    district: str,
    title: str,
    document_link: str,
    source_url: str,
    scraped_at: str,
    row_date: str | None,
) -> CaseRecord:
    document_date = _extract_date(row_date or "") or _extract_date(title)
    case_number = _extract_case_number(title)
    case_year = _extract_year(case_number) if case_number else None
    case_type = _extract_case_type(title) if case_number else None

    return CaseRecord(
        district=district,
        court_name=None,
        case_number=case_number,
        case_year=case_year,
        case_type=case_type,
        case_status=None,
        filing_date=None,
        next_hearing_date=None,
        disposal_date=None,
        party_names=_extract_parties(title),
        advocate_name=None,
        source_url=source_url,
        scraped_at=scraped_at,
        document_link=document_link,
        document_title=title,
        document_date=document_date,
        document_type=_extract_document_type(title),
        document_number=_extract_document_number(title),
    )


def _extract_case_number(label: str) -> str | None:
    match = CASE_NUMBER_RE.search(label)
    return clean_text(match.group(1).strip(" -.,")) if match else None


def _extract_year(value: str) -> str | None:
    match = YEAR_RE.search(value)
    return match.group(1) if match else None


def _extract_date(value: str) -> str | None:
    candidates = re.findall(
        r"\b\d{1,2}[./-]\d{1,2}[./-]\d{4}\b|\b\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}\b|\b[A-Za-z]{3,9}\s+\d{1,2},\s+\d{4}\b",
        value,
    )
    for candidate in candidates:
        normalized = candidate.replace("/", "-")
        for fmt in DATE_PATTERNS:
            try:
                return datetime.strptime(normalized, fmt).date().isoformat()
            except ValueError:
                continue
    return None


def _extract_case_type(label: str) -> str | None:
    lowered = label.lower()
    if "criminal" in lowered or "cr. misc" in lowered:
        return "Criminal"
    if "civil" in lowered or "c.w.j.c" in lowered:
        return "Civil"
    if "bail" in lowered:
        return "Bail"
    return None


def _extract_document_type(label: str) -> str | None:
    lowered = label.lower()
    if "judgment" in lowered or "judgement" in lowered:
        return "Judgment"
    if "cause list" in lowered or "daily board" in lowered:
        return "Cause List"
    if "order" in lowered:
        return "Order"
    if "notice" in lowered:
        return "Notice"
    if "bail" in lowered:
        return "Bail"
    return None


def _extract_document_number(label: str) -> str | None:
    match = ORDER_NO_RE.search(label)
    if match and re.search(r"\b(?:order|notice)\s*(?:no\.?|number)\b", label, re.IGNORECASE):
        return clean_text(match.group(1).strip(" -.,"))
    return None


def _extract_parties(label: str) -> str | None:
    match = re.search(r"\b(.+?)\s+(?:v(?:s\.?|ersus)|versus)\s+(.+?)(?:\s{2,}|$)", label, re.IGNORECASE)
    if match:
        return clean_text(f"{match.group(1)} vs {match.group(2)}")
    return None

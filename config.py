"""Configuration for the Bihar eCourts scraper."""

from __future__ import annotations

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

BIHAR_PORTAL_URL = (
    "https://ecourts.gov.in/ecourts2.0//?p=dist_court/bihar"
    "&app_token=770f2a6ffb126e38171f585a192f2bf7e0cb64b946e76e6c4c9eff65379e8040"
)

REQUEST_TIMEOUT = 20
MAX_RETRIES = 3
BACKOFF_SECONDS = 1.5
TARGET_RECORDS = 150

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"
)

DISTRICTS = {
    "Araria": "https://araria.dcourts.gov.in/",
    "Aurangabad": "https://aurangabad.bih.dcourts.gov.in/",
    "Banka": "https://banka.dcourts.gov.in/",
    "Begusarai": "https://begusarai.dcourts.gov.in/",
    "Bhagalpur": "https://bhagalpur.dcourts.gov.in/",
    "Bhojpur": "https://bhojpur.dcourts.gov.in/",
    "Buxar": "https://buxar.dcourts.gov.in/",
    "Darbhanga": "https://darbhanga.dcourts.gov.in/",
    "East Champaran": "https://motihari.dcourts.gov.in/",
    "Gaya": "https://gaya.dcourts.gov.in/",
    "Gopalganj": "https://gopalganj.dcourts.gov.in/",
    "Jamui": "https://jamui.dcourts.gov.in/",
    "Jehanabad": "https://jehanabad.dcourts.gov.in/",
    "Kaimur (Bhabua)": "https://bhabua.dcourts.gov.in/",
    "Katihar": "https://katihar.dcourts.gov.in/",
    "Khagaria": "https://khagaria.dcourts.gov.in/",
    "Kishanganj": "https://kishanganj.dcourts.gov.in/",
    "Lakhisarai": "https://lakhisarai.dcourts.gov.in/",
    "Madhepura": "https://madhepura.dcourts.gov.in/",
    "Madhubani": "https://madhubani.dcourts.gov.in/",
    "Munger": "https://munger.dcourts.gov.in/",
    "Muzaffarpur": "https://muzaffarpur.dcourts.gov.in/",
    "Nalanda": "https://nalanda.dcourts.gov.in/",
    "Nawada": "https://nawada.dcourts.gov.in/",
    "Patna": "https://patna.dcourts.gov.in/",
    "Purnea": "https://purnea.dcourts.gov.in/",
    "Rohtas": "https://rohtas.dcourts.gov.in/",
    "Saharsa": "https://saharsa.dcourts.gov.in/",
    "Samastipur": "https://samastipur.dcourts.gov.in/",
    "Saran": "https://saran.dcourts.gov.in/",
    "Sheikhpura": "https://sheikhpura.dcourts.gov.in/",
    "Sheohar": "https://sheohar.dcourts.gov.in/",
    "Sitamarhi": "https://sitamarhi.dcourts.gov.in/",
    "Siwan": "https://siwan.dcourts.gov.in/",
    "Supaul": "https://supaul.dcourts.gov.in/",
    "Vaishali": "https://vaishali.dcourts.gov.in/",
    "West Champaran": "https://bettiah.dcourts.gov.in/",
}

PILOT_DISTRICTS = [
    "Patna",
    "Gaya",
    "Aurangabad",
    "Buxar",
    "Madhubani",
    "Saharsa",
    "Saran",
    "East Champaran",
]

DISTRICT_SETS = {
    "pilot": PILOT_DISTRICTS,
    "all": list(DISTRICTS),
}

ADVOCATE_DOCUMENT_CATEGORY = "pleaders-and-bar-association"
ADVOCATE_DOCUMENT_TITLE_KEYWORDS = (
    "advocate",
    "advocates",
    "bar association",
    "pleader",
    "pleaders",
)

RAW_DOWNLOAD_DIR = OUTPUT_DIR / "raw" / "advocate_documents"
ADVOCATE_OUTPUT_BASENAME = "advocates"

MAX_PAGES_PER_CATEGORY = 5

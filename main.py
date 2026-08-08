"""Command line entry point for the Bihar eCourts scraper."""

from __future__ import annotations

import argparse

from advocate_scraper import AdvocateEcourtsScraper, AdvocateScraperError
from config import ADVOCATE_OUTPUT_BASENAME, OUTPUT_DIR, TARGET_RECORDS
from exporter import export_advocates_csv, export_advocates_json, export_csv, export_json
from scraper import BiharEcourtsScraper, ScraperError
from utils import setup_logging


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape representative Bihar eCourts public records.")
    parser.add_argument(
        "--pipeline",
        choices=("documents", "advocates"),
        default="documents",
        help="Pipeline to run. Use advocates for the Bihar advocate-list pilot.",
    )
    parser.add_argument(
        "--district-set",
        choices=("pilot", "all"),
        default="pilot",
        help="Configured district set for the advocates pipeline.",
    )
    parser.add_argument("--limit", type=int, help="Maximum records to export.")
    parser.add_argument("--district", help="Optional district name to scrape, for example: Araria or Patna.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logger = setup_logging()
    logger.info(
        "Starting Bihar eCourts scrape pipeline=%s limit=%s district=%s district_set=%s",
        args.pipeline,
        args.limit or TARGET_RECORDS,
        args.district or "ALL",
        args.district_set,
    )
    if args.pipeline == "advocates":
        return run_advocate_pipeline(args, logger)

    scraper = BiharEcourtsScraper(
        logger=logger,
        target_records=args.limit or TARGET_RECORDS,
        district_name=args.district,
    )

    try:
        records = scraper.scrape()
    except ScraperError as exc:
        logger.error("%s", exc)
        return 2
    csv_path = OUTPUT_DIR / "cases.csv"
    json_path = OUTPUT_DIR / "cases.json"

    logger.info("Exporting %s records to CSV: %s", len(records), csv_path)
    export_csv(records, csv_path)
    logger.info("CSV export complete: %s", csv_path)

    logger.info("Exporting %s records to JSON: %s", len(records), json_path)
    export_json(records, json_path)
    logger.info("JSON export complete: %s", json_path)

    logger.info("Scrape finished successfully with %s records", len(records))
    return 0


def run_advocate_pipeline(args: argparse.Namespace, logger) -> int:
    scraper = AdvocateEcourtsScraper(
        logger=logger,
        district_set=args.district_set,
        district_name=args.district,
    )
    try:
        records = scraper.scrape()
    except AdvocateScraperError as exc:
        logger.error("%s", exc)
        return 2

    if args.limit and len(records) > args.limit:
        logger.info("Applying export limit to advocate records: %s of %s", args.limit, len(records))
        records = records[: args.limit]

    csv_path = OUTPUT_DIR / f"{ADVOCATE_OUTPUT_BASENAME}_{args.district_set}.csv"
    json_path = OUTPUT_DIR / f"{ADVOCATE_OUTPUT_BASENAME}_{args.district_set}.json"
    if args.district:
        safe_district = "".join(char.lower() if char.isalnum() else "_" for char in args.district).strip("_")
        csv_path = OUTPUT_DIR / f"{ADVOCATE_OUTPUT_BASENAME}_{safe_district}.csv"
        json_path = OUTPUT_DIR / f"{ADVOCATE_OUTPUT_BASENAME}_{safe_district}.json"

    logger.info("Exporting %s advocate records to CSV: %s", len(records), csv_path)
    export_advocates_csv(records, csv_path)
    logger.info("Exporting %s advocate records to JSON: %s", len(records), json_path)
    export_advocates_json(records, json_path)

    scraper.summary.output_csv = str(csv_path)
    scraper.summary.output_json = str(json_path)
    logger.info("Advocate pilot summary: %s", scraper.summary)
    print_advocate_summary(scraper.summary)
    return 0


def print_advocate_summary(summary) -> None:
    print("\nAdvocate pilot summary")
    print(f"Districts requested: {', '.join(summary.districts_requested)}")
    print(f"Districts processed: {len(summary.districts_processed)}")
    print(f"Documents found: {summary.documents_found}")
    print(f"Documents downloaded: {summary.documents_downloaded}")
    print(f"Documents failed: {len(summary.documents_failed)}")
    print(f"Records extracted: {summary.records_extracted}")
    print(f"Records valid/exported before limit: {summary.records_valid}")
    print(f"Duplicates removed: {summary.duplicates_removed}")
    print(f"Records by district: {summary.records_by_district}")
    print(f"CSV output: {summary.output_csv}")
    print(f"JSON output: {summary.output_json}")


if __name__ == "__main__":
    raise SystemExit(main())

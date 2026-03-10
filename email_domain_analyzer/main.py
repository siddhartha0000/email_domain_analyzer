#!/usr/bin/env python3
"""
Email → Company/Sector Identification Tool

Takes a list of email addresses, identifies company name and sector for each
using async web scraping (aiohttp + asyncio), and exports results to Excel.

Usage:
    python main.py --input emails.txt --output results.xlsx
    python main.py --input emails.csv --output results.xlsx --concurrency 10
"""

import argparse
import asyncio
import logging
import sys
import time

from tqdm import tqdm

from config import MAX_CONCURRENCY, KNOWN_DOMAINS
from email_parser import parse_emails, extract_domains, classify_domains
from scraper import lookup_all_domains
from enricher import enrich_domain
from exporter import export_to_excel


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )


def build_results(
    corporate_domains: dict[str, list[str]],
    free_domains: dict[str, list[str]],
    domain_data: dict[str, dict],
) -> list[dict]:
    """Map enriched domain data back to individual email addresses."""
    results: list[dict] = []

    # Corporate emails — enriched via scraping
    for domain, emails in corporate_domains.items():
        raw = domain_data.get(domain)
        if raw:
            enriched = enrich_domain(raw)
        else:
            enriched = {
                "domain": domain,
                "company_name": domain.split(".")[0].replace("-", " ").title(),
                "sector": "Unknown",
                "confidence": 0.0,
                "source": "Lookup failed",
            }

        for email in emails:
            results.append({
                "email": email,
                "domain": domain,
                "company_name": enriched["company_name"],
                "sector": enriched["sector"],
                "confidence": enriched["confidence"],
                "source": enriched["source"],
            })

    # Free / personal emails — no lookup needed
    for domain, emails in free_domains.items():
        for email in emails:
            results.append({
                "email": email,
                "domain": domain,
                "company_name": "Personal / Free Email",
                "sector": "N/A",
                "confidence": 1.0,
                "source": "Known provider",
            })

    return results


async def run(input_path: str, output_path: str, concurrency: int) -> None:
    """Main async pipeline."""
    logger = logging.getLogger(__name__)

    # Step 1: Parse emails
    print("\n[1/4] Parsing email addresses...")
    emails = parse_emails(input_path)
    if not emails:
        print("No valid email addresses found in the input file.")
        sys.exit(1)
    print(f"  Found {len(emails)} unique email(s)")

    # Step 2: Extract and classify domains
    print("[2/4] Extracting domains...")
    domain_map = extract_domains(emails)
    corporate, free = classify_domains(domain_map)
    print(f"  {len(corporate)} corporate domain(s) to look up")
    print(f"  {len(free)} free/personal provider(s) skipped")

    # Step 3: Async lookup
    print(f"[3/4] Looking up company info (concurrency={concurrency})...")
    start = time.perf_counter()

    if corporate:
        # Split into known (instant) and unknown (need scraping)
        domains_list = list(corporate.keys())
        unknown_domains = [d for d in domains_list if d not in KNOWN_DOMAINS]
        known_count = len(domains_list) - len(unknown_domains)

        if known_count:
            print(f"  {known_count} domain(s) resolved from known database (instant)")

        if unknown_domains:
            print(f"  {len(unknown_domains)} domain(s) need web lookup...")
            scraped = await lookup_all_domains(unknown_domains, concurrency)
        else:
            scraped = {}

        # Build domain_data for all corporate domains (known get a stub entry for enrich_domain)
        domain_data: dict[str, dict] = {}
        for d in domains_list:
            if d in KNOWN_DOMAINS:
                domain_data[d] = {"domain": d, "website": {}, "search": {}}
            elif d in scraped:
                domain_data[d] = scraped[d]
    else:
        domain_data = {}

    elapsed = time.perf_counter() - start
    logger.info("Lookups completed in %.1f seconds", elapsed)
    print(f"  Completed in {elapsed:.1f}s ({len(domain_data)} domain(s) resolved)")

    # Step 4: Build results and export
    print("[4/4] Exporting to Excel...")
    results = build_results(corporate, free, domain_data)
    export_to_excel(results, output_path)
    print(f"  Saved {len(results)} row(s) to {output_path}")

    # Summary
    sectors = {}
    for r in results:
        s = r["sector"]
        sectors[s] = sectors.get(s, 0) + 1

    print("\n--- Summary ---")
    print(f"Total emails processed: {len(results)}")
    print(f"Unique domains looked up: {len(corporate)}")
    print(f"Time taken: {elapsed:.1f}s")
    print("\nSector distribution:")
    for sector, count in sorted(sectors.items(), key=lambda x: -x[1]):
        print(f"  {sector}: {count}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Email → Company/Sector Identification Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example: python main.py --input emails.txt --output results.xlsx",
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to input file (.txt or .csv) containing email addresses",
    )
    parser.add_argument(
        "--output", "-o",
        default="results.xlsx",
        help="Path for output Excel file (default: results.xlsx)",
    )
    parser.add_argument(
        "--concurrency", "-c",
        type=int,
        default=MAX_CONCURRENCY,
        help=f"Max concurrent requests (default: {MAX_CONCURRENCY})",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging",
    )

    args = parser.parse_args()
    setup_logging(args.verbose)

    asyncio.run(run(args.input, args.output, args.concurrency))


if __name__ == "__main__":
    main()

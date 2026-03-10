"""Parse email addresses and extract/group by domain."""

import csv
import re
from collections import defaultdict
from pathlib import Path

from config import FREE_EMAIL_PROVIDERS

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


def parse_emails(filepath: str) -> list[str]:
    """Read email addresses from a .txt or .csv file (one per line or comma-separated)."""
    path = Path(filepath)
    emails: list[str] = []

    if path.suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                for cell in row:
                    found = EMAIL_REGEX.findall(cell.strip())
                    emails.extend(found)
    else:
        with open(path, encoding="utf-8") as f:
            for line in f:
                found = EMAIL_REGEX.findall(line.strip())
                emails.extend(found)

    # Lowercase and deduplicate while preserving order
    seen = set()
    unique: list[str] = []
    for e in emails:
        lower = e.lower()
        if lower not in seen:
            seen.add(lower)
            unique.append(lower)

    return unique


def extract_domains(emails: list[str]) -> dict[str, list[str]]:
    """Group emails by domain. Returns {domain: [email1, email2, ...]}."""
    domain_map: defaultdict[str, list[str]] = defaultdict(list)
    for email in emails:
        _, domain = email.rsplit("@", 1)
        domain_map[domain].append(email)
    return dict(domain_map)


def classify_domains(domain_map: dict[str, list[str]]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """Split domains into corporate (need lookup) and free/personal (skip lookup).

    Returns (corporate_domains, free_domains).
    """
    corporate: dict[str, list[str]] = {}
    free: dict[str, list[str]] = {}

    for domain, emails in domain_map.items():
        if domain in FREE_EMAIL_PROVIDERS:
            free[domain] = emails
        else:
            corporate[domain] = emails

    return corporate, free

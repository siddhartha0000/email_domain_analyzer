"""Extract company name and sector from scraped data."""

import re
from config import SECTOR_KEYWORDS, KNOWN_DOMAINS


def _clean_title(title: str, domain: str) -> str:
    """Clean a website title to extract a usable company name."""
    # Remove common separators — keep only the first part (usually company name)
    for sep in [" | ", " - ", " – ", " — ", " :: ", " : ", " // ", ": "]:
        if sep in title:
            title = title.split(sep)[0].strip()

    # Remove trailing generic words
    for suffix in [
        "Home", "Homepage", "Welcome", "Official Site", "Official Website",
        "Website", ".com", ".org", ".net", ".io", ".co",
    ]:
        if title.lower().endswith(suffix.lower()):
            title = title[: -len(suffix)].strip(" -–—|:")

    # Truncate if still too long
    if len(title) > 60:
        title = title[:60].rsplit(" ", 1)[0]

    return title.strip() if title.strip() else ""


def extract_company_name(website_data: dict, search_data: dict, domain: str) -> str:
    """Determine the company name from scraped sources.

    Priority:
    1. Known domains database
    2. OG site_name (most reliable)
    3. OG title
    4. Website <title> (cleaned)
    5. First DDG search result title
    6. Domain name as fallback
    """
    # Check known domains first
    if domain in KNOWN_DOMAINS:
        return KNOWN_DOMAINS[domain][0]

    # OG site name
    og_site = website_data.get("og_site_name", "").strip()
    if og_site and len(og_site) < 60:
        return og_site

    # OG title
    og_title = website_data.get("og_title", "").strip()
    if og_title:
        cleaned = _clean_title(og_title, domain)
        if cleaned:
            return cleaned

    # Website title
    title = website_data.get("title", "").strip()
    if title:
        cleaned = _clean_title(title, domain)
        if cleaned:
            return cleaned

    # First DDG title
    ddg_titles = search_data.get("titles", [])
    if ddg_titles:
        cleaned = _clean_title(ddg_titles[0], domain)
        if cleaned:
            return cleaned

    # Fallback: prettify domain
    name = domain.split(".")[0]
    return name.replace("-", " ").replace("_", " ").title()


def extract_sector(website_data: dict, search_data: dict, domain: str) -> tuple[str, float]:
    """Determine the company's sector by keyword frequency analysis.

    Returns (sector_name, confidence_score 0.0-1.0).
    """
    # Check known domains first
    if domain in KNOWN_DOMAINS:
        return KNOWN_DOMAINS[domain][1], 1.0

    # Collect all text to analyze
    texts: list[str] = []

    for key in ("title", "description", "og_title", "og_description", "text_snippet"):
        val = website_data.get(key, "")
        if val:
            texts.append(val)

    for snippet in search_data.get("snippets", []):
        texts.append(snippet)
    for title in search_data.get("titles", []):
        texts.append(title)

    combined = " ".join(texts).lower()

    if not combined.strip():
        return "Unknown", 0.0

    # Count keyword matches per sector
    sector_scores: dict[str, int] = {}
    for keyword, sector in SECTOR_KEYWORDS.items():
        pattern = r"\b" + re.escape(keyword.lower()) + r"\b"
        count = len(re.findall(pattern, combined))
        if count > 0:
            sector_scores[sector] = sector_scores.get(sector, 0) + count

    if not sector_scores:
        return "Unknown", 0.0

    # Pick sector with highest score
    best_sector = max(sector_scores, key=sector_scores.get)  # type: ignore[arg-type]
    best_score = sector_scores[best_sector]
    total = sum(sector_scores.values())

    confidence = min(1.0, best_score / max(total, 1) + 0.1 * min(best_score, 5))

    return best_sector, round(confidence, 2)


def enrich_domain(raw: dict) -> dict:
    """Process raw scraped data for a single domain into final result.

    Args:
        raw: dict with keys 'domain', 'website', 'search'

    Returns:
        dict with keys: domain, company_name, sector, confidence, source
    """
    domain = raw["domain"]
    website_data = raw.get("website", {})
    search_data = raw.get("search", {})

    # Fast path: known domain
    if domain in KNOWN_DOMAINS:
        name, sector = KNOWN_DOMAINS[domain]
        return {
            "domain": domain,
            "company_name": name,
            "sector": sector,
            "confidence": 1.0,
            "source": "Known database",
        }

    company_name = extract_company_name(website_data, search_data, domain)
    sector, confidence = extract_sector(website_data, search_data, domain)

    # Determine primary data source
    sources = []
    if website_data:
        sources.append("Website")
    if search_data.get("snippets"):
        sources.append("DuckDuckGo")
    source = " + ".join(sources) if sources else "Domain fallback"

    return {
        "domain": domain,
        "company_name": company_name,
        "sector": sector,
        "confidence": confidence,
        "source": source,
    }

"""Async web scraper using aiohttp — fetches website homepages and DuckDuckGo search results."""

import asyncio
import random
import logging
from urllib.parse import quote_plus

import aiohttp
from bs4 import BeautifulSoup

from config import (
    MAX_CONCURRENCY,
    REQUEST_TIMEOUT,
    RETRY_COUNT,
    MIN_DELAY,
    MAX_DELAY,
    get_random_ua,
)

logger = logging.getLogger(__name__)


async def _fetch(
    session: aiohttp.ClientSession,
    url: str,
    semaphore: asyncio.Semaphore,
) -> str | None:
    """Fetch a URL with retries, rate limiting, and UA rotation."""
    for attempt in range(1, RETRY_COUNT + 2):
        try:
            async with semaphore:
                # Random delay to avoid rate limiting
                await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

                headers = {"User-Agent": get_random_ua()}
                timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)

                async with session.get(url, headers=headers, timeout=timeout, ssl=False) as resp:
                    if resp.status == 200:
                        return await resp.text(errors="replace")
                    elif resp.status == 429:
                        # Rate limited — back off
                        wait = 2 ** attempt + random.random()
                        logger.warning("Rate limited on %s, waiting %.1fs", url, wait)
                        await asyncio.sleep(wait)
                    else:
                        logger.debug("HTTP %d for %s", resp.status, url)
                        return None
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            logger.debug("Attempt %d failed for %s: %s", attempt, url, exc)
            if attempt <= RETRY_COUNT:
                await asyncio.sleep(1.0 * attempt)
        except Exception as exc:
            logger.debug("Unexpected error for %s: %s", url, exc)
            return None

    return None


async def scrape_website(
    session: aiohttp.ClientSession,
    domain: str,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Scrape a domain's homepage for company info (title, meta tags, OG tags).

    Returns dict with keys: title, description, og_title, og_description, og_site_name, text_snippet.
    """
    result: dict = {}
    url = f"https://{domain}"

    html = await _fetch(session, url, semaphore)
    if not html:
        # Try http as fallback
        html = await _fetch(session, f"http://{domain}", semaphore)

    if not html:
        return result

    try:
        soup = BeautifulSoup(html, "lxml")

        # <title>
        if soup.title and soup.title.string:
            result["title"] = soup.title.string.strip()

        # <meta name="description">
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            result["description"] = meta_desc["content"].strip()

        # Open Graph tags
        for og_tag in ("og:title", "og:description", "og:site_name"):
            meta = soup.find("meta", attrs={"property": og_tag})
            if meta and meta.get("content"):
                key = og_tag.replace(":", "_")
                result[key] = meta["content"].strip()

        # Grab first ~500 chars of visible text for keyword analysis
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        result["text_snippet"] = text[:500]

    except Exception as exc:
        logger.debug("Error parsing %s: %s", domain, exc)

    return result


async def search_duckduckgo(
    session: aiohttp.ClientSession,
    domain: str,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Search DuckDuckGo HTML for company/sector info about a domain.

    Returns dict with keys: snippets (list[str]), titles (list[str]), links (list[str]).
    """
    query = quote_plus(f"{domain} company sector industry")
    url = f"https://html.duckduckgo.com/html/?q={query}"

    html = await _fetch(session, url, semaphore)
    if not html:
        return {"snippets": [], "titles": [], "links": []}

    snippets: list[str] = []
    titles: list[str] = []
    links: list[str] = []

    try:
        soup = BeautifulSoup(html, "lxml")

        # DuckDuckGo HTML results are in <div class="result">
        results = soup.select(".result__body, .result")
        for r in results[:8]:  # Top 8 results
            # Title
            title_el = r.select_one(".result__title, .result__a")
            if title_el:
                titles.append(title_el.get_text(strip=True))

            # Snippet
            snippet_el = r.select_one(".result__snippet")
            if snippet_el:
                snippets.append(snippet_el.get_text(strip=True))

            # Link
            link_el = r.select_one(".result__url, .result__a")
            if link_el:
                href = link_el.get("href", "")
                links.append(href)

    except Exception as exc:
        logger.debug("Error parsing DDG results for %s: %s", domain, exc)

    return {"snippets": snippets, "titles": titles, "links": links}


async def lookup_domain(
    session: aiohttp.ClientSession,
    domain: str,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Run both website scrape and DDG search concurrently for a single domain."""
    website_data, search_data = await asyncio.gather(
        scrape_website(session, domain, semaphore),
        search_duckduckgo(session, domain, semaphore),
    )
    return {
        "domain": domain,
        "website": website_data,
        "search": search_data,
    }


async def lookup_all_domains(
    domains: list[str],
    concurrency: int = MAX_CONCURRENCY,
) -> dict[str, dict]:
    """Look up all domains concurrently with a shared semaphore.

    Returns {domain: {website: {...}, search: {...}}}.
    """
    semaphore = asyncio.Semaphore(concurrency)

    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=3)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = [lookup_domain(session, d, semaphore) for d in domains]
        results = await asyncio.gather(*tasks, return_exceptions=True)

    domain_results: dict[str, dict] = {}
    for res in results:
        if isinstance(res, dict):
            domain_results[res["domain"]] = res
        else:
            logger.error("Domain lookup failed: %s", res)

    return domain_results

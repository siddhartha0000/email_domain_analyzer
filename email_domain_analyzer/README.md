# Email to Company/Sector Identification Tool

A high-performance, async Python tool that takes a list of email addresses and identifies the **company name** and **industry sector** for each — then exports the results to a styled Excel spreadsheet.

Built with `aiohttp` + `asyncio` for concurrent I/O, capable of processing thousands of emails efficiently without any paid or external APIs.

---

## Features

- **Async Web Scraping** — All HTTP requests use `aiohttp` with `asyncio` for non-blocking, concurrent I/O
- **Multi-Source Lookup** — Combines direct website scraping (meta tags, OG tags, `<title>`) with DuckDuckGo HTML search results
- **Domain Deduplication** — 1,000 emails from 200 domains = only 200 lookups instead of 1,000
- **Known Company Database** — 150+ popular company domains (Google, Microsoft, TCS, Flipkart, etc.) resolved instantly with zero network calls
- **Free Email Detection** — Automatically flags Gmail, Yahoo, Outlook, etc. as "Personal / Free Email"
- **Sector Classification** — Keyword frequency analysis across 15+ sectors (Technology, Finance, Healthcare, Education, etc.)
- **Styled Excel Export** — Professional output with styled headers, auto-column-width, freeze panes, and auto-filters
- **Configurable Concurrency** — Control parallel request count via CLI flag
- **Rate Limiting** — User-Agent rotation + randomized delays to avoid being blocked
- **Retry Logic** — Automatic retries with exponential backoff on failures

---

## 🎥 Demo Video

[▶ Watch the Project Demo](https://drive.google.com/file/d/1bE5o4OCPo7sSYxoot_RMLcF4FyTewadB/view?usp=sharing)

## Tech Stack

| Library | Purpose |
|---|---|
| `aiohttp` | Async HTTP client for concurrent web requests |
| `asyncio` | Python async runtime for non-blocking I/O |
| `beautifulsoup4` + `lxml` | HTML parsing — extract meta tags, titles, search snippets |
| `openpyxl` | Excel file generation with styling |
| `tqdm` | Progress bar for CLI feedback |

---

## Installation

### Prerequisites

- Python 3.11 or higher

### Setup

```bash
# 1. Clone / navigate to the project directory
cd Internship_assignment

# 2. (Optional) Create a virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Usage

### Basic Usage

```bash
python main.py --input emails.txt --output results.xlsx
```

### All Options

```bash
python main.py --input <file> --output <file> [--concurrency N] [--verbose]
```

| Flag | Short | Default | Description |
|---|---|---|---|
| `--input` | `-i` | *(required)* | Path to input file (`.txt` or `.csv`) containing email addresses |
| `--output` | `-o` | `results.xlsx` | Path for the output Excel file |
| `--concurrency` | `-c` | `20` | Maximum number of concurrent HTTP requests |
| `--verbose` | `-v` | off | Enable debug-level logging |

### Examples

```bash
# Process a text file with default settings
python main.py -i sample_emails.txt

# Process a CSV with custom output and lower concurrency
python main.py -i company_emails.csv -o company_results.xlsx -c 10

# Debug mode for troubleshooting
python main.py -i emails.txt -o results.xlsx --verbose
```

### Input Format

The tool accepts `.txt` or `.csv` files. Emails can be:
- One per line
- Comma-separated
- Mixed with other text (emails are extracted via regex)

```
john.doe@google.com
jane@microsoft.com
alice@amazon.com, bob@apple.com
```

---

## How It Works

The tool follows a 4-step pipeline:

```
                    +-------------------+
                    |  1. PARSE EMAILS  |
                    |  (email_parser)   |
                    +--------+----------+
                             |
                    +--------v----------+
                    | 2. EXTRACT DOMAINS|
                    |  Deduplicate &    |
                    |  Classify (free   |
                    |  vs corporate)    |
                    +--------+----------+
                             |
              +--------------+--------------+
              |                             |
    +---------v---------+       +-----------v-----------+
    | KNOWN DATABASE    |       | ASYNC WEB LOOKUP      |
    | (instant, 150+    |       | (aiohttp + asyncio)   |
    |  domains)         |       |                       |
    +-------------------+       | - Scrape homepage     |
              |                 | - DuckDuckGo search   |
              |                 +-----------+-----------+
              |                             |
              +-------------+---------------+
                            |
                   +--------v----------+
                   | 3. ENRICH         |
                   |  Extract company  |
                   |  name & sector    |
                   |  (enricher)       |
                   +--------+----------+
                            |
                   +--------v----------+
                   | 4. EXPORT TO XLSX |
                   |  (exporter)       |
                   +-------------------+
```

### Step 1 — Parse Emails
Reads the input file, extracts valid email addresses using regex, deduplicates them.

### Step 2 — Extract & Classify Domains
Groups emails by domain. Splits into:
- **Corporate domains** — need lookup (e.g., `google.com`, `tcs.com`)
- **Free providers** — skip lookup, flag as personal (e.g., `gmail.com`, `yahoo.com`)

### Step 3 — Async Lookup & Enrichment
For each corporate domain, runs two lookups **concurrently**:
1. **Direct website scrape** — Fetches the homepage, extracts `<title>`, `<meta description>`, Open Graph tags, and visible text
2. **DuckDuckGo HTML search** — Searches for `"{domain} company sector industry"`, parses result titles and snippets

The enricher then:
- Picks the best company name (OG site_name > OG title > page title > DDG title > domain fallback)
- Classifies the sector via keyword frequency analysis across all scraped text
- Falls back to the **known company database** (150+ entries) for popular domains that block scrapers

### Step 4 — Export
Generates a styled `.xlsx` file with columns: Email, Domain, Company Name, Sector, Confidence, Source.

---

## Sample Output

| Email | Domain | Company Name | Sector | Confidence | Source |
|---|---|---|---|---|---|
| john@google.com | google.com | Google (Alphabet Inc.) | Technology | 100% | Known database |
| alice@flipkart.com | flipkart.com | Flipkart | E-commerce / Retail | 100% | Known database |
| mike@zomato.com | zomato.com | Zomato | Food & Delivery | 100% | Known database |
| test@postman.com | postman.com | Postman | Technology | 100% | Website |
| test@canva.com | canva.com | Canva | Technology | 100% | DuckDuckGo |
| tom@gmail.com | gmail.com | Personal / Free Email | N/A | 100% | Known provider |

---

## Project Structure

```
Internship_assignment/
├── main.py              # CLI entry point — argparse, async orchestration pipeline
├── email_parser.py      # Parse emails from .txt/.csv, group by domain, classify
├── scraper.py           # Async aiohttp scraper — homepage + DuckDuckGo search
├── enricher.py          # Extract company name & sector from scraped data
├── exporter.py          # Export results to styled Excel (.xlsx)
├── config.py            # Constants, User-Agent rotation, sector keywords, known domains DB
├── requirements.txt     # Python dependencies
├── sample_emails.txt    # Sample input file for testing (26 emails)
└── README.md            # This file
```

### Module Details

| Module | Key Functions | Description |
|---|---|---|
| `main.py` | `run()`, `build_results()` | Orchestrates the 4-step pipeline with async execution |
| `email_parser.py` | `parse_emails()`, `extract_domains()`, `classify_domains()` | Input parsing, domain extraction, free/corporate split |
| `scraper.py` | `scrape_website()`, `search_duckduckgo()`, `lookup_all_domains()` | Concurrent HTTP with aiohttp, HTML parsing with BeautifulSoup |
| `enricher.py` | `extract_company_name()`, `extract_sector()`, `enrich_domain()` | Multi-source data fusion, keyword-based sector classification |
| `exporter.py` | `export_to_excel()` | Styled Excel generation with openpyxl |
| `config.py` | `KNOWN_DOMAINS`, `SECTOR_KEYWORDS`, `FREE_EMAIL_PROVIDERS` | All configuration constants and lookup databases |

---

## Configuration

### Tuning Concurrency

```bash
# Higher concurrency = faster but more aggressive
python main.py -i emails.txt -c 30

# Lower concurrency = slower but gentler on servers
python main.py -i emails.txt -c 5
```

### Adding Known Domains

Edit `config.py` → `KNOWN_DOMAINS` dict:

```python
KNOWN_DOMAINS = {
    "yourcompany.com": ("Your Company Name", "Your Sector"),
    # ...
}
```

### Adding Free Email Providers

Edit `config.py` → `FREE_EMAIL_PROVIDERS` set:

```python
FREE_EMAIL_PROVIDERS = {
    "gmail.com", "yahoo.com", "newprovider.com",
    # ...
}
```

### Adding Sector Keywords

Edit `config.py` → `SECTOR_KEYWORDS` dict:

```python
SECTOR_KEYWORDS = {
    "your keyword": "Your Sector",
    # ...
}
```

---

## Performance Benchmarks

| Scenario | Emails | Unique Domains | Known DB Hits | Web Lookups | Time |
|---|---|---|---|---|---|
| All known domains | 26 | 19 | 19 | 0 | ~0.0s |
| 4 unknown domains | 4 | 4 | 0 | 4 | ~13s |
| Mixed (typical) | 1000 | ~200 | ~100 | ~100 | ~60-90s |

---

## Methodology

1. **No External APIs** — All data is gathered through direct website scraping and DuckDuckGo HTML search (no paid services, no API keys)
2. **Browser Simulation** — Requests use realistic User-Agent headers with rotation to simulate browser behavior
3. **Rate Limiting** — Random delays (0.2–0.8s) between requests + per-host connection limits prevent server overload
4. **Graceful Degradation** — If scraping fails, the tool falls back to the known database, then to domain name prettification
5. **Sector Classification** — Uses weighted keyword frequency analysis across multiple text sources with confidence scoring

---

## Limitations & Future Improvements

### Current Limitations
- Websites with heavy JavaScript rendering may not yield useful metadata (scraper fetches raw HTML only)
- DuckDuckGo may rate-limit under very high concurrency
- Sector classification relies on keyword matching — may be inaccurate for niche industries
- Known domains database covers 150+ companies but not all possible domains

### Future Improvements
- Add headless browser support (Playwright/Selenium) for JavaScript-rendered sites
- Integrate with free WHOIS lookup for additional company info
- Add machine learning-based sector classification
- Support bulk CSV output alongside Excel
- Add a web UI (Streamlit/Gradio) for non-technical users
- Implement persistent caching (SQLite/Redis) across runs

# Scraper Module

This folder contains the core webpage extraction engines.

## Files

- `static_scraper.py`: `requests` + BeautifulSoup path for traditional HTML pages
- `dynamic_scraper.py`: Playwright path for JavaScript-heavy pages
- `strategy_selector.py`: auto-detection and routing logic

## Output shape

Scrapes are normalized into structured content including:

- title
- text
- links
- sections
- tables
- images
- lists
- metadata

## When to use which path

- Static scraper: faster, lighter, best for server-rendered pages
- Dynamic scraper: slower, heavier, needed when content depends on JavaScript

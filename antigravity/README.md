# Antigravity Module

This folder contains the scraping safety and stealth helpers used by the scraper pipeline.

## What lives here

- `user_agents.py`: rotating browser user-agent pool
- `throttle.py`: delays and rate-limiting helpers
- `robots_validator.py`: `robots.txt` checks
- `stealth.py`: Playwright stealth hardening

## Why it matters

These utilities help the scraper behave more politely and reduce avoidable blocking when dealing with public sites.

## Typical call path

The scraping layer uses these helpers before or during page access, especially when dynamic scraping is enabled.

# Frontend Module

This folder contains the lightweight dashboard served by FastAPI.

## Files

- `index.html`: page structure
- `styles.css`: visual design
- `script.js`: interaction logic for research and scraping views

## UI areas

- Research tab for paper search and full pipeline runs
- Web Scraper tab for URL scraping and structured result inspection
- Status, stats, and modal components for quick exploration

## Backend dependency

The frontend expects the FastAPI routes in `main.py` to be available at the same origin.

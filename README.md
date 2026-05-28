# AI Research Assistant + Adaptive Web Scraper

A production-style FastAPI system that combines AI-powered research workflows with intelligent web scraping in a single platform.

The system can:
- search and analyze academic papers
- summarize PDFs with LLMs
- dynamically scrape modern websites
- expose both capabilities through MCP-compatible tools

Designed as a modular backend architecture project focused on automation, data extraction, and AI-assisted analysis.

## Overview

This project supports two main paths:

1. Research mode
   Search papers, download PDFs, extract text, summarize content with an LLM, and persist paper metadata for later analysis.
2. Web scraper mode
   Scrape public webpages, auto-select static or Playwright-based extraction, normalize the result, and store structured content in MongoDB.

## Screenshots

### Research pipeline UI

![Research pipeline dashboard](docs/assets/research-dashboard.png)

### Web scraper UI

![Web scraper dashboard](docs/assets/scraper-dashboard.png)

### MongoDB collections

![MongoDB collections](docs/assets/mongodb-collections.png)

### Stored structured scrape document

![MongoDB scraped document](docs/assets/mongodb-scraped-document.png)

## Highlights

- Integrated research assistant and adaptive web scraping platform
- FastAPI backend with a browser-based frontend
- MCP server entrypoint for tool-based integrations
- Static scraping with `requests` + `BeautifulSoup`
- Dynamic scraping with `Playwright`
- Auto-detection strategy for scraper selection
- Structured content extraction with sections, tables, images, lists, and metadata
- MongoDB persistence for scraped data, logs, and research papers
- LLM-powered summarization and deeper research analysis
- Export helpers for JSON and CSV
- Built-in anti-bot and ethical scraping safeguards

## Tech Stack

- Python 3.10+
- FastAPI
- Uvicorn
- MongoDB / PyMongo
- Playwright
- BeautifulSoup4 + lxml
- PyMuPDF
- Groq API for summaries and research analysis
- MCP server SDK

## Project Structure

```text
.
|-- main.py                 # FastAPI app and HTTP routes
|-- mcp_server.py           # MCP stdio server entrypoint
|-- config.py               # Environment-backed configuration
|-- frontend/               # HTML/CSS/JS dashboard
|-- scraper/                # Static, dynamic, and strategy-based scraping
|-- antigravity/            # Throttling, user-agents, robots, stealth helpers
|-- research/               # Search, PDF extraction, summarization, deep analysis
|-- database/               # MongoDB client and Pydantic models
|-- scraper_mcp/            # MCP tool definitions and dispatch
|-- utils/                  # Normalization and export helpers
|-- docs/                   # Supporting docs and screenshots
|-- tests/                  # Unit and integration-oriented tests
`-- papers/                 # Downloaded paper PDFs
```

Folder-level READMEs are included inside the major modules to make the repo easier to browse on GitHub.

## Workflow

### Research workflow

1. User enters a topic in the frontend or calls a research endpoint/tool.
2. The backend queries arXiv, Semantic Scholar, or both.
3. Results are deduplicated across sources.
4. PDFs are downloaded when available.
5. Text is extracted from PDFs with PyMuPDF.
6. Groq is used to create summaries or deeper advisory output.
7. Processed papers are stored in MongoDB under `research_papers`.

### Web scraping workflow

1. User submits a public URL.
2. The backend selects static or dynamic scraping, or uses the forced mode.
3. Anti-bot helpers throttle requests and rotate user-agents.
4. Content is normalized into structured sections and metadata.
5. Successful scrapes are stored in `scraped_data`.
6. Operational logs are stored in `scrape_logs`.

## MongoDB Collections

- `scraped_data`: normalized website content and scrape metadata
- `scrape_logs`: success/failure records for scraping activity
- `research_papers`: paper metadata, extracted text, summaries, and topic grouping

The attached Compass screenshots already match this storage layout.

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd mcpserver
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browser binaries

```bash
playwright install
```

If you only want Chromium:

```bash
playwright install chromium
```

### 5. Configure environment variables

Copy the template:

```bash
cp .env.example .env
```

On Windows PowerShell if `cp` is not available:

```powershell
Copy-Item .env.example .env
```

Then set the values you need:

```env
MONGODB_URI=mongodb://localhost:27017
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=
```

Notes:

- `MONGODB_URI` is required if you want persistence.
- `GROQ_API_KEY` is required for summaries, literature reviews, gap analysis, and research advisory features.
- `GEMINI_API_KEY` exists in config for compatibility, but the current summarization and analysis path uses Groq.

### 6. Start MongoDB

Make sure a MongoDB server is running locally or update `MONGODB_URI` to point to your instance.

Default database name used by the app:

```text
web_scraper_db
```

### 7. Run the application

```bash
python main.py
```

The app will start on:

```text
http://localhost:8000
```

Useful pages:

- `http://localhost:8000/` - frontend dashboard
- `http://localhost:8000/docs` - Swagger UI
- `http://localhost:8000/health` - service health

### 8. Run the MCP server

Use this when connecting the tools to an MCP-compatible client:

```bash
python mcp_server.py
```

If you use the included [`mcp_config.json`](mcp_config.json), it now points to:

```text
d:\mcpserver\.venv\Scripts\python.exe
```

If your virtual environment uses a different folder name, update the `command` path accordingly.

## API Surface

### Research endpoints

- `POST /research/search`
- `POST /research/run`
- `GET /research/papers`
- `GET /research/paper/{paper_id}`
- `POST /research/summarize`
- `GET /research/stats`
- `POST /research/analyze/{paper_id}`
- `POST /research/literature-review`
- `POST /research/gaps`
- `POST /research/ideas`
- `POST /research/advisor`

### Scraper endpoints

- `POST /scrape`
- `GET /scrape`
- `GET /stats`
- `GET /recent`
- `GET /logs`
- `POST /export/json`
- `POST /export/csv`
- `GET /health`

## MCP Tools

The MCP layer exposes both scraping and research tools, including:

- `scrape_website`
- `get_scrape_stats`
- `get_recent_scrapes`
- `export_scrapes_by_title`
- `search_papers`
- `run_research`
- `get_research_papers`
- `get_research_stats`
- `analyze_paper`
- `literature_review`
- `find_research_gaps`
- `generate_research_ideas`
- `research_advisor`

## Efficiency Notes

- Search results are deduplicated across sources before downstream processing.
- PDF downloads are skipped when a file already exists locally.
- Quick search avoids PDF download and LLM summarization for faster iteration.
- Full pipeline mode performs heavier extraction and analysis only when requested.
- Research list APIs exclude full extracted text in some responses to keep payloads smaller.
- Scraper auto-detection helps avoid unnecessary Playwright runs on simple pages.

## Responsible Usage

This project is designed for public, ethical data access:

- Respects `robots.txt` checks
- Uses throttling to reduce server pressure
- Rotates user-agents to avoid repetitive request signatures
- Does not claim to bypass authentication, paywalls, or CAPTCHAs

Always confirm the target site's terms of use before scraping.

## Testing

Run the test suite with:

```bash
pytest
```

Existing tests cover scraper behavior, anti-bot helpers, MongoDB access, and MCP tools.

## GitHub Display Tips

For the best repo presentation:

- Keep the `docs/assets/` screenshots committed
- Commit `.env.example`, not `.env`
- Avoid committing downloaded PDFs unless they are intentional sample assets
- Use the module READMEs as landing pages for contributors exploring the codebase

## Contributing

Suggested contributor flow:

1. Create and activate a virtual environment.
2. Fill in `.env`.
3. Start MongoDB.
4. Run `python main.py`.
5. Validate via the frontend and `/docs`.
6. Run `pytest` before opening a PR.

## License

This repository is best treated as an educational and portfolio project unless you add a formal license file.

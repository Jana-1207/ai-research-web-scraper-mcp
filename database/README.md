# Database Module

This folder defines the persistence layer for the project.

## Files

- `mongodb.py`: singleton-style MongoDB client and collection operations
- `models.py`: Pydantic request/response and storage models

## Collections used

- `scraped_data`
- `scrape_logs`
- `research_papers`

## Notes

`MongoDBClient` is reused across the API and MCP tool layer, so this module is the central data boundary for both application modes.

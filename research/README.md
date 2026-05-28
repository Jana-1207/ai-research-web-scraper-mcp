# Research Module

This folder powers the academic research assistant workflow.

## Files

- `arxiv_client.py`: fetches papers from arXiv
- `semantic_scholar_client.py`: fetches papers from Semantic Scholar
- `pdf_processor.py`: downloads PDFs and extracts text
- `summarizer.py`: Groq-powered summarization
- `research_analyzer.py`: literature review, gap analysis, and idea generation
- `pipeline.py`: orchestrates search, dedupe, extraction, summary, and storage

## End-to-end flow

1. Search sources
2. Deduplicate papers
3. Download PDFs when available
4. Extract text
5. Generate summaries or deeper analysis
6. Store results in MongoDB

## Required configuration

`GROQ_API_KEY` is needed for the LLM features. Search alone can still work without it.

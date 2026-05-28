"""Quick test: scrape a Wikipedia page and display the structured output."""
import requests
import json

url = "http://localhost:8000/scrape"
params = {"url": "https://en.wikipedia.org/wiki/Python_(programming_language)", "auto_detect": "true"}

print("[*] Scraping Wikipedia Python article...")
r = requests.get(url, params=params, timeout=60)
d = r.json()

print(f"SUCCESS: {d.get('success')}")
c = d.get("content", {})
print(f"TITLE: {c.get('title', '')}")
print(f"WORD COUNT: {c.get('word_count', 0)}")
print(f"READING TIME: {c.get('reading_time_minutes', 0)} min")
print(f"SECTIONS: {len(c.get('sections', []))}")
print(f"TOC ENTRIES: {len(c.get('table_of_contents', []))}")

meta = c.get("meta")
if meta:
    print(f"\n=== PAGE META ===")
    print(f"  Description: {meta.get('description', '')[:120]}")
    print(f"  Language: {meta.get('language', '')}")
    print(f"  Canonical URL: {meta.get('canonical_url', '')}")

print(f"\n=== TABLE OF CONTENTS (first 25) ===")
for e in c.get("table_of_contents", [])[:25]:
    indent = "  " * (e.get("level", 1) - 1)
    print(f"  {indent}{e.get('heading', '')}")

print(f"\n=== FIRST 5 SECTIONS ===")
for s in c.get("sections", [])[:5]:
    heading = s.get("heading", "(no heading)")
    level = s.get("level", 0)
    content = s.get("content", "")
    imgs = len(s.get("images", []))
    tbls = len(s.get("tables", []))
    lsts = len(s.get("lists", []))
    print(f"\n--- [H{level}] {heading} ---")
    preview = content[:300].replace("\n", " ") + ("..." if len(content) > 300 else "")
    print(f"  Content: {preview}")
    print(f"  Images: {imgs} | Tables: {tbls} | Lists: {lsts}")

# Save full output to file for inspection
with open("test_output.json", "w", encoding="utf-8") as f:
    json.dump(d, f, indent=2, ensure_ascii=False)
print(f"\n[+] Full output saved to test_output.json")

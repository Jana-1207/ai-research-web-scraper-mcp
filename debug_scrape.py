"""Debug: test POST /scrape with auto_detect=True (same as frontend)."""
import requests
import json

url = "http://localhost:8000/scrape"

payload = {
    "url": "https://en.wikipedia.org/wiki/Artificial_intelligence",
    "dynamic": False,
    "auto_detect": True
}

print("[*] Testing POST /scrape (auto_detect=True) ...")
r = requests.post(url, json=payload, timeout=120)
print(f"Status: {r.status_code}")
data = r.json()
if r.status_code != 200:
    print(f"ERROR: {json.dumps(data, indent=2)}")
else:
    print(f"SUCCESS: {data.get('success')}")
    c = data.get("content", {})
    print(f"Title: {c.get('title', '')}")
    print(f"Sections: {len(c.get('sections', []))}")
    print(f"TOC: {len(c.get('table_of_contents', []))}")
    print(f"Word Count: {c.get('word_count', 0)}")
    if data.get("error"):
        print(f"Error: {data['error']}")

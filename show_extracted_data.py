"""Show extracted images and tables from the test output."""
import json

d = json.load(open("test_output.json", "r", encoding="utf-8"))
sections = d["content"]["sections"]

print("=" * 60)
print("IMAGES EXTRACTED")
print("=" * 60)
count = 0
for s in sections:
    for img in s.get("images", []):
        count += 1
        print(f"\n  [{count}] Section: \"{s['heading']}\"")
        print(f"      src:     {img['src'][:120]}")
        print(f"      alt:     {img['alt'][:100]}")
        print(f"      caption: {img['caption'][:100] if img['caption'] else '(none)'}")
        if count >= 8:
            break
    if count >= 8:
        break

total_imgs = sum(len(s.get("images", [])) for s in sections)
print(f"\n  ... Total images across all sections: {total_imgs}")

print("\n" + "=" * 60)
print("TABLES EXTRACTED")
print("=" * 60)
count = 0
for s in sections:
    for t in s.get("tables", []):
        count += 1
        print(f"\n  [{count}] Section: \"{s['heading']}\"")
        print(f"      Headers: {t['headers'][:8]}")
        print(f"      Rows:    {len(t['rows'])} rows")
        if t["rows"]:
            print(f"      Row #1:  {t['rows'][0][:6]}")
            if len(t["rows"]) > 1:
                print(f"      Row #2:  {t['rows'][1][:6]}")
        if count >= 4:
            break
    if count >= 4:
        break

total_tbls = sum(len(s.get("tables", [])) for s in sections)
print(f"\n  ... Total tables across all sections: {total_tbls}")

print("\n" + "=" * 60)
print("LISTS EXTRACTED")
print("=" * 60)
count = 0
for s in sections:
    for lst in s.get("lists", []):
        count += 1
        print(f"\n  [{count}] Section: \"{s['heading']}\"")
        print(f"      Items ({len(lst)}):")
        for item in lst[:4]:
            print(f"        - {item[:100]}")
        if len(lst) > 4:
            print(f"        ... and {len(lst) - 4} more items")
        if count >= 4:
            break
    if count >= 4:
        break

total_lsts = sum(len(s.get("lists", [])) for s in sections)
print(f"\n  ... Total lists across all sections: {total_lsts}")

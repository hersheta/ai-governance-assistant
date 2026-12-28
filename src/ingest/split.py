"""Step 2 of ingest: cut each document into pieces, one per article or section."""

import re
import sys

from src.ingest.load import COUNTRIES, load_pack, load_pages


def matches(patterns: list[str], line: str) -> bool:
    return any(re.match(p, line) for p in patterns)


def split_region(region: str) -> list[dict]:
    """Return one dict per section: document name, type, section, page, text."""
    rules = {d["name"]: d["split"] for d in load_pack(region)["documents"]}
    sections = []
    current = None
    document = None
    for page in load_pages(region):
        if page["document"] != document:
            document, current = page["document"], None
        rule = rules[document]
        if page["page"] < rule.get("start_page", 1):
            continue
        for line in page["text"].split("\n"):
            line = line.strip()
            if matches(rule.get("drop", []), line):
                continue
            if matches(rule.get("stop", []), line):
                current = None  # text after this belongs to no section
                continue
            heading = next((m for p in rule["headings"] if (m := re.match(p, line))), None)
            if heading:
                current = {
                    "region": page["region"],
                    "document": document,
                    "type": page["type"],
                    "section": heading.group(1).strip(),
                    "page": page["page"],
                    "text": "",
                }
                sections.append(current)
            if current:
                current["text"] += line + "\n"
    return sections


if __name__ == "__main__":
    regions = sys.argv[1:] or sorted(p.name for p in COUNTRIES.iterdir() if p.is_dir())
    for region in regions:
        sections = split_region(region)
        names = [s["section"] for s in sections]
        sizes = sorted(len(s["text"]) for s in sections)
        repeated = sorted({n for n in names if names.count(n) > 1})
        print(f"{region}: {len(sections)} sections, repeated names: {repeated or 'none'}")
        print(f"  size in characters: smallest {sizes[0]}, middle {sizes[len(sizes) // 2]}, largest {sizes[-1]}")
        for s in sections:
            print(f"  p{s['page']:>3}  {s['section'][:60]:<60} {len(s['text']):>6}")

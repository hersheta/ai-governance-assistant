"""Step 1 of ingest: read a region's pack.yaml and pull text out of each PDF, page by page."""

import sys
from pathlib import Path

import yaml
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
COUNTRIES = ROOT / "countries"


def load_pack(region: str) -> dict:
    """Read countries/<region>/pack.yaml."""
    path = COUNTRIES / region / "pack.yaml"
    return yaml.safe_load(path.read_text())


def load_pages(region: str) -> list[dict]:
    """Return one dict per PDF page: document name, type, page number, text."""
    pack = load_pack(region)
    pages = []
    for doc in pack["documents"]:
        reader = PdfReader(ROOT / doc["file"])
        for number, page in enumerate(reader.pages, start=1):
            pages.append({
                "region": pack["region"],
                "document": doc["name"],
                "type": doc["type"],
                "page": number,
                "text": page.extract_text() or "",
            })
    return pages


if __name__ == "__main__":
    regions = sys.argv[1:] or sorted(p.name for p in COUNTRIES.iterdir() if p.is_dir())
    for region in regions:
        pages = load_pages(region)
        empty = sum(1 for p in pages if not p["text"].strip())
        print(f"{region}: {len(pages)} pages, {empty} empty")
        sample = next(p for p in pages if p["page"] == 20)
        print(f"  sample, page 20 of {sample['document']}:")
        print("  " + sample["text"][:300].replace("\n", "\n  "))
        print()

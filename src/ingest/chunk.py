"""Step 3 of ingest: cut long sections into small chunks. Each chunk keeps its section."""

import sys

from src.ingest.load import COUNTRIES
from src.ingest.split import split_region

MAX_CHARS = 1500
MIN_CHARS = 100  # anything shorter is only a heading


def cut(text: str) -> list[str]:
    """Cut text into parts of at most MAX_CHARS, preferably where a sentence or point ends."""
    parts = []
    lines = text.strip().split("\n")
    while lines:
        size, fits, good = 0, 0, 0
        for i, line in enumerate(lines, start=1):
            size += len(line) + 1
            if size > MAX_CHARS:
                break
            fits = i
            if line.endswith((".", ";", ":")):
                good = i
        # take everything if it fits, else stop at the last good ending
        end = fits if fits == len(lines) else (good or fits or 1)
        parts.append("\n".join(lines[:end]))
        lines = lines[end:]
    return parts


def chunk_region(region: str) -> list[dict]:
    """Return every chunk of a region, numbered inside its section."""
    chunks = []
    for section in split_region(region):
        if len(section["text"]) < MIN_CHARS:
            continue
        for number, text in enumerate(cut(section["text"]), start=1):
            chunks.append({**section, "chunk": number, "text": text})
    return chunks


if __name__ == "__main__":
    regions = sys.argv[1:] or sorted(p.name for p in COUNTRIES.iterdir() if p.is_dir())
    for region in regions:
        chunks = chunk_region(region)
        sizes = sorted(len(c["text"]) for c in chunks)
        print(f"{region}: {len(chunks)} chunks, smallest {sizes[0]}, middle {sizes[len(sizes) // 2]}, largest {sizes[-1]}")
        sample = [c for c in chunks if c["section"] in ("Article 6", "2.4 Risk Mitigation")][:2]
        for c in sample:
            print(f"\n  --- {c['document']}, {c['section']}, chunk {c['chunk']} ---")
            print("  " + c["text"].replace("\n", "\n  "))
        print()

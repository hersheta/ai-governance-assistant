"""Find the chunks closest in meaning to a question, inside one region only."""

import sys

import psycopg
from dotenv import dotenv_values
from pgvector.psycopg import register_vector

from src.ingest.load import ROOT, load_pack
from src.llm.embed import embed_query


COLUMNS = "document, type, section, page, chunk, text, 1 - (embedding <=> %s) AS score"


def search(region: str, question: str, limit: int = 5) -> list[dict]:
    """region is a folder name in countries/."""
    pack = load_pack(region)
    name = pack["region"]
    vector = embed_query(question)
    url = dotenv_values(ROOT / ".env")["DATABASE_URL"]
    with psycopg.connect(url, row_factory=psycopg.rows.dict_row) as con:
        register_vector(con)
        results = con.execute(
            f"SELECT {COLUMNS} FROM chunks WHERE region = %s ORDER BY embedding <=> %s LIMIT %s",
            (vector, name, vector, limit),
        ).fetchall()
        return results + always_checked(con, pack, vector, results)


def always_checked(con, pack: dict, vector, results: list[dict]) -> list[dict]:
    """The rest of the sections that pack.yaml says every system must be checked against."""
    seen = {(r["document"], r["section"], r["chunk"]) for r in results}
    extra = []
    for doc in pack["documents"]:
        for section in doc.get("always_check", []):
            rows = con.execute(
                f"SELECT {COLUMNS} FROM chunks WHERE region = %s AND document = %s AND section = %s ORDER BY chunk",
                (vector, pack["region"], doc["name"], section),
            ).fetchall()
            extra += [r for r in rows if (r["document"], r["section"], r["chunk"]) not in seen]
    return extra


if __name__ == "__main__":
    region, question = sys.argv[1], sys.argv[2]
    print(f"{region}: {question}")
    for r in search(region, question):
        print(f"  {r['score']:.2f}  {r['document']}, {r['section']}, chunk {r['chunk']}, page {r['page']} ({r['type']})")

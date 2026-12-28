"""Step 4 of ingest: save every chunk and its embedding in Postgres."""

import sys

import psycopg
from dotenv import dotenv_values
from pgvector.psycopg import register_vector

from src.ingest.chunk import chunk_region
from src.ingest.load import COUNTRIES, ROOT
from src.llm.embed import SIZE, embed, too_long

TABLE = f"""
CREATE TABLE IF NOT EXISTS chunks (
    id bigserial PRIMARY KEY,
    region text NOT NULL,
    document text NOT NULL,
    type text NOT NULL,
    section text NOT NULL,
    page int NOT NULL,
    chunk int NOT NULL,
    text text NOT NULL,
    embedding vector({SIZE}) NOT NULL
)"""


def store_region(con, region: str) -> None:
    """Replace everything stored for one region."""
    chunks = chunk_region(region)
    # the model also reads the document and section names, which helps search
    texts = [f"{c['document']}, {c['section']}\n{c['text']}" for c in chunks]
    vectors = embed(texts)
    name = chunks[0]["region"]
    with con.transaction():
        con.execute("DELETE FROM chunks WHERE region = %s", (name,))
        for c, v in zip(chunks, vectors):
            con.execute(
                "INSERT INTO chunks (region, document, type, section, page, chunk, text, embedding) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (c["region"], c["document"], c["type"], c["section"], c["page"], c["chunk"], c["text"], v),
            )
    print(f"{name}: stored {len(chunks)} chunks, {too_long(texts)} too long for the model")


if __name__ == "__main__":
    regions = sys.argv[1:] or sorted(p.name for p in COUNTRIES.iterdir() if p.is_dir())
    url = dotenv_values(ROOT / ".env")["DATABASE_URL"]
    with psycopg.connect(url, autocommit=True) as con:
        con.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(con)
        con.execute(TABLE)
        for region in regions:
            store_region(con, region)
        print("\nIn the database now:")
        for row in con.execute("SELECT region, document, count(*) FROM chunks GROUP BY 1, 2 ORDER BY 1"):
            print(" ", *row)

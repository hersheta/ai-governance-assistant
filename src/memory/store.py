"""What the assistant remembers, kept in the same Postgres database.

1. Paused checks, so an unanswered question survives a restart (LangGraph checkpoints).
2. Finished reports, so you can open them again.
Private data is removed before anything gets here.
"""

from functools import cache

import psycopg
from dotenv import dotenv_values
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from src.ingest.load import ROOT

TABLE = """
CREATE TABLE IF NOT EXISTS checks (
    id text PRIMARY KEY,
    created timestamptz NOT NULL DEFAULT now(),
    description text NOT NULL,
    regions text[] NOT NULL,
    reports jsonb NOT NULL
)"""


def connect():
    url = dotenv_values(ROOT / ".env")["DATABASE_URL"]
    con = psycopg.connect(url, autocommit=True, prepare_threshold=0, row_factory=dict_row)
    con.execute(TABLE)
    return con


@cache
def checkpointer():
    """Where LangGraph keeps the state of a check."""
    from langgraph.checkpoint.postgres import PostgresSaver

    saver = PostgresSaver(connect())
    saver.setup()
    return saver


def save(check_id: str, description: str, regions: list[str], reports: dict) -> None:
    with connect() as con:
        con.execute(
            "INSERT INTO checks (id, description, regions, reports) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET reports = EXCLUDED.reports",
            (check_id, description, regions, Jsonb(reports)),
        )


def recent(limit: int = 20) -> list[dict]:
    with connect() as con:
        return con.execute(
            "SELECT id, created, regions, left(description, 90) AS summary FROM checks ORDER BY created DESC LIMIT %s",
            (limit,),
        ).fetchall()


def get(check_id: str) -> dict | None:
    with connect() as con:
        return con.execute("SELECT id, description, regions, reports FROM checks WHERE id = %s",
                           (check_id,)).fetchone()


def delete(check_id: str) -> bool:
    """Forget a check completely: the report and its saved steps."""
    with connect() as con:
        found = con.execute("DELETE FROM checks WHERE id = %s", (check_id,)).rowcount > 0
    if found:
        checkpointer().delete_thread(check_id)
    return found

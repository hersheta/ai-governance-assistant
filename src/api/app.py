"""The web page and the API behind it.

Run:  .venv/bin/python -m uvicorn src.api.app:app --port 8000
Open: http://127.0.0.1:8000  (only this computer can reach it)
"""

import logging
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.agent.graph import NotWaiting, answer, start
from src.guardrails.input_checks import BadInput, regions
from src.guardrails.wording import DISCLAIMER
from src.ingest.load import load_pack
from src.memory import store

app = FastAPI(title="AI Governance Assistant", description=DISCLAIMER)
PAGE = Path(__file__).with_name("page.html")


class Check(BaseModel):
    description: str
    regions: list[str]


class Answers(BaseModel):
    answers: str = ""


def safely(function, *args):
    """Run a step and turn problems into messages a user can read."""
    try:
        return function(*args)
    except BadInput as error:
        raise HTTPException(400, str(error))
    except NotWaiting:
        raise HTTPException(404, "This check is no longer waiting for answers. Please start again.")
    except (RuntimeError, ValueError, subprocess.TimeoutExpired):
        logging.exception("check failed")
        raise HTTPException(502, "The AI model did not give a usable answer. Please try again.")


@app.get("/")
def page():
    return FileResponse(PAGE)


@app.get("/regions")
def list_regions():
    return [{"id": r, "name": load_pack(r)["region"]} for r in regions()]


@app.post("/checks")
def new_check(body: Check):
    return safely(start, body.description, body.regions)


@app.post("/checks/{check_id}/answers")
def add_answers(check_id: str, body: Answers):
    return safely(answer, check_id, body.answers)


@app.get("/checks")
def past_checks():
    return store.recent()


@app.get("/checks/{check_id}")
def open_check(check_id: str):
    found = store.get(check_id)
    if not found:
        raise HTTPException(404, "That check was not found.")
    return {**found, "status": "done"}


@app.delete("/checks/{check_id}")
def delete_check(check_id: str):
    if not store.delete(check_id):
        raise HTTPException(404, "That check was not found.")
    return {"deleted": check_id}

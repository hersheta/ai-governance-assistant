"""Record every step of a check: what ran, how long it took and whether it worked.

Only names, times and counts are saved, never the company's text.
To send these to a tracking service later, change this file only.
"""

import json
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from src.ingest.load import ROOT

LOG = ROOT / "logs" / "trace.jsonl"


@contextmanager
def step(run: str, name: str, **details):
    record = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "run": run[:8], "step": name, **details, "ok": False}
    started = time.perf_counter()
    try:
        yield record  # the step can add its own counts to this
        record["ok"] = True
    finally:
        record["seconds"] = round(time.perf_counter() - started, 1)
        LOG.parent.mkdir(exist_ok=True)
        with LOG.open("a") as file:
            file.write(json.dumps(record) + "\n")

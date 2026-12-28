"""Layer 6: a second AI call checks that each quote supports its verdict.

The source check (sources.py) only shows that the quote is real. This asks whether it fits.
If the AI says no, or the check cannot run, the point becomes "Not sure".
"""

import json
import subprocess

from src.ingest.load import ROOT
from src.llm.chat import ask_json

UNSUPPORTED = "a second check says the quote does not support this"
NOT_RUN = "a second check could not run, so this is not confirmed"


def judge(points: dict, facts: dict, results: list[dict]) -> dict:
    """Ask the AI about all the points in one call. Returns {number: its answer}."""
    cited = {(p["document"], p["section"]) for p in points.values()}
    sections = "\n\n".join(
        f"### document: {document} | section: {section}\n" + "\n".join(
            r["text"] for r in sorted(results, key=lambda r: r["chunk"])
            if (r["document"], r["section"]) == (document, section))
        for document, section in sorted(cited))
    keys = ("rule", "verdict", "document", "section", "quote", "reason")
    claims = [{"id": number, **{k: p.get(k) for k in keys}} for number, p in points.items()]
    message = (f"## Facts\n{json.dumps(facts, indent=2)}\n\n## Rule texts\n{sections}\n\n"
               f"## Points\n{json.dumps(claims, indent=2)}")
    answer = ask_json((ROOT / "prompts" / "support.md").read_text(), message)
    return {str(c["id"]): c for c in answer["checks"]}


def check(points: list[dict], facts: dict, results: list[dict]) -> list[dict]:
    """Return the points, with any the AI did not confirm turned into Not sure."""
    wanted = {str(n): p for n, p in enumerate(points, 1) if p["verdict"] != "Not sure"}
    if not wanted:
        return points  # nothing to confirm, so no AI call
    note = UNSUPPORTED
    try:
        answers = judge(wanted, facts, results)
    except (RuntimeError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        answers, note = {}, NOT_RUN
    checked = []
    for number, point in enumerate(points, 1):
        # only a clear "yes" keeps a verdict
        if str(number) in wanted and answers.get(str(number), {}).get("supported") != "yes":
            point = {"rule": point.get("rule"), "verdict": "Not sure", "note": note}
        checked.append(point)
    return checked

"""Test the order of steps with a pretend AI and a pretend search. Free and quick.

Run: python -m evals.run_flow
"""

import tempfile
from functools import partial
from pathlib import Path

from src.agent import graph
from src.observability import trace

trace.LOG = Path(tempfile.mkdtemp()) / "trace.jsonl"  # keep test records out of the real log

RESULTS = [{"document": "Doc", "section": "S1", "type": "law", "chunk": 1, "text": "Systems must be tested."}]
GOOD = {"rule": "testing", "verdict": "Applies", "document": "Doc", "section": "S1",
        "quote": "Systems must be tested.", "reason": "It scores people."}
calls, points = [], []


def fake_ask_json(instructions, message):
    if instructions.startswith("# Pick out the facts"):
        calls.append("facts")
        answered = "The company answered" in message
        return {"is_ai_system": "no" if "cake" in message else "yes",
                "missing": [] if answered else ["Can a person override it?"]}
    calls.append("write")
    return {"risk": {"level": "Not sure"}, "points": points, "todo": []}


graph.ask_json = fake_ask_json
graph.ask = lambda *args: (calls.append("reword"), "new words")[1]
graph.search = lambda region, query: (calls.append("search"), RESULTS)[1]


def show(name, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {' > '.join(calls)}")
    calls.clear()


text = "An AI tool that scores job candidates from resumes."
start = partial(graph.start, remember=False)  # keep test data out of the database
answer = partial(graph.answer, remember=False)

first = start(text, ["eu"])
show("stops to ask a question", first["status"] == "questions" and calls == ["facts"])

done = answer(first["id"], "Yes, a recruiter can override it.")
show("nothing proven, so it rewords and tries once", done["status"] == "done"
     and calls == ["facts", "search", "write", "reword", "search", "write"])

points.append(GOOD)
done = answer(start(text, ["eu"])["id"], "")
show("skipped questions, proven point, one try", calls == ["facts", "search", "write"])

for name, args in [("not an AI system", ("A recipe for a chocolate cake with three eggs.", ["eu"])),
                   ("too short", ("AI", ["eu"])),
                   ("made-up region", (text, ["../secret"]))]:
    try:
        start(*args)
        show(name, False)
    except graph.BadInput:
        show(f"refused: {name}", True)

points[:] = [{**GOOD, "reason": "The system is fully compliant."},
             {**GOOD, "rule": "second", "reason": "Check whether the system is compliant."}]
report = start(text, ["eu"], may_ask=False)["reports"]["eu"]
reasons = [p["reason"] for p in report["points"]]
show("removes a compliance claim only", reasons[0].startswith("(removed") and reasons[1].startswith("Check"))

try:
    answer("no-such-id", "hello")
    show("unknown id", False)
except graph.NotWaiting:
    show("refused: unknown id", True)

print("\nTracking, last 3 records:")
print("\n".join(trace.LOG.read_text().splitlines()[-3:]))

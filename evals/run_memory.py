"""Test memory with the real database and a pretend AI. Run: python -m evals.run_memory"""

import subprocess
import sys
import tempfile
from pathlib import Path

from src.agent import graph
from src.memory import store
from src.observability import trace

trace.LOG = Path(tempfile.mkdtemp()) / "trace.jsonl"
TEXT = "An AI tool that scores job candidates. Contact asha@example.com for a demo."


def fake_ask_json(instructions, message):
    if instructions.startswith("# Pick out the facts"):
        missing = [] if "The company answered" in message else ["Can a person override it?"]
        return {"is_ai_system": "yes", "missing": missing}
    return {"risk": {"level": "Not sure"}, "points": [], "todo": []}


graph.ask_json = fake_ask_json
graph.ask = lambda *args: "new words"
graph.search = lambda region, query: []

if sys.argv[1:] == ["start"]:  # the "before the restart" program
    print(graph.start(TEXT, ["eu", "india"])["id"])
    sys.exit()


def show(name, ok):
    print(f"{'PASS' if ok else 'FAIL'}  {name}")


first = subprocess.run([sys.executable, "-m", "evals.run_memory", "start"], capture_output=True, text=True, check=True)
check_id = first.stdout.split()[-1]

done = graph.answer(check_id, "Yes, a recruiter can.")
show("a question asked before a restart can still be answered", done["status"] == "done")

saved = store.get(check_id)
show("the report is saved for both regions", sorted(saved["reports"]) == ["eu", "india"])
show("the email address was not saved", "asha@" not in saved["description"] and "removed" in saved["description"])
show("it shows in past checks", check_id in [c["id"] for c in store.recent()])

store.delete(check_id)
with store.connect() as con:
    left = con.execute("SELECT count(*) AS n FROM checkpoints WHERE thread_id = %s", (check_id,)).fetchone()["n"]
show("delete removes the report and its saved steps", store.get(check_id) is None and left == 0)

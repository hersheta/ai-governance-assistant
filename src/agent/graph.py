"""The steps and their order, as a LangGraph graph.

Main graph:   facts -> ask the user (only if something is missing) -> one report per region
Region graph: search -> write and check -> if nothing is proven, reword and try once more
"""

import json
import uuid
from functools import cache
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.guardrails.input_checks import BadInput, check_meaning
from src.guardrails.pipeline import check_answer, check_question, check_reply
from src.guardrails.private_output import hide_private
from src.guardrails.support import UNSUPPORTED
from src.ingest.load import ROOT
from src.llm.chat import ask, ask_json
from src.memory import store
from src.observability.trace import step
from src.search.search import search


class NotWaiting(Exception):
    """No check with this id is waiting for answers."""


def prompt(name: str) -> str:
    return (ROOT / "prompts" / f"{name}.md").read_text()


# ----- one region -----

class RegionState(TypedDict, total=False):
    run: str
    region: str
    description: str
    facts: dict
    query: str
    tries: int
    results: list
    report: dict


def find_rules(state: RegionState):
    with step(state["run"], "search", region=state["region"]) as log:
        results = search(state["region"], state["query"])
        log["chunks"] = len(results)
    return {"results": results, "tries": state.get("tries", 0) + 1}


def write_report(state: RegionState):
    rules = "\n\n".join(
        f"### document: {r['document']} | section: {r['section']} | type: {r['type']}\n{r['text']}"
        for r in sorted(state["results"], key=lambda r: (r["document"], r["section"], r["chunk"]))
    )
    message = f"## Facts\n{json.dumps(state['facts'], indent=2)}\n\n## Rule texts\n{rules}"
    with step(state["run"], "write", region=state["region"]):
        raw = ask_json(prompt("report"), message)
    with step(state["run"], "check", region=state["region"]) as log:
        report = check_answer(raw, state["facts"], state["results"])
        log["points"] = len(report["points"])
        log["removed"] = sum("note" in p for p in report["points"])
        log["unsupported"] = sum(p.get("note") == UNSUPPORTED for p in report["points"])
    return {"report": report}


def after_report(state: RegionState):
    proven = any(p["verdict"] != "Not sure" for p in state["report"]["points"])
    return END if proven or state["tries"] >= 2 else "reword"


def reword(state: RegionState):
    with step(state["run"], "reword", region=state["region"]):
        query = ask(prompt("reword"), state["description"]).strip()
    return {"query": query}


def region_graph():
    graph = StateGraph(RegionState)
    graph.add_node("search", find_rules)
    graph.add_node("write", write_report)
    graph.add_node("reword", reword)
    graph.add_edge(START, "search")
    graph.add_edge("search", "write")
    graph.add_conditional_edges("write", after_report, ["reword", END])
    graph.add_edge("reword", "search")
    return graph.compile()


REGION = region_graph()


# ----- the whole check -----

class State(TypedDict, total=False):
    run: str
    description: str
    regions: list
    may_ask: bool
    answered: bool
    facts: dict
    reports: dict
    removed: list  # kinds of private data taken out


def pick_facts(state: State):
    with step(state["run"], "facts"):
        facts = ask_json(prompt("facts"), state["description"])
    check_meaning(facts)
    return {"facts": hide_private(facts)}  # the facts and questions are shown to the user


def after_facts(state: State):
    return "ask" if state["may_ask"] and state["facts"].get("missing") else "assess"


def ask_user(state: State):
    questions = state["facts"]["missing"]
    reply = interrupt(questions)  # the graph pauses here
    answers = reply["answers"].strip()
    removed = sorted(set(state["removed"] + reply["removed"]))
    if not answers:
        return {"may_ask": False, "answered": False}
    asked = "\n".join(f"- {q}" for q in questions)
    description = f"{state['description']}\n\nWe asked:\n{asked}\nThe company answered:\n{answers}"
    return {"description": description, "may_ask": False, "answered": True, "removed": removed}


def after_ask(state: State):
    return "facts" if state["answered"] else "assess"


def assess(state: State):
    reports = {}
    for region in state["regions"]:
        done = REGION.invoke({"run": state["run"], "region": region, "description": state["description"],
                              "facts": state["facts"], "query": state["description"]})
        reports[region] = done["report"]
    return {"reports": reports}


def main_graph(checkpointer):
    graph = StateGraph(State)
    graph.add_node("facts", pick_facts)
    graph.add_node("ask", ask_user)
    graph.add_node("assess", assess)
    graph.add_edge(START, "facts")
    graph.add_conditional_edges("facts", after_facts, ["ask", "assess"])
    graph.add_conditional_edges("ask", after_ask, ["facts", "assess"])
    graph.add_edge("assess", END)
    return graph.compile(checkpointer=checkpointer)


@cache
def app_graph(remember: bool):
    """remember=False writes nothing to the database (used by tests)."""
    return main_graph(store.checkpointer() if remember else InMemorySaver())


# ----- what the command line and the API call -----

def _config(run: str) -> dict:
    return {"configurable": {"thread_id": run}}


def _result(run: str, remember: bool, state: dict) -> dict:
    result = {"id": run, "removed": state.get("removed", [])}
    if "__interrupt__" in state:
        return {**result, "status": "questions", "questions": state["__interrupt__"][0].value}
    if remember:
        store.save(run, state["description"], state["regions"], state["reports"])
    return {**result, "status": "done", "facts": state["facts"], "reports": state["reports"]}


def start(description: str, regions: list[str], may_ask: bool = True, remember: bool = True) -> dict:
    description, removed = check_question(description, regions)  # before the AI or the database sees it
    run = uuid.uuid4().hex
    state = {"run": run, "description": description, "regions": regions, "may_ask": may_ask, "removed": removed}
    return _result(run, remember, app_graph(remember).invoke(state, _config(run)))


def answer(run: str, answers: str, remember: bool = True) -> dict:
    """Continue a paused check. An empty answer means: skip the questions."""
    answers, removed = check_reply(answers)
    graph = app_graph(remember)
    if graph.get_state(_config(run)).next != ("ask",):
        raise NotWaiting(run)
    reply = Command(resume={"answers": answers, "removed": removed})
    return _result(run, remember, graph.invoke(reply, _config(run)))

"""Check an AI system from the command line.

Run: python -m src.agent.run "what you are building" eu india
"""

import sys

from src.agent.graph import answer, start
from src.guardrails.input_checks import BadInput
from src.guardrails.wording import DISCLAIMER
from src.ingest.load import load_pack


def show(region: str, report: dict) -> None:
    print(f"\n===== {load_pack(region)['region']} =====")
    risk = report["risk"]
    print(f"Likely risk level: {risk['level']}" + (f" ({risk['section']})" if "section" in risk else ""))
    for p in report["points"]:
        print(f"\n[{p['verdict']}] {p.get('rule')}")
        if "section" in p:
            print(f"  Source: {p['document']}, {p['section']} ({p['type']})")
            print(f"  Quote: \"{' '.join(p['quote'].split())}\"")
        if p.get("reason"):
            print(f"  Why: {p['reason']}")
        if p.get("note"):
            print(f"  Claim removed: {p['note']}")
    print("\nTo do:")
    for item in report["todo"]:
        print(f"  - {item['action']} ({item['section']})")


if __name__ == "__main__":
    description, regions = sys.argv[1], sys.argv[2:]
    try:
        result = start(description, regions)
        if result["status"] == "questions":
            print("Before the report, please answer (press Enter to skip):")
            for question in result["questions"]:
                print(f"  - {question}")
            try:
                reply = input("> ")
            except EOFError:
                reply = ""
            result = answer(result["id"], reply)
    except BadInput as error:
        sys.exit(str(error))
    for region, report in result["reports"].items():
        show(region, report)
    print(f"\n{DISCLAIMER}")

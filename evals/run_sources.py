"""Try the source check with hand-written points. Run: python -m evals.run_sources"""

from src.guardrails.sources import check, check_report
from src.ingest.chunk import chunk_region

# real text from the PDF, without loading the search model, so this runs quickly
results = [c for c in chunk_region("eu") if c["section"] == "ANNEX III"]
base = {"document": "EU AI Act", "section": "ANNEX III", "verdict": "Applies"}
real = "AI systems intended to be used for the recruitment or selection of natural persons"
fake = "All hiring tools must be approved by a regulator"

points = [
    {**base, "rule": "real quote", "quote": real},
    {**base, "rule": "made-up quote", "quote": fake},
    {**base, "rule": "made-up section", "section": "Article 999", "quote": real},
    {**base, "rule": "no quote"},
    {**base, "rule": "no reason", "verdict": "Does not apply", "quote": real},
    {**base, "rule": "unsure, fake quote", "verdict": "Not sure", "quote": fake},
]
print("Points:")
for p in check(points, results):
    source = f"({p['type']})" if "type" in p else "(no source shown)"
    print(f"  {p['rule']:<19} -> {p['verdict']:<9} {p.get('note') or source}")

todo = [
    {"action": "Plan for the high-risk duties", "rule": "hiring use"},
    {"action": "Ask a regulator for approval", "rule": "approval"},
    {"action": "Buy insurance", "rule": "no such point"},
]
report = {
    "points": [{**base, "rule": "hiring use", "quote": real}, {**base, "rule": "approval", "quote": fake}],
    "todo": todo,
}
print("\nRisk level:")
for rule in ("hiring use", "approval"):
    risk = check_report({**report, "risk": {"level": "High", "rule": rule}}, results)["risk"]
    print(f"  High, from '{rule}' -> {risk['level']:<9} {risk.get('note') or risk['section']}")

print("\nTo-do list:")
kept = {item["action"]: item for item in check_report(report, results)["todo"]}
for item in todo:
    found = kept.get(item["action"])
    print(f"  {'kept   ' if found else 'removed'}  {item['action']}" + (f" ({found['section']})" if found else ""))

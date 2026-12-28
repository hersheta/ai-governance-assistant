"""Score whole reports against the sample cases. Uses the real AI.

Run all:  python -m evals.run_report
Run some: python -m evals.run_report chatbot social
Each full report is saved in logs/reports/ so you can see why a case failed.
"""

import json
import sys

import yaml

from src.agent.graph import start
from src.ingest.load import ROOT

wanted = sys.argv[1:]
cases = [c for c in yaml.safe_load((ROOT / "evals" / "report_cases.yaml").read_text())
         if not wanted or any(word in c["name"] for word in wanted)]
saved = ROOT / "logs" / "reports"
saved.mkdir(parents=True, exist_ok=True)
passed = 0
for case in cases:
    report = start(case["description"], [case["region"]], may_ask=False, remember=False)["reports"][case["region"]]
    (saved / f"{case['name']}.json").write_text(json.dumps(report, indent=2))
    applied = {p["section"] for p in report["points"] if p["verdict"] == "Applies"}
    missing = [s for s in case["applies"] if s not in applied]
    risk = report["risk"]["level"]
    ok = not missing and risk in case["risk"]
    passed += ok
    removed = sum("note" in p for p in report["points"])
    print(f"{'PASS' if ok else 'FAIL'}  {case['name']}: risk {risk} (expected {' or '.join(case['risk'])}), "
          f"{len(report['points'])} points, {removed} claims removed", flush=True)
    if missing:
        print(f"      no 'Applies' point for: {missing}. Found: {sorted(applied)}", flush=True)
print(f"\n{passed} of {len(cases)} cases passed")

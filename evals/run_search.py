"""Score search with Ragas. No AI judge or key needed. Run: python -m evals.run_search"""

import os

os.environ["RAGAS_DO_NOT_TRACK"] = "true"  # Ragas sends usage data unless told not to

import yaml
from ragas import SingleTurnSample
from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall

from src.ingest.load import ROOT
from src.search.search import search

recall = IDBasedContextRecall()        # of the expected sections, how many came back
precision = IDBasedContextPrecision()  # of the returned sections, how many were expected

cases = yaml.safe_load((ROOT / "evals" / "search_cases.yaml").read_text())
recalls, precisions = [], []
for case in cases:
    got = list(dict.fromkeys(r["section"] for r in search(case["region"], case["question"])))
    sample = SingleTurnSample(retrieved_context_ids=got, reference_context_ids=case["expect"])
    r = recall.single_turn_score(sample)
    p = precision.single_turn_score(sample)
    recalls.append(r)
    precisions.append(p)
    print(f"recall {r:.2f}  precision {p:.2f}  {case['region']}: {case['question']}")
    if r < 1:
        print(f"      missing: {[s for s in case['expect'] if s not in got]}\n      got: {got}")
print(f"\nAverage recall {sum(recalls) / len(recalls):.2f}, precision {sum(precisions) / len(precisions):.2f}")

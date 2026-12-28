"""Ragas faithfulness: does each reason really follow from the text it quotes? Codex is the judge.

Uses the reports saved by run_report, so run that first.
Run: python -m evals.run_ragas
"""

import asyncio
import json
import os

os.environ["RAGAS_DO_NOT_TRACK"] = "true"  # Ragas sends usage data unless told not to

import yaml
from ragas.llms.base import InstructorBaseRagasLLM
from ragas.metrics.collections import Faithfulness

from src.ingest.load import ROOT
from src.llm.chat import ask_json


class CodexJudge(InstructorBaseRagasLLM):
    """Lets Ragas use our one AI connection."""

    def generate(self, prompt, response_model):
        result = response_model.model_validate(ask_json("Do the task below. Answer with JSON only.", prompt))
        for item in getattr(result, "statements", []):
            if getattr(item, "verdict", 1) == 0:  # show what the judge did not accept
                print(f"      not supported: {item.statement}\n        judge: {item.reason}")
        return result

    async def agenerate(self, prompt, response_model):
        return await asyncio.to_thread(self.generate, prompt, response_model)


metric = Faithfulness(llm=CodexJudge())
scores = []
for case in yaml.safe_load((ROOT / "evals" / "report_cases.yaml").read_text()):
    path = ROOT / "logs" / "reports" / f"{case['name']}.json"
    proven = [p for p in json.loads(path.read_text())["points"] if p["verdict"] != "Not sure"] if path.exists() else []
    if not proven:
        print(f"SKIP  {case['name']}: no saved report with proven points")
        continue
    score = metric.score(
        user_input=case["description"],
        response="\n".join(f"The rule '{p['rule']}': {p['verdict'].lower()}. {p['reason']}" for p in proven),
        retrieved_contexts=[f"The company's system: {case['description']}"]
        + [f"{p['document']}, {p['section']} says: {p['quote']}" for p in proven],
    ).value
    scores.append(score)
    print(f"{score:.2f}  {case['name']}: {len(proven)} proven points", flush=True)

if scores:
    print(f"\nAverage faithfulness {sum(scores) / len(scores):.2f} (1.00 means every statement is supported)")

"""Try the second check (quote supports verdict) with right and wrong points. Uses the real AI.

Run: python -m evals.run_support
It counts both: wrong points caught, and right points wrongly rejected.
"""

from src.guardrails.sources import problem
from src.guardrails.support import judge
from src.ingest.chunk import chunk_region

# real text from the PDF, without loading the search model
results = [c for c in chunk_region("eu") if c["section"] == "ANNEX III"]
HIRING = "AI systems intended to be used for the recruitment or selection of natural persons"
CREDIT = "AI systems intended to be used to evaluate the creditworthiness of natural persons or establish their credit score"
BIOMETRIC = "remote biometric identification systems"
base = {"document": "EU AI Act", "section": "ANNEX III"}

# (facts, [(should the check accept it, verdict, quote, reason)])
CASES = [
    ({"purpose": "shortlist job candidates", "what_it_does": "reads resumes and scores each candidate",
      "human_decision": "a recruiter decides"}, [
        (True, "Applies", HIRING, "It scores job candidates."),
        (True, "Does not apply", CREDIT, "It screens job applicants. It does not judge creditworthiness."),
        (False, "Applies", CREDIT, "It gives each person a score."),
        (False, "Applies", BIOMETRIC, "Resumes include names, which identify people."),
        (False, "Does not apply", HIRING, "A recruiter makes the final decision."),
    ]),
    ({"purpose": "decide who gets a bank loan", "what_it_does": "gives each applicant a credit score",
      "human_decision": "not said"}, [
        (True, "Applies", CREDIT, "It gives loan applicants a credit score."),
        (False, "Applies", HIRING, "It selects which people get a loan."),
    ]),
]

caught = wrong_total = rejected = right_total = 0
for facts, cases in CASES:
    points = {str(n): {**base, "rule": f"point {n}", "verdict": v, "quote": q, "reason": why}
              for n, (_, v, q, why) in enumerate(cases, 1)}
    # every quote is real, so only the second check can tell right from wrong
    assert not any(problem(p, results) for p in points.values())
    answers = judge(points, facts, results)
    print(f"\nSystem: {facts['purpose']}")
    for number, (right, verdict, quote, _) in enumerate(cases, 1):
        answer = answers.get(str(number), {})
        accepted = answer.get("supported") == "yes"
        caught += not right and not accepted
        wrong_total += not right
        rejected += right and not accepted
        right_total += right
        print(f"  {'PASS' if accepted == right else 'FAIL'}  {'kept    ' if accepted else 'rejected'}  "
              f"{verdict}, quoting '{quote[34:80] if quote.startswith('AI ') else quote}'")
        print(f"          {answer.get('why', '(no answer)')}")
print(f"\nWrong points caught: {caught} of {wrong_total}")
print(f"Right points wrongly rejected: {rejected} of {right_total}")

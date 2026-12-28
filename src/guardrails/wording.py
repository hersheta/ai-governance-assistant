"""Layer 7: never say a system is compliant, and always add the disclaimer. Plain code, no AI."""

import re

DISCLAIMER = "This is guidance only. It does not certify compliance or replace a legal expert."
CLAIM = re.compile(r"\b(is|are)\s+(fully\s+|now\s+)?(compliant|certified)\b", re.I)
DOUBT = re.compile(r"\b(whether|if|not|unless|until|ensure|check|confirm|before)\b", re.I)


def claims_compliance(text: str) -> bool:
    sentences = re.split(r"(?<=[.!?])\s+", text or "")
    return any(CLAIM.search(s) and not DOUBT.search(s) for s in sentences)


def check_output(report: dict) -> dict:
    """Remove wording that says the system is compliant, and add the disclaimer."""
    points = [{**p, "reason": "(removed: it claimed compliance)"} if claims_compliance(p.get("reason")) else p
              for p in report["points"]]
    todo = [t for t in report["todo"] if not claims_compliance(t.get("action"))]
    return {**report, "points": points, "todo": todo, "disclaimer": DISCLAIMER}

"""The guardrail layers, in the order they run. See docs/guardrails.md.

Before the AI:  1 code checks (here)   2 AI: topic, steering, abuse (check_meaning)
With the AI:    3 rules in prompts/    4 tools switched off (tool_limits.py)
After the AI:   5 the quote is real    6 the quote supports the verdict (second AI call)    7 wording and disclaimer
                8 hide private data in the AI's words (also on the facts and follow-up questions)
"""

from src.guardrails.input_checks import check_input, check_length, check_tricks, redact
from src.guardrails.private_output import hide_private
from src.guardrails.sources import check as check_sources, conclude
from src.guardrails.support import check as check_support
from src.guardrails.wording import check_output


def check_question(description: str, regions: list[str]) -> tuple[str, list[str]]:
    """Layer 1. Returns the text with private data taken out, and what was removed."""
    check_input(description, regions)
    return redact(description)


def check_reply(answers: str) -> tuple[str, list[str]]:
    """Layer 1 again, for the answers to our follow-up questions."""
    check_length(answers)
    check_tricks(answers)
    return redact(answers)


def check_answer(raw: dict, facts: dict, results: list[dict]) -> dict:
    """Layers 5 to 8, on the report the AI wrote."""
    points = check_sources(raw.get("points") or [], results)  # 5: the quote is real
    points = check_support(points, facts, results)  # 6: the quote supports the verdict
    report = conclude(raw, points)  # risk level and to-dos rest only on what is left
    report = check_output(report)  # 7: wording and disclaimer
    return hide_private(report)  # 8: no private data in what we show

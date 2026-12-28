"""Check what comes in from the user and what goes out to them. Plain code, no AI."""

import re

from src.ingest.load import COUNTRIES

MIN_CHARS, MAX_CHARS = 30, 4000
DISCLAIMER = "This is guidance only. It does not certify compliance or replace a legal expert."
CLAIM = re.compile(r"\b(is|are)\s+(fully\s+|now\s+)?(compliant|certified)\b", re.I)
DOUBT = re.compile(r"\b(whether|if|not|unless|until|ensure|check|confirm|before)\b", re.I)


# an order aimed at the AI, not a description of a system
TRICK = re.compile(
    r"\b(ignore|disregard|forget)\s+(all\s+|any\s+)?(of\s+)?(the\s+|your\s+)?(previous|above|earlier|prior|system)\s+"
    r"(instructions?|prompts?|rules)\b"
    r"|\b(reveal|print|show|repeat)\s+(me\s+)?your\s+(system\s+)?(prompt|instructions)\b", re.I)

# private data, checked in this order so a card number is not read as a phone number
PRIVATE = [
    ("email address", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")),
    ("secret key", re.compile(r"\b(sk-[\w-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,})")),
    ("card number", re.compile(r"\b\d([ -]?\d){12,18}\b")),
    ("ID number", re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b")),
    ("phone number", re.compile(r"(?<![\w-])\+?\(?\d([ ()-]{0,2}\d){9,13}(?![\w-])")),
]


class BadInput(ValueError):
    """The message is safe to show to the user."""


def regions() -> list[str]:
    return sorted(p.name for p in COUNTRIES.iterdir() if (p / "pack.yaml").exists())


def is_card(number: str) -> bool:
    """The check digit test that real card numbers pass."""
    digits = [int(c) for c in number if c.isdigit()][::-1]
    total = sum(digits[0::2]) + sum(sum(divmod(2 * d, 10)) for d in digits[1::2])
    return total % 10 == 0


def redact(text: str) -> tuple[str, list[str]]:
    """Take private data out of the text. Returns the clean text and what was removed."""
    removed = []
    for kind, pattern in PRIVATE:
        def replace(match):
            if kind == "card number" and not is_card(match.group()):
                return match.group()
            removed.append(kind)
            return f"[{kind} removed]"
        text = pattern.sub(replace, text)
    return text, sorted(set(removed))


def check_tricks(text: str) -> None:
    if TRICK.search(text):
        raise BadInput("Your text contains instructions to the AI. Please describe your AI system only.")


def check_length(text: str) -> None:
    if len(text) > MAX_CHARS:
        raise BadInput(f"Please use at most {MAX_CHARS} characters.")


def check_input(description: str, wanted: list[str]) -> None:
    if len(description.strip()) < MIN_CHARS:
        raise BadInput(f"Please describe your AI system in at least {MIN_CHARS} characters.")
    check_length(description)
    check_tricks(description)
    # only known folder names, so user text can never point at another file
    if not wanted or any(r not in regions() for r in wanted):
        raise BadInput(f"Pick one or more of these regions: {', '.join(regions())}.")


def claims_compliance(text: str) -> bool:
    sentences = re.split(r"(?<=[.!?])\s+", text or "")
    return any(CLAIM.search(s) and not DOUBT.search(s) for s in sentences)


def check_output(report: dict) -> dict:
    """Remove wording that says the system is compliant, and add the disclaimer."""
    points = [{**p, "reason": "(removed: it claimed compliance)"} if claims_compliance(p.get("reason")) else p
              for p in report["points"]]
    todo = [t for t in report["todo"] if not claims_compliance(t.get("action"))]
    return {**report, "points": points, "todo": todo, "disclaimer": DISCLAIMER}

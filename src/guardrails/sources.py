"""Layer 5: check that every point in a report has a real source. Plain code, no AI."""

import unicodedata
from collections import Counter

VERDICTS = ("Applies", "Does not apply", "Not sure")
LEVELS = ("Prohibited", "High", "Not high", "Not sure")


def plain(text: str) -> str:
    """Make PDF text and quoted text comparable: odd letters, split words, spacing."""
    text = unicodedata.normalize("NFKC", text).replace("\u00ad\n", "").replace("\u00ad", "")
    text = text.replace("-\n", "-")
    return " ".join(text.split()).lower()


def problem(point: dict, results: list[dict]) -> str | None:
    """Say what is wrong with a point, or None if its source holds up."""
    if point.get("verdict") not in VERDICTS:
        return "unknown verdict"
    matches = [r for r in results
               if (r["document"], r["section"]) == (point.get("document"), point.get("section"))]
    if not matches:
        return "this section was not found by search"
    quote = plain(point.get("quote") or "")
    if not quote:
        return "no quote from the document"
    section_text = plain("\n".join(r["text"] for r in sorted(matches, key=lambda r: r["chunk"])))
    if quote not in section_text:
        return "the quote is not in that section"
    if point["verdict"] == "Does not apply" and not point.get("reason"):
        return "no reason given"
    return None


def check(points: list[dict], results: list[dict]) -> list[dict]:
    """Return the points, with any unsupported one turned into Not sure."""
    types = {r["document"]: r["type"] for r in results}
    checked = []
    for point in points:
        wrong = problem(point, results)
        if wrong:
            # show no source we could not confirm, keep only what was being asked about
            kept = {"rule": point.get("rule"), "verdict": "Not sure"}
            if point.get("verdict") == "Not sure":
                kept["reason"] = point.get("reason")  # what is still unknown
            else:
                kept["note"] = wrong
            point = kept
        else:
            point = {**point, "type": types[point["document"]]}  # law or guidance, from our data
        checked.append(point)
    return checked


def source_of(point: dict) -> dict:
    return {key: point[key] for key in ("document", "section", "type")}


def check_risk(risk: dict, proven: dict) -> dict:
    """A risk level must rest on a point that passed the check."""
    level = risk.get("level")
    point = proven.get(risk.get("rule"))
    if level == "Not sure":
        return {"level": "Not sure"}
    if level not in LEVELS:
        wrong = "unknown risk level"
    elif not point:
        wrong = "no proven point behind it"
    elif level != "Not high" and point["verdict"] != "Applies":
        wrong = "the point behind it does not apply"
    else:
        return {"level": level, "rule": point["rule"], **source_of(point)}
    return {"level": "Not sure", "note": wrong}


def conclude(report: dict, points: list[dict]) -> dict:
    """Build the risk level and to-do list on the points that are still proven."""
    names = Counter(p.get("rule") for p in points)
    # a name used twice is not trusted, because we cannot tell which point is meant
    proven = {p["rule"]: p for p in points
              if p["verdict"] != "Not sure" and p.get("rule") and names[p["rule"]] == 1}
    todo = []
    for item in report.get("todo") or []:
        point = proven.get(item.get("rule"))
        if point and point["verdict"] == "Applies":
            todo.append({**item, **source_of(point)})
    return {"risk": check_risk(report.get("risk") or {}, proven), "points": points, "todo": todo}


def check_report(report: dict, results: list[dict]) -> dict:
    """The source check on its own, without the AI's second check."""
    return conclude(report, check(report.get("points") or [], results))

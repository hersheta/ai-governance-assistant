"""Layer 8: hide private data in the words the AI wrote. Plain code, no AI."""

from src.guardrails.input_checks import redact

# proven to come from the public documents, so these are shown exactly as they are
FROM_DOCUMENTS = ("document", "section", "type", "quote")


def hide_private(value):
    """Return the same text, list or dict with private data taken out of the AI's words."""
    if isinstance(value, str):
        return redact(value)[0]
    if isinstance(value, list):
        return [hide_private(item) for item in value]
    if isinstance(value, dict):
        return {key: item if key in FROM_DOCUMENTS else hide_private(item) for key, item in value.items()}
    return value

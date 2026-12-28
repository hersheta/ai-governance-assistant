"""Send text to the AI model and get the answer. The only place that calls it.

Uses the Codex command, signed in with ChatGPT. For testing on your own computer only.
"""

import json
import subprocess
import tempfile
from pathlib import Path

# Codex can act on your computer. We only want text back, so its tools are off.
# Without this, a description typed by a user could ask it to read your files.
TOOLS_OFF = [
    "shell_tool", "unified_exec", "apps", "plugins", "remote_plugin", "hooks", "goals",
    "browser_use", "browser_use_external", "in_app_browser", "computer_use", "image_generation",
]


def ask(instructions: str, message: str) -> str:
    """Return the model's answer as text."""
    # an empty folder, so no project file is picked up
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder) / "answer.txt"
        command = [
            "codex", "exec",
            "--cd", folder, "--skip-git-repo-check",
            "--sandbox", "read-only", "--web-search", "disabled", "--no-subagents",
            "--ephemeral", "--ignore-user-config", "--ignore-rules",
            "--output-last-message", str(answer),
        ]
        for feature in TOOLS_OFF:
            command += ["--disable", feature]
        result = subprocess.run(
            command + ["-"],  # "-" means: read the text from the input below
            input=f"{instructions}\n\n# Input\n\n{message}",
            capture_output=True, text=True, timeout=600,
        )
        if result.returncode != 0 or not answer.exists():
            raise RuntimeError(f"Codex failed: {result.stderr.strip()[-800:]}")
        return answer.read_text()


def ask_json(instructions: str, message: str) -> dict:
    """Ask for JSON and read it, ignoring any text around it."""
    text = ask(instructions, message)
    return json.loads(text[text.find("{"):text.rfind("}") + 1])

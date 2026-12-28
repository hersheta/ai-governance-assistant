"""Layer 4: what the AI is not allowed to do.

Codex can act on your computer. We only want text back, so its tools are off.
Without this, a description typed by a user could ask it to read your files.
"""

TOOLS_OFF = [
    "shell_tool", "unified_exec", "apps", "plugins", "remote_plugin", "hooks", "goals",
    "browser_use", "browser_use_external", "in_app_browser", "computer_use", "image_generation",
]

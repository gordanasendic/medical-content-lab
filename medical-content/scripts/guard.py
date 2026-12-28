# Guard: stops the AI from creating or changing approval records.
# Claude Code runs this before every Write, Edit or Bash command (see hooks/hooks.json).
# It is a safety rail, not a lock: the content fingerprint is what proves an approval.
# Written for Python 3.9 too, because Claude Code may start it with the Mac's built-in Python.
import json
import sys
from typing import Optional

PROTECTED_FILES = ("07-approval-sheet.md", "decision.json", "decision-log.md")
PROTECTED_IN_COMMANDS = ("record_decision", "07-approval-sheet", "decision.json", "decision-log.md")
FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
MESSAGE = ("Only the owner can create or change approval records. "
           "Ask her to run record_decision.py herself.")


def check(payload: dict) -> Optional[str]:
    # Return the block message for a forbidden action, or None to let it run.
    tool = payload.get("tool_name", "")
    data = payload.get("tool_input") or {}
    if tool in FILE_TOOLS:
        path = str(data.get("file_path") or data.get("notebook_path") or "")
        if path.endswith(PROTECTED_FILES):
            return MESSAGE
    if tool == "Bash":
        command = str(data.get("command") or "")
        if any(word in command for word in PROTECTED_IN_COMMANDS):
            return MESSAGE
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0  # not a tool call we understand; let Claude Code carry on
    message = check(payload)
    if message:
        print(message, file=sys.stderr)
        return 2  # exit code 2 tells Claude Code to block the action and show the message
    return 0


if __name__ == "__main__":
    sys.exit(main())
